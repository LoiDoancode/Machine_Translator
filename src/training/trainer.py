"""
[Phụ trách: Doãn Duy Lợi]
Vòng lặp huấn luyện & kiểm định (Teacher Forcing, Gradient Clipping, Checkpoint).

LƯU Ý QUAN TRỌNG VỀ ĐÁNH GIÁ TRONG BÀI TOÁN THỰC TẾ:
- KHÔNG dùng `val_loss` làm tiêu chí chính để chọn mô hình tốt nhất (best checkpoint),
  vì `val_loss` đo dưới chế độ Teacher Forcing (bị lệch Exposure Bias) và phạt sai cả
  những bản dịch đồng nghĩa đúng nghĩa/đúng luật.
- Chỉ dùng `val_loss` để theo dõi hội tụ (xem có bị overfitting hay phân kỳ không).
- Chọn best checkpoint dựa trên `val_bleu` (SacreBLEU) hoặc `val_chrf` sau khi giải mã thật!
"""
from typing import Callable, Dict, Optional
import torch


class Trainer:
    def __init__(
        self,
        model,
        optimizer,
        scheduler,
        criterion,
        device,
        grad_clip: float = 1.0,
    ):
        self.model = model
        self.optimizer = optimizer
        self.scheduler = scheduler
        self.criterion = criterion
        self.device = device
        self.grad_clip = grad_clip
        self.best_bleu = -1.0

    def train_one_epoch(self, train_loader) -> float:
        """
        Huấn luyện 1 epoch với Teacher Forcing:
            tgt_input  = tgt[:, :-1]   # bỏ token cuối (<eos>)
            tgt_target = tgt[:, 1:]    # bỏ token đầu (<bos>)
        Trả về: train_loss trung bình.
        """
        raise NotImplementedError

    @torch.no_grad()
    def compute_val_loss(self, val_loader) -> float:
        """Tính Validation Loss (chỉ dùng để theo dõi đường cong hội tụ, KHÔNG chọn best model)."""
        raise NotImplementedError

    @torch.no_grad()
    def evaluate_translation(
        self,
        val_loader,
        decode_fn: Callable,
        tokenizer,
        compute_metrics_fn: Callable,
    ) -> Dict[str, float]:
        """
        Đánh giá chất lượng dịch THỰC TẾ trên tập Validation:
        1. Gọi `decode_fn` (Greedy/Beam Search của Hương) để sinh câu tiếng Việt thật (không Teacher Forcing).
        2. Dùng `tokenizer.decode(...)` chuyển IDs -> văn bản.
        3. Gọi `compute_metrics_fn(preds, refs)` trả về {"bleu": ..., "chrf": ..., "ter": ...}.
        """
        raise NotImplementedError

    def save_checkpoint(
        self,
        path: str,
        epoch: int,
        val_bleu: float,
        val_chrf: float = 0.0,
        val_loss: Optional[float] = None,
    ) -> None:
        """Lưu checkpoint khi `val_bleu` (chất lượng dịch thực tế) đạt đỉnh mới."""
        raise NotImplementedError
