"""
[Phụ trách: Hoàng Lâm Tùng]
Unit tests kiểm tra shape và tính đúng đắn của Embeddings, Attention và Masks.
Chạy bằng lệnh: pytest tests/test_attention_masks.py
"""
import pytest
import torch


@pytest.mark.skip(reason="Bỏ dòng skip sau khi Tùng hoàn thiện embeddings.py, attention.py, masks.py")
def test_attention_and_masks_shapes():
    from src.model.attention import MultiHeadAttention
    from src.model.masks import make_padding_mask, make_causal_mask

    B, L, d_model, n_heads = 2, 10, 64, 4
    x = torch.randn(B, L, d_model)
    seq = torch.tensor([[1, 2, 3, 0, 0, 0, 0, 0, 0, 0], [1, 2, 3, 4, 5, 0, 0, 0, 0, 0]])

    pad_mask = make_padding_mask(seq, pad_id=0)
    assert pad_mask.shape == (B, 1, 1, L)

    causal_mask = make_causal_mask(L)
    assert causal_mask.shape == (1, 1, L, L)

    mha = MultiHeadAttention(d_model=d_model, n_heads=n_heads)
    out = mha(x, x, x, mask=pad_mask)
    assert out.shape == (B, L, d_model)
