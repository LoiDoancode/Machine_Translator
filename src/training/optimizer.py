"""
[Phụ trách: Doãn Duy Lợi]
Noam Learning Rate Scheduler chuẩn bài báo Attention Is All You Need (2017):
    lr = d_model^(-0.5) * min(step^(-0.5), step * warmup_steps^(-1.5))
"""
import torch


class NoamScheduler:
    def __init__(self, optimizer: torch.optim.Optimizer, d_model: int, warmup_steps: int = 4000):
        self.optimizer = optimizer
        self.d_model = d_model
        self.warmup_steps = warmup_steps
        self.step_num = 0

    def get_lr(self, step: int) -> float:
        # TODO: tính lr theo công thức Noam
        raise NotImplementedError

    def step(self) -> float:
        """Tăng step_num, cập nhật lr cho optimizer và trả về lr hiện tại."""
        raise NotImplementedError
