"""
[Phụ trách: Hoàng Lâm Tùng]
Tạo Padding Mask và Causal (Look-Ahead) Mask.

Quy ước chung (Interface Contract):
    Kiểu bool: True = GIỮ LẠI (được phép chú ý), False = CHE ĐI (bỏ qua).
"""
import torch


def make_padding_mask(seq: torch.Tensor, pad_id: int = 0) -> torch.Tensor:
    """
    seq: (B, L) -> trả về (B, 1, 1, L) kiểu bool.
    """
    # TODO: return (seq != pad_id).unsqueeze(1).unsqueeze(2)
    raise NotImplementedError


def make_causal_mask(size: int, device: torch.device | None = None) -> torch.Tensor:
    """
    Trả về ma trận tam giác dưới shape (1, 1, size, size) kiểu bool
    để Decoder không nhìn thấy token tương lai.
    """
    # TODO: torch.tril(torch.ones((size, size), dtype=torch.bool, device=device)).unsqueeze(0).unsqueeze(0)
    raise NotImplementedError


def make_decoder_mask(tgt: torch.Tensor, pad_id: int = 0) -> torch.Tensor:
    """Kết hợp Padding Mask và Causal Mask cho Decoder -> shape (B, 1, Lt, Lt)."""
    # TODO: make_padding_mask(tgt, pad_id) & make_causal_mask(tgt.size(1), device=tgt.device)
    raise NotImplementedError
