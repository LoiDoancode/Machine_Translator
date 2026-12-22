"""
[Phụ trách: Doãn Duy Lợi]
EncoderLayer và Encoder (xếp chồng N lớp).

Interface Contract:
    Input:
        src_emb:  (B, Ls, d_model)
        src_mask: (B, 1, 1, Ls)
    Output:
        memory:   (B, Ls, d_model)
"""
import torch
import torch.nn as nn

from src.model.attention import MultiHeadAttention
from src.model.layers import PositionwiseFeedForward, SublayerConnection


class EncoderLayer(nn.Module):
    def __init__(self, d_model: int, n_heads: int, d_ff: int, dropout: float = 0.1):
        super().__init__()
        self.self_attn = MultiHeadAttention(d_model, n_heads, dropout)
        self.ffn = PositionwiseFeedForward(d_model, d_ff, dropout)
        self.sublayer1 = SublayerConnection(d_model, dropout)
        self.sublayer2 = SublayerConnection(d_model, dropout)

    def forward(self, x: torch.Tensor, src_mask: torch.Tensor) -> torch.Tensor:
        # TODO:
        # 1. x = self.sublayer1(x, lambda t: self.self_attn(t, t, t, src_mask))
        # 2. x = self.sublayer2(x, self.ffn)
        # 3. return x
        raise NotImplementedError


class Encoder(nn.Module):
    def __init__(self, num_layers: int, d_model: int, n_heads: int, d_ff: int, dropout: float = 0.1):
        super().__init__()
        self.layers = nn.ModuleList([
            EncoderLayer(d_model, n_heads, d_ff, dropout) for _ in range(num_layers)
        ])
        self.norm = nn.LayerNorm(d_model)

    def forward(self, src_emb: torch.Tensor, src_mask: torch.Tensor) -> torch.Tensor:
        # TODO: cho src_emb lần lượt đi qua từng layer trong self.layers rồi qua self.norm
        raise NotImplementedError
