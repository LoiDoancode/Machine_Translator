"""
[Phụ trách: Doãn Duy Lợi]
Position-wise Feed-Forward Network (FFN) và khối SublayerConnection (Residual + LayerNorm).
Dùng chung cho cả EncoderLayer (Lợi) và DecoderLayer (Hương).
"""
from typing import Callable
import torch
import torch.nn as nn


class PositionwiseFeedForward(nn.Module):
    def __init__(self, d_model: int, d_ff: int, dropout: float = 0.1):
        super().__init__()
        # TODO: fc1(d_model -> d_ff), activation (ReLU/GELU), dropout, fc2(d_ff -> d_model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Input/Output shape: (B, L, d_model)."""
        raise NotImplementedError


class SublayerConnection(nn.Module):
    """Khối Residual Connection + LayerNorm (khuyến nghị Pre-LN để dễ hội tụ)."""

    def __init__(self, d_model: int, dropout: float = 0.1):
        super().__init__()
        self.norm = nn.LayerNorm(d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor, sublayer: Callable[[torch.Tensor], torch.Tensor]) -> torch.Tensor:
        # TODO (Pre-LN): return x + self.dropout(sublayer(self.norm(x)))
        raise NotImplementedError
