"""
[Phụ trách chính: Doãn Duy Lợi | Phối hợp cả nhóm]
Entry-point huấn luyện Transformer from Scratch (V0 Lite / V1 Base) cho cặp ngôn ngữ Anh -> Việt.

Cách chạy dự kiến sau khi hoàn thiện:
    python train.py --config configs/transformer_base.yaml
    python train.py --config configs/transformer_base.yaml --lite      # Chạy bản V0 Lite nhanh để test
    python train.py --config configs/transformer_base.yaml --resume checkpoints/last.pt

LƯU Ý QUAN TRỌNG (ADR-MT-002):
- Luôn ghi log đủ 4 chỉ số mỗi epoch: `train_loss`, `val_loss`, `val_bleu`, `val_chrf`.
- Chỉ cập nhật `checkpoints/best_bleu.pt` khi `val_bleu > trainer.best_bleu` (KHÔNG dựa trên `val_loss`).
- Nên lưu lịch sử log ra CSV/JSON (ví dụ `checkpoints/training_history.csv`) để Ngày 4 vẽ biểu đồ
  `Train Loss vs Val BLEU` đưa vào báo cáo!
"""
import argparse
import random
from pathlib import Path
from typing import Any, Dict, List

import yaml


def set_seed(seed: int) -> None:
    """Cố định seed ngẫu nhiên giúp tái lập kết quả huấn luyện."""
    import random

    import torch

    random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def load_parallel_lines(src_path: str, tgt_path: str) -> tuple[List[str], List[str]]:
    """Đọc 2 file song ngữ (.en và .vi) đã làm sạch, kiểm tra khớp số dòng."""
    with open(src_path, "r", encoding="utf-8") as f:
        src_lines = [line.strip() for line in f if line.strip()]
    with open(tgt_path, "r", encoding="utf-8") as f:
        tgt_lines = [line.strip() for line in f if line.strip()]
    assert len(src_lines) == len(tgt_lines), (
        f"Số dòng lệch nhau: {src_path} có {len(src_lines)} dòng, "
        f"{tgt_path} có {len(tgt_lines)} dòng"
    )
    return src_lines, tgt_lines


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Huấn luyện Transformer from Scratch (En -> Vi)")
    parser.add_argument(
        "--config",
        type=str,
        default="configs/transformer_base.yaml",
        help="Đường dẫn tới file YAML cấu hình (mặc định: configs/transformer_base.yaml)",
    )
    parser.add_argument(
        "--lite",
        action="store_true",
        help="Bật chế độ V0 Lite (d_model=256, num_layers=4, d_ff=1024) để chạy kiểm chứng nhanh",
    )
    parser.add_argument(
        "--resume",
        type=str,
        default=None,
        help="Đường dẫn file checkpoint (.pt) để huấn luyện tiếp",
    )
    parser.add_argument(
        "--max-val-samples",
        type=int,
        default=200,
        help="Số câu tối đa giải mã trên tập Val sau mỗi epoch để đo Val BLEU nhanh",
    )
    return parser.parse_args()


def main(config_path: str = "configs/transformer_base.yaml", lite: bool = False, resume: str | None = None, max_val_samples: int = 200) -> None:
    import csv

    import torch

    from src.data.dataset import TranslationDataset, build_dataloader
    from src.data.tokenizer import SubwordTokenizer
    from src.evaluation.metrics import compute_metrics
    from src.inference.decode import greedy_decode
    from src.model.transformer import Transformer
    from src.training.loss import build_criterion
    from src.training.optimizer import NoamScheduler
    from src.training.trainer import Trainer

    # ---------------------------------------------------------------------
    # BƯỚC 1: Thiết lập môi trường & seed
    # ---------------------------------------------------------------------
    with open(config_path, "r", encoding="utf-8") as f:
        cfg: Dict[str, Any] = yaml.safe_load(f)

    print(f"[Train] Đã nạp cấu hình: {cfg['project']['name']} (lite={lite})")

    set_seed(cfg["project"]["seed"])
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[Train] Thiết bị: {device}")

    model_cfg = dict(cfg["model"])
    if lite:
        # Baseline V0 Lite: ghi đè tạm trong bộ nhớ (KHÔNG sửa file YAML!)
        model_cfg.update(
            dict(
                d_model=256,
                n_heads=4,
                num_encoder_layers=4,
                num_decoder_layers=4,
                d_ff=1024,
            )
        )
        print("[Train] Chế độ V0 Lite (d_model=256, num_layers=4, d_ff=1024)")

    # ---------------------------------------------------------------------
    # BƯỚC 2: Nạp Tokenizer & DataLoader (module của Tùng)
    # ---------------------------------------------------------------------
    sp_model_path = Path(cfg["data"]["processed_dir"]) / "spm.model"
    tokenizer = SubwordTokenizer(model_path=str(sp_model_path))

    raw_dir = Path(cfg["data"]["raw_dir"])
    train_src, train_tgt = load_parallel_lines(str(raw_dir / "train.en"), str(raw_dir / "train.vi"))
    val_src, val_tgt = load_parallel_lines(str(raw_dir / "val.en"), str(raw_dir / "val.vi"))
    print(f"[Train] Train: {len(train_src)} cặp câu | Val: {len(val_src)} cặp câu")

    max_seq_len = cfg["data"]["max_seq_len"]
    train_dataset = TranslationDataset(train_src, train_tgt, tokenizer, max_len=max_seq_len)
    val_dataset = TranslationDataset(val_src, val_tgt, tokenizer, max_len=max_seq_len)
    train_loader = build_dataloader(train_dataset, cfg["training"]["batch_size"], pad_id=cfg["data"]["pad_id"], shuffle=True)
    val_loader = build_dataloader(val_dataset, cfg["training"]["batch_size"], pad_id=cfg["data"]["pad_id"], shuffle=False)

    # ---------------------------------------------------------------------
    # BƯỚC 3: Khởi tạo mô hình Transformer (module của Hương)
    # ---------------------------------------------------------------------
    model = Transformer(
        src_vocab_size=cfg["data"]["vocab_size"],
        tgt_vocab_size=cfg["data"]["vocab_size"],
        d_model=model_cfg["d_model"],
        n_heads=model_cfg["n_heads"],
        num_encoder_layers=model_cfg["num_encoder_layers"],
        num_decoder_layers=model_cfg["num_decoder_layers"],
        d_ff=model_cfg["d_ff"],
        dropout=model_cfg["dropout"],
        max_len=max_seq_len,
        pad_id=cfg["data"]["pad_id"],
    ).to(device)
    n_params = sum(p.numel() for p in model.parameters())
    print(f"[Train] Số tham số mô hình: {n_params:,}")

    # ---------------------------------------------------------------------
    # BƯỚC 4: Optimizer, NoamScheduler, Criterion, Trainer
    # ---------------------------------------------------------------------
    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=0.0,
        betas=tuple(cfg["training"]["betas"]),
        eps=cfg["training"]["eps"],
    )
    scheduler = NoamScheduler(
        optimizer,
        d_model=model_cfg["d_model"],
        warmup_steps=cfg["training"]["warmup_steps"],
    )
    criterion = build_criterion(
        pad_id=cfg["data"]["pad_id"],
        label_smoothing=cfg["training"]["label_smoothing"],
    )
    trainer = Trainer(
        model,
        optimizer,
        scheduler,
        criterion,
        device,
        grad_clip=cfg["training"]["grad_clip"],
        pad_id=cfg["data"]["pad_id"],
    )
    start_epoch = 1
    if resume:
        start_epoch = trainer.load_checkpoint(resume)["epoch"] + 1
        print(f"[Train] Resume từ {resume} -> bắt đầu từ epoch {start_epoch}")

    # ---------------------------------------------------------------------
    # BƯỚC 5: Hàm giải mã & đánh giá (module của Hương)
    # ---------------------------------------------------------------------
    decode_fn = lambda m, src: greedy_decode(
        m,
        src,
        bos_id=cfg["data"]["bos_id"],
        eos_id=cfg["data"]["eos_id"],
        max_len=cfg["inference"]["max_decode_len"],
    )

    # ---------------------------------------------------------------------
    # BƯỚC 6: Vòng lặp huấn luyện (ADR-MT-002: best theo val_bleu, KHÔNG theo val_loss)
    # ---------------------------------------------------------------------
    ckpt_dir = Path(cfg["training"]["checkpoint_dir"])
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    history: List[Dict[str, float]] = []

    for epoch in range(start_epoch, cfg["training"]["num_epochs"] + 1):
        train_loss = trainer.train_one_epoch(train_loader)
        val_loss = trainer.compute_val_loss(val_loader)
        metrics = trainer.evaluate_translation(
            val_loader,
            decode_fn,
            tokenizer,
            compute_metrics,
            max_samples=max_val_samples,
        )
        print(
            f"Epoch {epoch} | train_loss={train_loss:.4f} | val_loss={val_loss:.4f} "
            f"| val_bleu={metrics['bleu']:.2f} | val_chrf={metrics['chrf']:.2f}"
        )
        history.append(
            {
                "epoch": epoch,
                "train_loss": round(train_loss, 4),
                "val_loss": round(val_loss, 4),
                "val_bleu": round(metrics["bleu"], 2),
                "val_chrf": round(metrics["chrf"], 2),
            }
        )

        # Luôn lưu last.pt để có thể resume
        trainer.save_checkpoint(str(ckpt_dir / "last.pt"), epoch, metrics["bleu"], metrics["chrf"], val_loss)

        # Chỉ cập nhật best_bleu.pt khi val_bleu đạt kỷ lục mới
        if metrics["bleu"] > trainer.best_bleu:
            trainer.best_bleu = metrics["bleu"]
            trainer.save_checkpoint(str(ckpt_dir / "best_bleu.pt"), epoch, metrics["bleu"], metrics["chrf"], val_loss)
            print(f"[Train] ★ Best BLEU mới: {metrics['bleu']:.2f} tại epoch {epoch} -> đã lưu best_bleu.pt")

    # ---------------------------------------------------------------------
    # BƯỚC 7: Lưu lịch sử ra CSV phục vụ biểu đồ Train Loss vs Val BLEU (Ngày 4–5)
    # ---------------------------------------------------------------------
    if history:
        csv_path = ckpt_dir / "training_history.csv"
        with open(csv_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(history[0].keys()))
            writer.writeheader()
            writer.writerows(history)
        print(f"[Train] Đã lưu lịch sử huấn luyện: {csv_path}")


if __name__ == "__main__":
    args = parse_args()
    main(
        config_path=args.config,
        lite=args.lite,
        resume=args.resume,
        max_val_samples=args.max_val_samples,
    )
