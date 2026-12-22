"""
[Phụ trách: Hoàng Lâm Tùng]
Scaled Dot-Product Attention & Multi-Head Attention (dùng chung cho Self-Attention và Cross-Attention).

Interface Contract:
    Input:
        q:    (B, Lq, d_model)
        k, v: (B, Lk, d_model)
        mask: (B, 1, Lq, Lk) hoặc broadcast được (bool: True = giữ, False = che)
    Output:
        out:  (B, Lq, d_model)
"""
import math
import torch
import torch.nn as nn


def scaled_dot_product_attention(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    mask: torch.Tensor | None = None,
    dropout: nn.Dropout | None = None,
):
    """
    q: (B, H, Lq, d_k), k: (B, H, Lk, d_k), v: (B, H, Lk, d_k)
    Trả về: (output, attention_weights)
    """
    # TODO:
    # 1. scores = (q @ k.transpose(-2, -1)) / math.sqrt(d_k)
    # 2. Nếu có mask: scores = scores.masked_fill(~mask, -1e9)
    # 3. attn = torch.softmax(scores, dim=-1) -> dropout (nếu có)
    # 4. return attn @ v, attn
    raise NotImplementedError


class MultiHeadAttention(nn.Module):
    def __init__(self, d_model: int, n_heads: int, dropout: float = 0.1):
        super().__init__()
        assert d_model % n_heads == 0, "d_model phải chia hết cho n_heads"
        self.d_model = d_model
        self.n_heads = n_heads
        self.d_k = d_model // n_heads

        # TODO: khởi tạo 4 lớp Linear: w_q, w_k, w_v, w_o và dropout

    def forward(
        self,
        q: torch.Tensor,
        k: torch.Tensor,
        v: torch.Tensor,
        mask: torch.Tensor | None = None,
    ) -> torch.Tensor:
        # TODO:
        # 1. Chiếu Linear & tách thành (B, n_heads, L, d_k)
        # 2. Gọi scaled_dot_product_attention(...)
        # 3. Ghép heads về lại (B, Lq, d_model) và đi qua w_o
        raise NotImplementedError
