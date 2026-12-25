"""
[Phụ trách: Doãn Duy Lợi]
Noam Learning Rate Scheduler chuẩn bài báo "Attention Is All You Need" (Vaswani et al., 2017):

    lr(step) = factor * d_model^(-0.5) * min(step^(-0.5), step * warmup_steps^(-1.5))

Ý nghĩa đường cong LR:
- Giai đoạn Warmup (`1 <= step <= warmup_steps`): LR tăng TUYẾN TÍNH từ gần 0 lên đỉnh.
  Giúp Adam tích lũy thống kê phương sai (m, v) ổn định trước khi cập nhật bước lớn.
- Giai đoạn Decay (`step > warmup_steps`): LR giảm dần theo tỉ lệ nghịch căn bậc hai `step^(-0.5)`.
- Đỉnh LR nằm ĐÚNG tại `step == warmup_steps`.

Tiêu chí hoàn thành (DoD):
- `get_lr(step)` xử lý an toàn trường hợp `step <= 0` (không chia cho 0 / không NaN).
- `step()` tăng `self.step_num`, ghi `lr` mới vào mọi `param_group` của `self.optimizer`.
- `test_noam_scheduler_peak_at_warmup` trong `tests/test_encoder.py` PASSED.
"""
from typing import Any, Dict

import torch


class NoamScheduler:
    """Bộ điều chỉnh Learning Rate Noam bọc quanh PyTorch Optimizer (thường là Adam)."""

    def __init__(
        self,
        optimizer: torch.optim.Optimizer,
        d_model: int,
        warmup_steps: int = 4000,
        factor: float = 1.0,
    ):
        """
        Tham số:
            optimizer   : Adam(model.parameters(), lr=0, betas=(0.9, 0.98), eps=1e-9)
            d_model     : kích thước chiều ẩn của Transformer (vd: 512)
            warmup_steps: số bước tăng ấm (mặc định 4000 trong configs/transformer_base.yaml)
            factor      : hệ số phóng đại toàn cục (mặc định 1.0)
        """
        if d_model <= 0:
            raise ValueError(f"d_model phải > 0, nhận được {d_model}")
        if warmup_steps <= 0:
            raise ValueError(f"warmup_steps phải > 0, nhận được {warmup_steps}")

        self.optimizer = optimizer
        self.d_model = d_model
        self.warmup_steps = warmup_steps
        self.factor = factor
        self.step_num = 0
        self._last_lr = 0.0

    def get_lr(self, step: int) -> float:
        """
        Tính giá trị learning rate tại bước `step` (1-indexed).

        Tham số:
            step: số thứ tự bước cập nhật (int >= 1)
        Trả về:
            lr (float)
        """
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (get_lr):
        # BƯỚC 1: Xử lý an toàn tránh chia cho 0 nếu ai đó truyền step <= 0:
        #           step = max(int(step), 1)
        # BƯỚC 2: Tính 2 nhánh trong hàm min(...):
        #           arg1 = step ** (-0.5)
        #           arg2 = step * (self.warmup_steps ** (-1.5))
        # BƯỚC 3: Nhân với hệ số scale:
        #           lr = self.factor * (self.d_model ** (-0.5)) * min(arg1, arg2)
        #           return float(lr)
        #
        # KIỂM TRA NHANH BẰNG TAY:
        # - Khi step == warmup_steps: arg1 == arg2 == warmup_steps^(-0.5) => ĐẠT ĐỈNH!
        # - Ví dụ d_model=512, warmup_steps=4000, factor=1.0:
        #   peak_lr = 512^(-0.5) * 4000^(-0.5) ≈ 0.00069877 (~7e-4).
        # =====================================================================
        step = max(int(step), 1)
        arg1 = step ** (-0.5)
        arg2 = step * (self.warmup_steps ** (-1.5))
        lr = self.factor * (self.d_model ** (-0.5)) * min(arg1, arg2)
        return float(lr)

    def step(self) -> float:
        """
        Tăng `self.step_num` lên 1, cập nhật `lr` cho toàn bộ `param_groups`
        của `self.optimizer`, lưu `self._last_lr` và trả về `lr` hiện tại.

        LƯU Ý THỨ TỰ GỌI TRONG TRAINER:
            optimizer.zero_grad()
            loss.backward()
            clip_grad_norm_(...)
            scheduler.step()   # hoặc optimizer.step() rồi scheduler.step()
            optimizer.step()   # nên gọi scheduler.step() TRƯỚC optimizer.step() ở bước đầu
                               # nếu khởi tạo Adam với lr=0!
        """
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (step):
        # BƯỚC 1: Tăng bộ đếm bước:
        #           self.step_num += 1
        # BƯỚC 2: Tính lr mới:
        #           lr = self.get_lr(self.step_num)
        # BƯỚC 3: Cập nhật lr vào mọi nhóm tham số trong optimizer:
        #           for param_group in self.optimizer.param_groups:
        #               param_group["lr"] = lr
        # BƯỚC 4: Lưu self._last_lr = lr và return lr
        # =====================================================================
        self.step_num += 1
        lr = self.get_lr(self.step_num)
        for param_group in self.optimizer.param_groups:
            param_group['lr'] = lr
        self._last_lr = lr
        return lr

    def state_dict(self) -> Dict[str, Any]:
        """Lưu trạng thái scheduler để resume training từ checkpoint."""
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (state_dict):
        # Trả về dict chứa: {"step_num": self.step_num, "d_model": self.d_model,
        #                    "warmup_steps": self.warmup_steps, "factor": self.factor}
        # =====================================================================
        return {
            "step_num": self.step_num,
            "d_model": self.d_model,
            "warmup_steps": self.warmup_steps,
            "factor": self.factor,
        }

    def load_state_dict(self, state_dict: Dict[str, Any]) -> None:
        """Khôi phục trạng thái scheduler khi load checkpoint."""
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (load_state_dict):
        # Cập nhật lại self.step_num, self.d_model, self.warmup_steps, self.factor
        # từ `state_dict`.
        # =====================================================================
        self.step_num = int(state_dict["step_num"])
        self.d_model = int(state_dict["d_model"])
        self.warmup_steps = int(state_dict["warmup_steps"])
        self.factor = float(state_dict.get("factor", 1.0))
