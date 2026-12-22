"""
[Phụ trách: Hoàng Thị Linh Hương]
DecoderLayer (Masked Self-Attention -> Cross-Attention -> FFN) và Decoder (xếp chồng N lớp).

Interface Contract:
    Input:
        tgt_emb:  (B, Lt, d_model)
        memory:   (B, Ls, d_model)  [đầu ra từ Encoder của Lợi]
        src_mask: (B, 1, 1, Ls)
        tgt_mask: (B, 1, Lt, Lt)
    Output:
        out:      (B, Lt, d_model)
"""
import torch
import torch.nn as nn

from src.model.attention import MultiHeadAttention
from src.model.layers import PositionwiseFeedForward, SublayerConnection


class DecoderLayer(nn.Module):
    def __init__(self, d_model: int, n_heads: int, d_ff: int, dropout: float = 0.1):
        super().__init__()
        self.self_attn = MultiHeadAttention(d_model, n_heads, dropout)
        self.cross_attn = MultiHeadAttention(d_model, n_heads, dropout)
        self.ffn = PositionwiseFeedForward(d_model, d_ff, dropout)

        self.sublayer1 = SublayerConnection(d_model, dropout)
        self.sublayer2 = SublayerConnection(d_model, dropout)
        self.sublayer3 = SublayerConnection(d_model, dropout)

    def forward(
        self,
        x: torch.Tensor,
        memory: torch.Tensor,
        src_mask: torch.Tensor,
        tgt_mask: torch.Tensor,
    ) -> torch.Tensor:
        # TODO:
        # 1. Masked Self-Attention:  x = self.sublayer1(x, lambda t: self.self_attn(t, t, t, tgt_mask))
        # 2. Cross-Attention (EN↔VI): x = self.sublayer2(x, lambda t: self.cross_attn(t, memory, memory, src_mask))
        # 3. Feed-Forward Network:   x = self.sublayer3(x, self.ffn)
        # 4. return x
        raise NotImplementedError


class Decoder(nn.Module):
    def __init__(self, num_layers: int, d_model: int, n_heads: int, d_ff: int, dropout: float = 0.1):
        super().__init__()
        self.layers = nn.ModuleList([
            DecoderLayer(d_model, n_heads, d_ff, dropout) for _ in range(num_layers)
        ])
        self.norm = nn.LayerNorm(d_model)

    def forward(
        self,
        tgt_emb: torch.Tensor,
        memory: torch.Tensor,
        src_mask: torch.Tensor,
        tgt_mask: torch.Tensor,
    ) -> torch.Tensor:
        # TODO: cho tgt_emb đi qua từng DecoderLayer rồi qua self.norm
        raise NotImplementedError
