"""
[Phụ trách: Hoàng Thị Linh Hương]
Các thuật toán giải mã tự hồi quy (Auto-regressive Decoding): Greedy Search & Beam Search.
"""
from typing import List
import torch


@torch.no_grad()
def greedy_decode(
    model,
    src: torch.Tensor,
    bos_id: int = 2,
    eos_id: int = 3,
    max_len: int = 128,
) -> List[int]:
    """Sinh từng token có xác suất cao nhất cho đến khi gặp <eos> hoặc đạt max_len."""
    raise NotImplementedError


@torch.no_grad()
def beam_search_decode(
    model,
    src: torch.Tensor,
    beam_size: int = 4,
    length_penalty: float = 0.6,
    bos_id: int = 2,
    eos_id: int = 3,
    max_len: int = 128,
) -> List[int]:
    """Giữ song song `beam_size` giả thuyết tốt nhất và chọn câu có điểm chuẩn hóa cao nhất."""
    raise NotImplementedError
