"""
[Phụ trách: Doãn Duy Lợi]
Script chính cho nhánh Cải tiến V2: Fine-tuning `vinai/vinai-translate-en2vi-v2`
trên dữ liệu song ngữ Luật pháp & Văn bản Hành chính Nhà nước (Anh -> Việt).

Bối cảnh kiến trúc (ADR-MT-001 & ADR-MT-002):
- Mô hình nền: `vinai/vinai-translate-en2vi-v2` (mBART 448M tham số, hỗ trợ tối đa 1024 tokens,
  phù hợp các điều khoản luật dài mà Transformer Scratch max_seq_len=256 bị cắt ngắn).
- Bắt buộc cấu hình `src_lang="en_XX"`, `tgt_lang="vi_VN"` và `forced_bos_token_id` cho mBART.
- Chọn best checkpoint bằng `metric_for_best_model="bleu"` (SacreBLEU, tokenize='13a'), KHÔNG dùng `eval_loss`.
- Tầng kiểm thử: Script chạy train thuộc **Tầng B** (cần GPU Colab/Kaggle T4 + `transformers`,
  `datasets`, `peft`, `sacrebleu`, `accelerate`); hàm `load_pairs` và `build_compute_metrics` có unit test Tầng A.

Cách chạy dự kiến trên GPU (Colab / Kaggle):
    python scripts/finetune_vinai_v2.py \
        --train-en data/raw/train.en --train-vi data/raw/train.vi \
        --val-en data/raw/val.en --val-vi data/raw/val.vi \
        --output-dir checkpoints/vinai_v2_legal \
        --use-lora --fp16 --num-epochs 3
"""
import argparse
from pathlib import Path
from typing import Any, Dict, List, Optional


MODEL_ID = "vinai/vinai-translate-en2vi-v2"
BLEU_TOKENIZE = "13a"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fine-tune vinai/vinai-translate-en2vi-v2 (V2)")
    parser.add_argument("--model-id", type=str, default=MODEL_ID)
    parser.add_argument("--train-en", type=str, default="data/raw/train.en")
    parser.add_argument("--train-vi", type=str, default="data/raw/train.vi")
    parser.add_argument("--val-en", type=str, default="data/raw/val.en")
    parser.add_argument("--val-vi", type=str, default="data/raw/val.vi")
    parser.add_argument("--output-dir", type=str, default="checkpoints/vinai_v2_legal")
    parser.add_argument("--merge-and-save-dir", type=str, default=None, help="Nếu đặt, gộp LoRA và lưu bản merged sau khi train")
    parser.add_argument("--max-length", type=int, default=512, help="Có thể nâng lên 1024 nếu đủ VRAM")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--grad-accum-steps", type=int, default=4)
    parser.add_argument("--learning-rate", type=float, default=3e-5)
    parser.add_argument("--num-epochs", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-train-samples", type=int, default=0, help="Giới hạn số câu train cho smoke test (0 = toàn bộ)")
    parser.add_argument("--max-val-samples", type=int, default=0, help="Giới hạn số câu val (0 = toàn bộ)")
    parser.add_argument("--resume-from-checkpoint", type=str, default=None, help="Đường dẫn checkpoint hoặc 'auto' để tìm checkpoint mới nhất")
    parser.add_argument("--fp16", action="store_true", help="Bật FP16 giảm VRAM trên GPU T4")
    parser.add_argument("--use-lora", action="store_true", help="Fine-tune tiết kiệm VRAM bằng LoRA (peft)")
    parser.add_argument("--lora-r", type=int, default=16)
    parser.add_argument("--lora-alpha", type=int, default=32)
    parser.add_argument(
        "--lora-modules",
        type=str,
        default="q_proj,k_proj,v_proj,out_proj",
        help="Các lớp Attention gắn LoRA, cách nhau bởi dấu phẩy (V2 cũ dùng q_proj,v_proj)",
    )
    parser.add_argument(
        "--early-stopping-patience",
        type=int,
        default=2,
        help="Dừng sớm sau N epoch eval_bleu không tăng (0 = tắt)",
    )
    return parser.parse_args()


def load_pairs(en_path: str, vi_path: str, max_samples: int = 0) -> Dict[str, List[str]]:
    """Đọc 2 file song ngữ (.en/.vi), kiểm tra khớp số dòng và cắt tùy chọn cho smoke test."""
    with open(en_path, "r", encoding="utf-8") as f:
        en = [line.strip() for line in f if line.strip()]
    with open(vi_path, "r", encoding="utf-8") as f:
        vi = [line.strip() for line in f if line.strip()]
    assert len(en) == len(vi), f"Lệch số dòng: {en_path} ({len(en)}) vs {vi_path} ({len(vi)})"
    if max_samples > 0:
        en = en[:max_samples]
        vi = vi[:max_samples]
    return {"en": en, "vi": vi}


def resolve_resume_checkpoint(resume_arg: Optional[str], output_dir: str) -> Optional[str]:
    """Xử lý --resume-from-checkpoint: 'auto' tự tìm checkpoint-* lớn nhất trong output_dir."""
    if not resume_arg:
        return None
    if resume_arg.lower() != "auto":
        return resume_arg
    out_path = Path(output_dir)
    if not out_path.exists():
        return None
    ckpts = sorted(
        [p for p in out_path.glob("checkpoint-*") if p.is_dir()],
        key=lambda p: int(p.name.split("-")[-1]) if p.name.split("-")[-1].isdigit() else -1,
    )
    return str(ckpts[-1]) if ckpts else None


def build_compute_metrics(tokenizer: Any):
    """
    Tạo hàm `compute_metrics(eval_preds)` trả về `{"bleu": ..., "chrf": ...}`
    cho `Seq2SeqTrainer` của Hugging Face (đồng bộ tokenize='13a' với src/evaluation/metrics.py).
    """
    import numpy as np
    import sacrebleu

    def compute_metrics(eval_preds):
        preds, labels = eval_preds
        if isinstance(preds, tuple):
            preds = preds[0]
        # HF dùng -100 để ignore loss / pad predictions; batch_decode sẽ lỗi hoặc ra rác nếu gặp -100
        preds = np.where(preds == -100, tokenizer.pad_token_id, preds)
        labels = np.where(labels == -100, tokenizer.pad_token_id, labels)
        decoded_preds = tokenizer.batch_decode(preds, skip_special_tokens=True)
        decoded_labels = tokenizer.batch_decode(labels, skip_special_tokens=True)
        decoded_preds = [p.strip() for p in decoded_preds]
        decoded_labels = [l.strip() for l in decoded_labels]

        bleu = sacrebleu.corpus_bleu(decoded_preds, [decoded_labels], tokenize=BLEU_TOKENIZE).score
        chrf = sacrebleu.corpus_chrf(decoded_preds, [decoded_labels], word_order=2).score
        return {"bleu": round(bleu, 2), "chrf": round(chrf, 2)}

    return compute_metrics


def main() -> None:
    args = parse_args()
    print(f"[V2 Fine-tune] Chuẩn bị fine-tune {args.model_id} -> {args.output_dir}")

    from datasets import Dataset
    from transformers import (
        AutoModelForSeq2SeqLM,
        AutoTokenizer,
        DataCollatorForSeq2Seq,
        Seq2SeqTrainer,
        Seq2SeqTrainingArguments,
    )

    # ---------------------------------------------------------------------
    # BƯỚC 1: Nạp tokenizer & model từ Hugging Face và khóa forced_bos_token_id
    # ---------------------------------------------------------------------
    tokenizer = AutoTokenizer.from_pretrained(args.model_id, src_lang="en_XX", tgt_lang="vi_VN")
    model = AutoModelForSeq2SeqLM.from_pretrained(args.model_id)
    vi_lang_id = tokenizer.lang_code_to_id["vi_VN"]
    # mBART gốc (VinAI-v2) dùng decoder_start_token_id = vi_VN (KHÔNG dùng forced_bos_token_id)
    model.config.decoder_start_token_id = vi_lang_id
    model.config.forced_bos_token_id = None
    if getattr(model, "generation_config", None) is not None:
        model.generation_config.decoder_start_token_id = vi_lang_id
        model.generation_config.forced_bos_token_id = None
    print(f"[V2 Fine-tune] Đã nạp model. decoder_start_token_id={vi_lang_id}")

    # ---------------------------------------------------------------------
    # BƯỚC 2: (Tùy chọn) Bọc LoRA để chạy mượt trên Colab T4 16GB
    # ---------------------------------------------------------------------
    if args.use_lora:
        from peft import LoraConfig, TaskType, get_peft_model

        target_modules = [m.strip() for m in args.lora_modules.split(",") if m.strip()]
        lora_cfg = LoraConfig(
            task_type=TaskType.SEQ_2_SEQ_LM,
            r=args.lora_r,
            lora_alpha=args.lora_alpha,
            lora_dropout=0.05,
            target_modules=target_modules,
        )
        print(f"[V2 Fine-tune] LoRA r={args.lora_r}, alpha={args.lora_alpha}, target_modules={target_modules}")
        model = get_peft_model(model, lora_cfg)
        model.print_trainable_parameters()

    # ---------------------------------------------------------------------
    # BƯỚC 3: Đọc dữ liệu song ngữ & tokenize
    # ---------------------------------------------------------------------
    def tokenize_fn(examples):
        return tokenizer(
            examples["en"],
            text_target=examples["vi"],
            max_length=args.max_length,
            truncation=True,
        )

    train_raw = load_pairs(args.train_en, args.train_vi, max_samples=args.max_train_samples)
    val_raw = load_pairs(args.val_en, args.val_vi, max_samples=args.max_val_samples)
    print(f"[V2 Fine-tune] Train: {len(train_raw['en'])} câu | Val: {len(val_raw['en'])} câu")

    train_ds = Dataset.from_dict(train_raw).map(tokenize_fn, batched=True, remove_columns=["en", "vi"])
    val_ds = Dataset.from_dict(val_raw).map(tokenize_fn, batched=True, remove_columns=["en", "vi"])

    # ---------------------------------------------------------------------
    # BƯỚC 4: Seq2SeqTrainingArguments (ADR-MT-002: best theo bleu, KHÔNG dùng eval_loss)
    # ---------------------------------------------------------------------
    training_args = Seq2SeqTrainingArguments(
        output_dir=args.output_dir,
        predict_with_generate=True,
        generation_max_length=args.max_length,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="bleu",
        greater_is_better=True,
        fp16=args.fp16,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum_steps,
        learning_rate=args.learning_rate,
        num_train_epochs=args.num_epochs,
        seed=args.seed,
        save_total_limit=2,
        logging_steps=50,
        report_to="none",
    )

    # ---------------------------------------------------------------------
    # BƯỚC 5: DataCollator & Seq2SeqTrainer
    # ---------------------------------------------------------------------
    callbacks = []
    if args.early_stopping_patience > 0:
        from transformers import EarlyStoppingCallback

        callbacks.append(EarlyStoppingCallback(early_stopping_patience=args.early_stopping_patience))
        print(f"[V2 Fine-tune] Bật EarlyStoppingCallback(patience={args.early_stopping_patience}) theo eval_bleu")

    data_collator = DataCollatorForSeq2Seq(tokenizer, model=model)
    trainer = Seq2SeqTrainer(
        model=model,
        args=training_args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        data_collator=data_collator,
        compute_metrics=build_compute_metrics(tokenizer),
        callbacks=callbacks,
    )

    resume_ckpt = resolve_resume_checkpoint(args.resume_from_checkpoint, args.output_dir)
    if resume_ckpt:
        print(f"[V2 Fine-tune] Resume từ checkpoint: {resume_ckpt}")
    trainer.train(resume_from_checkpoint=resume_ckpt)

    # ---------------------------------------------------------------------
    # BƯỚC 6: Lưu best model/adapter & tokenizer (và gộp LoRA nếu yêu cầu)
    # ---------------------------------------------------------------------
    trainer.save_model(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)
    print(f"[V2 Fine-tune] Hoàn tất. Đã lưu model/adapter vào {args.output_dir}")

    if args.use_lora and args.merge_and_save_dir:
        merged_model = trainer.model.merge_and_unload()
        merged_model.config.decoder_start_token_id = vi_lang_id
        merged_model.config.forced_bos_token_id = None
        if getattr(merged_model, "generation_config", None) is not None:
            merged_model.generation_config.decoder_start_token_id = vi_lang_id
            merged_model.generation_config.forced_bos_token_id = None
        merged_model.save_pretrained(args.merge_and_save_dir)
        tokenizer.save_pretrained(args.merge_and_save_dir)
        print(f"[V2 Fine-tune] Đã gộp LoRA và lưu model đầy đủ vào {args.merge_and_save_dir}")

    print("[V2 Fine-tune] Bước tiếp: chạy benchmark_models.py so sánh V2 Zero-shot vs V2 Fine-tuned.")


if __name__ == "__main__":
    main()
