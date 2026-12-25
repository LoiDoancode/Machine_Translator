"""
[Phụ trách: Doãn Duy Lợi]
Kiến trúc EncoderLayer và Encoder (xếp chồng N lớp) cho Transformer from Scratch.

Phụ thuộc:
- `MultiHeadAttention` từ `src/model/attention.py` (Hoàng Lâm Tùng phụ trách).
- `PositionwiseFeedForward`, `SublayerConnection` từ `src/model/layers.py` (Lợi phụ trách).

Hợp đồng Tensor Shape (GLOSS-MT-005):
    Input:
        src_emb : (B, Ls, d_model) — đầu ra từ TokenEmbedding + PositionalEncoding
        src_mask: (B, 1, 1, Ls)    — Padding Mask (bool: True = giữ, False = che <pad>)
    Output:
        memory  : (B, Ls, d_model) — biểu diễn ngữ cảnh câu nguồn gửi sang Decoder (Hương)

Tiêu chí hoàn thành (DoD):
- Forward chạy đúng shape `(B, Ls, d_model)`, không có `NaN`.
- Backward pass chạy thông, mọi tham số đều nhận được gradient hợp lệ.
- `pytest tests/test_encoder.py` đạt 3/3 PASSED.
"""
import torch
import torch.nn as nn

from src.model.attention import MultiHeadAttention
from src.model.layers import PositionwiseFeedForward, SublayerConnection


class EncoderLayer(nn.Module):
    """
    Một tầng Encoder gồm 2 khối con (sub-layers) bọc bởi SublayerConnection (Pre-LN):
      1. Multi-Head Self-Attention (Q = K = V = x, dùng src_mask để che <pad>)
      2. Position-wise Feed-Forward Network (FFN)
    """

    def __init__(self, d_model: int, n_heads: int, d_ff: int, dropout: float = 0.1):
        super().__init__()
        self.self_attn = MultiHeadAttention(d_model, n_heads, dropout)
        self.ffn = PositionwiseFeedForward(d_model, d_ff, dropout)
        self.sublayer1 = SublayerConnection(d_model, dropout)
        self.sublayer2 = SublayerConnection(d_model, dropout)

    def forward(self, x: torch.Tensor, src_mask: torch.Tensor) -> torch.Tensor:
        """
        Tham số:
            x       : (B, Ls, d_model)
            src_mask: (B, 1, 1, Ls)
        Trả về:
            Tensor shape (B, Ls, d_model)
        """
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (EncoderLayer.forward):
        # BƯỚC 1: Cho x đi qua sublayer1 với Multi-Head Self-Attention:
        #   - Vì `SublayerConnection.forward` chỉ nhận hàm 1 tham số `t -> Tensor`,
        #     ta dùng lambda để truyền Q=t, K=t, V=t và src_mask:
        #       x = self.sublayer1(x, lambda t: self.self_attn(t, t, t, src_mask))
        # BƯỚC 2: Cho x đi qua sublayer2 với Feed-Forward Network:
        #       x = self.sublayer2(x, self.ffn)
        # BƯỚC 3: Trả về x (shape giữ nguyên (B, Ls, d_model)).
        #
        # LỖI HAY GẶP:
        # - Truyền nhầm `x` thay vì `t` bên trong lambda (`self.self_attn(x, x, x, ...)`),
        #   làm bỏ qua bước `self.norm(x)` của Pre-LN! Luôn dùng biến `t` của lambda.
        # =====================================================================
        x = self.sublayer1(x, lambda t: self.self_attn(t, t, t, src_mask))
        x = self.sublayer2(x, self.ffn)
        return x


class Encoder(nn.Module):
    """
    Bộ mã hóa gồm `num_layers` tầng `EncoderLayer` xếp chồng + 1 lớp `LayerNorm` cuối.
    Lớp `LayerNorm` cuối đặc biệt quan trọng khi dùng kiến trúc Pre-LN để chuẩn hóa
    đầu ra `memory` trước khi đưa vào Cross-Attention của Decoder.
    """

    def __init__(
        self,
        num_layers: int,
        d_model: int,
        n_heads: int,
        d_ff: int,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.layers = nn.ModuleList(
            [EncoderLayer(d_model, n_heads, d_ff, dropout) for _ in range(num_layers)]
        )
        self.norm = nn.LayerNorm(d_model)

    def forward(self, src_emb: torch.Tensor, src_mask: torch.Tensor) -> torch.Tensor:
        """
        Tham số:
            src_emb : (B, Ls, d_model)
            src_mask: (B, 1, 1, Ls)
        Trả về:
            memory  : (B, Ls, d_model)
        """
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (Encoder.forward):
        # BƯỚC 1: Khởi tạo x = src_emb
        # BƯỚC 2: Duyệt lần lượt qua từng tầng trong self.layers:
        #           for layer in self.layers:
        #               x = layer(x, src_mask)
        # BƯỚC 3: Chuẩn hóa đầu ra bằng self.norm(x) và trả về (đây chính là `memory`).
        # =====================================================================
        x = src_emb
        for layer in self.layers:
            x = layer(x, src_mask)
        return self.norm(x)
        
