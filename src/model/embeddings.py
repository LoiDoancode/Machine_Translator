"""
[Phụ trách: Hoàng Lâm Tùng]
Token Embedding (nhân hệ số sqrt(d_model)) + Sinusoidal Positional Encoding.

Interface Contract:
    Input:  x có shape (B, L), kiểu LongTensor
    Output: Tensor có shape (B, L, d_model)
"""
import math
import torch
import torch.nn as nn


class TokenEmbedding(nn.Module):
    def __init__(self, vocab_size: int, d_model: int, pad_id: int = 0):
        super().__init__()
        self.d_model = d_model
        self.embedding = nn.Embedding(vocab_size, d_model, padding_idx=pad_id)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # TODO: trả về self.embedding(x) * math.sqrt(self.d_model)
        raise NotImplementedError


class PositionalEncoding(nn.Module):
    def __init__(self, d_model: int, max_len: int = 512, dropout: float = 0.1):
        super().__init__()
        self.dropout = nn.Dropout(dropout)
        # TODO: tính ma trận sin/cos (1, max_len, d_model) và đăng ký bằng self.register_buffer("pe", pe)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # TODO: cộng pe[:, :x.size(1), :] vào x rồi đi qua dropout
        raise NotImplementedError
