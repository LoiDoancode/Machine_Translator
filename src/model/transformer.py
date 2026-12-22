"""
[Phụ trách: Hoàng Thị Linh Hương]
Lắp ráp toàn bộ kiến trúc Transformer (Embedding [Tùng] + Encoder [Lợi] + Decoder [Hương] + Generator).

Interface Contract:
    Input:  src (B, Ls), tgt (B, Lt) [LongTensor]
    Output: logits (B, Lt, tgt_vocab_size)
"""
import torch
import torch.nn as nn

from src.model.embeddings import TokenEmbedding, PositionalEncoding
from src.model.masks import make_padding_mask, make_decoder_mask
from src.model.encoder import Encoder
from src.model.decoder import Decoder


class Transformer(nn.Module):
    def __init__(
        self,
        src_vocab_size: int,
        tgt_vocab_size: int,
        d_model: int = 512,
        n_heads: int = 8,
        num_encoder_layers: int = 6,
        num_decoder_layers: int = 6,
        d_ff: int = 2048,
        dropout: float = 0.1,
        max_len: int = 512,
        pad_id: int = 0,
    ):
        super().__init__()
        self.pad_id = pad_id
        self.src_embed = TokenEmbedding(src_vocab_size, d_model, pad_id)
        self.tgt_embed = TokenEmbedding(tgt_vocab_size, d_model, pad_id)
        self.pos_enc = PositionalEncoding(d_model, max_len, dropout)

        self.encoder = Encoder(num_encoder_layers, d_model, n_heads, d_ff, dropout)
        self.decoder = Decoder(num_decoder_layers, d_model, n_heads, d_ff, dropout)
        self.generator = nn.Linear(d_model, tgt_vocab_size)

        self._init_weights()

    def _init_weights(self) -> None:
        """Khởi tạo Xavier Uniform giúp Transformer hội tụ ổn định ngay từ đầu."""
        for p in self.parameters():
            if p.dim() > 1:
                nn.init.xavier_uniform_(p)

    def encode(self, src: torch.Tensor, src_mask: torch.Tensor) -> torch.Tensor:
        """Tách riêng bước encode để tái sử dụng hiệu quả khi chạy Beam Search."""
        # TODO: return self.encoder(self.pos_enc(self.src_embed(src)), src_mask)
        raise NotImplementedError

    def decode(
        self,
        tgt: torch.Tensor,
        memory: torch.Tensor,
        src_mask: torch.Tensor,
        tgt_mask: torch.Tensor,
    ) -> torch.Tensor:
        # TODO: return self.decoder(self.pos_enc(self.tgt_embed(tgt)), memory, src_mask, tgt_mask)
        raise NotImplementedError

    def forward(self, src: torch.Tensor, tgt: torch.Tensor) -> torch.Tensor:
        # TODO:
        # 1. Tạo src_mask và tgt_mask (masks.py)
        # 2. memory = self.encode(src, src_mask)
        # 3. dec_out = self.decode(tgt, memory, src_mask, tgt_mask)
        # 4. return self.generator(dec_out)
        raise NotImplementedError
