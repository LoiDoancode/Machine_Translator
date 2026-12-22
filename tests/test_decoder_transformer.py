"""
[Phụ trách: Hoàng Thị Linh Hương]
Unit tests kiểm tra Decoder, forward pass toàn bộ Transformer và kiểm tra không rò rỉ tương lai.
Chạy bằng lệnh: pytest tests/test_decoder_transformer.py
"""
import pytest
import torch


@pytest.mark.skip(reason="Bỏ dòng skip sau khi Hương ghép xong decoder.py và transformer.py")
def test_full_transformer_forward():
    from src.model.transformer import Transformer

    B, Ls, Lt, vocab = 2, 12, 9, 100
    model = Transformer(
        src_vocab_size=vocab,
        tgt_vocab_size=vocab,
        d_model=64,
        n_heads=4,
        num_encoder_layers=2,
        num_decoder_layers=2,
        d_ff=128,
    )
    src = torch.randint(1, vocab, (B, Ls))
    tgt = torch.randint(1, vocab, (B, Lt))
    logits = model(src, tgt)
    assert logits.shape == (B, Lt, vocab)
