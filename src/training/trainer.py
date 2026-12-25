"""
[Phụ trách: Doãn Duy Lợi]
Động cơ huấn luyện & kiểm định Transformer from Scratch (Teacher Forcing, Gradient Clipping,
theo dõi Val Loss và chọn Best Checkpoint theo chất lượng dịch thực tế).

QUY TẮC KIẾN TRÚC BẮT BUỘC (ADR-MT-002):
- `val_loss` CHỈ dùng để vẽ biểu đồ hội tụ (phát hiện overfitting / phân kỳ).
- TUYỆT ĐỐI KHÔNG dùng `val_loss` làm tiêu chí chọn best checkpoint, vì:
  1) Exposure Bias: `val_loss` tính dưới chế độ Teacher Forcing, khác lúc dịch thật.
  2) Phạt oan câu dịch đồng nghĩa nhưng vẫn đúng pháp lý.
  3) Nghịch lý Label Smoothing làm điểm loss bị chặn dưới.
- Tiêu chí lưu best checkpoint (`best_bleu.pt`): `val_bleu` (SacreBLEU) sau khi giải mã thật!

Tiêu chí hoàn thành (DoD):
- `train_one_epoch` chạy Teacher Forcing chuẩn (`tgt[:, :-1]` -> `tgt[:, 1:]`), có `clip_grad_norm_`.
- `compute_val_loss` chạy ở `model.eval()` + `@torch.no_grad()`.
- `evaluate_translation` gọi `decode_fn` (của Hương) + `tokenizer.decode` (của Tùng) + `compute_metrics_fn` (của Hương).
- `save_checkpoint` lưu đủ trọng số model, optimizer, scheduler, epoch và các chỉ số `val_bleu`, `val_chrf`, `val_loss`.
"""
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import torch
import torch.nn as nn


class Trainer:
    """Quản lý toàn bộ vòng lặp Train / Validation / Checkpoint cho V0 & V1."""

    def __init__(
        self,
        model: nn.Module,
        optimizer: torch.optim.Optimizer,
        scheduler: Any,
        criterion: nn.Module,
        device: torch.device | str,
        grad_clip: float = 1.0,
        pad_id: int = 0,
    ):
        self.model = model
        self.optimizer = optimizer
        self.scheduler = scheduler
        self.criterion = criterion
        self.device = torch.device(device)
        self.grad_clip = grad_clip
        self.pad_id = pad_id
        self.best_bleu = -1.0

    def train_one_epoch(self, train_loader) -> float:
        """
        Huấn luyện mô hình đúng 1 epoch theo chế độ Teacher Forcing (GLOSS-MT-006):
            tgt_input  = tgt[:, :-1]   # đầu vào Decoder: [<bos>, y1, y2, ..., y_{T-1}]
            tgt_target = tgt[:, 1:]    # nhãn cần dự đoán: [y1, y2, ..., y_{T-1}, <eos>]

        Trả về:
            train_loss trung bình của epoch (float).
        """
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (train_one_epoch):
        # BƯỚC 1: Chuyển mô hình sang chế độ train: `self.model.train()`
        #         Khởi tạo `total_loss = 0.0`, `num_batches = 0`.
        # BƯỚC 2: Lặp qua từng batch `for src, tgt in train_loader:`:
        #   2.1. Đưa `src`, `tgt` lên `self.device`.
        #   2.2. Tách Teacher Forcing:
        #          tgt_input = tgt[:, :-1]
        #          tgt_target = tgt[:, 1:]
        #   2.3. Xóa gradient cũ: `self.optimizer.zero_grad()`
        #   2.4. Forward pass:
        #          logits = self.model(src, tgt_input)   # shape: (B, Lt-1, V)
        #   2.5. Tính loss (nhớ flatten chiều B và Lt-1):
        #          vocab_size = logits.size(-1)
        #          loss = self.criterion(
        #              logits.reshape(-1, vocab_size),
        #              tgt_target.reshape(-1),
        #          )
        #   2.6. Backward pass: `loss.backward()`
        #   2.7. Cắt gradient chống nổ gradient:
        #          torch.nn.utils.clip_grad_norm_(self.model.parameters(), self.grad_clip)
        #   2.8. Cập nhật learning rate & trọng số:
        #          if self.scheduler is not None:
        #              self.scheduler.step()
        #          self.optimizer.step()
        #   2.9. Cộng dồn `total_loss += loss.item()`, `num_batches += 1`.
        # BƯỚC 3: Trả về `total_loss / max(num_batches, 1)`.
        #
        # LỖI HAY GẶP:
        # - Quên `reshape(-1, vocab_size)` sẽ gây lỗi shape ở `nn.CrossEntropyLoss`.
        # - Gọi `scheduler.step()` mỗi EPOCH thay vì mỗi BATCH (Noam phải step theo BATCH!).
        # =====================================================================
        self.model.train()
        total_loss = 0.0
        num_batches = 0

        for src, tgt in train_loader:
            src = src.to(self.device)
            tgt = tgt.to(self.device)

            tgt_input = tgt[:, :-1]   # [<bos>, y1, ..., y_{T-1}]
            tgt_target = tgt[:, 1:]   # [y1, ..., y_{T-1}, <eos>]

            self.optimizer.zero_grad()
            logits = self.model(src, tgt_input)  # (B, Lt-1, V)

            vocab_size = logits.size(-1)
            loss = self.criterion(
                logits.reshape(-1, vocab_size),
                tgt_target.reshape(-1),
            )
            loss.backward()
            torch.nn.utils.clip_grad_norm_(self.model.parameters(), self.grad_clip)

            if self.scheduler is not None:
                self.scheduler.step()
            self.optimizer.step()

            total_loss += loss.item()
            num_batches += 1

        return total_loss / max(num_batches, 1)

    @torch.no_grad()
    def compute_val_loss(self, val_loader) -> float:
        """
        Tính Validation Loss (CHỈ để vẽ biểu đồ hội tụ, KHÔNG chọn best model).

        Trả về:
            val_loss trung bình (float).
        """
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (compute_val_loss):
        # BƯỚC 1: Chuyển sang chế độ eval: `self.model.eval()`
        #         Khởi tạo `total_loss = 0.0`, `num_batches = 0`.
        # BƯỚC 2: Lặp qua `for src, tgt in val_loader:`:
        #   - Đưa `src`, `tgt` lên `self.device`.
        #   - Tách `tgt_input = tgt[:, :-1]`, `tgt_target = tgt[:, 1:]`.
        #   - Tính `logits = self.model(src, tgt_input)`.
        #   - Tính `loss = self.criterion(logits.reshape(-1, logits.size(-1)), tgt_target.reshape(-1))`.
        #   - Cộng dồn `total_loss += loss.item()`, `num_batches += 1`.
        # BƯỚC 3: Trả về `total_loss / max(num_batches, 1)`.
        # =====================================================================
        self.model.eval()
        total_loss = 0.0
        num_batches = 0

        for src, tgt in val_loader:
            src = src.to(self.device)
            tgt = tgt.to(self.device)

            tgt_input = tgt[:, :-1]
            tgt_target = tgt[:, 1:]

            logits = self.model(src, tgt_input)
            loss = self.criterion(
                logits.reshape(-1, logits.size(-1)),
                tgt_target.reshape(-1),
            )
            total_loss += loss.item()
            num_batches += 1

        return total_loss / max(num_batches, 1)

    @torch.no_grad()
    def evaluate_translation(
        self,
        val_loader,
        decode_fn: Callable,
        tokenizer: Any,
        compute_metrics_fn: Callable[[List[str], List[str]], Dict[str, float]],
        max_samples: Optional[int] = None,
    ) -> Dict[str, float]:
        """
        Đánh giá chất lượng dịch THỰC TẾ trên tập Validation (KHÔNG dùng Teacher Forcing):
        1. Gọi `decode_fn(self.model, src_single)` (Greedy/Beam Search của Hương)
           để sinh chuỗi token IDs tiếng Việt thật.
        2. Dùng `tokenizer.decode(ids)` (của Tùng) chuyển IDs -> câu tiếng Việt.
        3. Gọi `compute_metrics_fn(predictions, references)` (của Hương) trả về:
           {"bleu": ..., "chrf": ..., "ter": ...}.

        Tham số:
            val_loader        : DataLoader tập validation.
            decode_fn         : hàm giải mã nhận `(model, src_1xL)` trả về `List[int]`.
            tokenizer         : `SubwordTokenizer` có phương thức `.decode(List[int]) -> str`.
            compute_metrics_fn: hàm tính SacreBLEU/chrF/TER nhận `(preds, refs)`.
            max_samples       : giới hạn số câu decode lúc train cho nhanh (vd: 200 câu; None = toàn bộ).
        """
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (evaluate_translation):
        # BƯỚC 1: `self.model.eval()`
        #         Khởi tạo `predictions: List[str] = []`, `references: List[str] = []`.
        # BƯỚC 2: Lặp qua `for src, tgt in val_loader:`:
        #   - Đưa `src` lên `self.device`.
        #   - Lặp từng câu trong batch (`for i in range(src.size(0)):`):
        #     + Nếu `max_samples is not None and len(predictions) >= max_samples`: dừng sớm.
        #     + Lấy 1 câu nguồn giữ chiều batch: `src_single = src[i : i + 1]`  # shape (1, Ls)
        #     + Gọi hàm giải mã của Hương: `pred_ids = decode_fn(self.model, src_single)`
        #     + Lọc bỏ `self.pad_id` khỏi nhãn chuẩn `tgt[i].tolist()` trước khi decode reference.
        #     + Giải mã thành chuỗi:
        #         predictions.append(tokenizer.decode(pred_ids))
        #         references.append(tokenizer.decode(ref_ids))
        # BƯỚC 3: Gọi `metrics = compute_metrics_fn(predictions, references)` và trả về `metrics`.
        #
        # GỢI Ý TỐI ƯU TỐC ĐỘ:
        # - Khi train V0/V1 trên Colab T4, dùng `greedy_decode` + `max_samples=200` sau mỗi epoch
        #   để đánh giá nhanh; cuối cùng mới chạy `beam_search_decode(beam_size=4)` trên toàn tập test.
        # =====================================================================
        self.model.eval()
        predictions: List[str] = []
        references: List[str] = []

        for src, tgt in val_loader:
            src = src.to(self.device)
            for i in range(src.size(0)):
                if max_samples is not None and len(predictions) >= max_samples:
                    return compute_metrics_fn(predictions, references)

                src_single = src[i : i + 1]  # Giữ chiều batch: (1, Ls)
                pred_ids = decode_fn(self.model, src_single)
                ref_ids = [tid for tid in tgt[i].tolist() if tid != self.pad_id]

                predictions.append(tokenizer.decode(pred_ids))
                references.append(tokenizer.decode(ref_ids))

        return compute_metrics_fn(predictions, references)

    def save_checkpoint(
        self,
        path: str,
        epoch: int,
        val_bleu: float,
        val_chrf: float = 0.0,
        val_loss: Optional[float] = None,
    ) -> None:
        """
        Lưu checkpoint ra đĩa (tạo thư mục cha nếu chưa tồn tại).
        Được gọi khi `val_bleu` đạt kỷ lục mới hoặc lưu `last.pt` để resume.
        """
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (save_checkpoint):
        # BƯỚC 1: Đảm bảo thư mục cha tồn tại:
        #           ckpt_path = Path(path)
        #           ckpt_path.parent.mkdir(parents=True, exist_ok=True)
        # BƯỚC 2: Đóng gói dict `checkpoint`:
        #           checkpoint = {
        #               "epoch": epoch,
        #               "model_state_dict": self.model.state_dict(),
        #               "optimizer_state_dict": self.optimizer.state_dict(),
        #               "scheduler_state_dict": self.scheduler.state_dict() if self.scheduler else None,
        #               "val_bleu": val_bleu,
        #               "val_chrf": val_chrf,
        #               "val_loss": val_loss,
        #               "best_bleu": self.best_bleu,
        #           }
        # BƯỚC 3: Lưu bằng `torch.save(checkpoint, ckpt_path)`.
        # =====================================================================
        ckpt_path = Path(path)
        ckpt_path.parent.mkdir(parents=True, exist_ok=True)
        checkpoint = {
            "epoch": epoch,
            "model_state_dict": self.model.state_dict(),
            "optimizer_state_dict": self.optimizer.state_dict(),
            "scheduler_state_dict": self.scheduler.state_dict() if self.scheduler else None,
            "val_bleu": val_bleu,
            "val_chrf": val_chrf,
            "val_loss": val_loss,
            "best_bleu": self.best_bleu,
        }
        torch.save(checkpoint, ckpt_path)

    def load_checkpoint(self, path: str) -> Dict[str, Any]:
        """Khôi phục trọng số model, optimizer, scheduler từ file checkpoint để train tiếp."""
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (load_checkpoint):
        # BƯỚC 1: `ckpt = torch.load(path, map_location=self.device)`
        # BƯỚC 2: `self.model.load_state_dict(ckpt["model_state_dict"])`
        # BƯỚC 3: Nếu có `"optimizer_state_dict"` -> `self.optimizer.load_state_dict(...)`
        #         Nếu có `"scheduler_state_dict"` và `self.scheduler` -> `self.scheduler.load_state_dict(...)`
        # BƯỚC 4: Cập nhật `self.best_bleu = ckpt.get("best_bleu", -1.0)` và trả về `ckpt`.
        # =====================================================================
        ckpt = torch.load(path, map_location=self.device)
        self.model.load_state_dict(ckpt["model_state_dict"])
        if "optimizer_state_dict" in ckpt and ckpt["optimizer_state_dict"] is not None:
            self.optimizer.load_state_dict(ckpt["optimizer_state_dict"])
        if (
            self.scheduler is not None
            and "scheduler_state_dict" in ckpt
            and ckpt["scheduler_state_dict"] is not None
        ):
            self.scheduler.load_state_dict(ckpt["scheduler_state_dict"])
        self.best_bleu = float(ckpt.get("best_bleu", -1.0))
        return ckpt
