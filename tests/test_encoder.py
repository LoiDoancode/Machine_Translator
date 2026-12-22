"""
[Phụ trách: Doãn Duy Lợi]
Unit tests kiểm tra shape của FFN, Encoder và đường cong NoamScheduler.
Chạy bằng lệnh: pytest tests/test_encoder.py
"""
import pytest
import torch


@pytest.mark.skip(reason="Bỏ dòng skip sau khi Lợi hoàn thiện layers.py, encoder.py, optimizer.py")
def test_encoder_output_shape():
    from src.model.encoder import Encoder

    B, Ls, d_model = 2, 12, 64
    enc = Encoder(num_layers=2, d_model=d_model, n_heads=4, d_ff=128)
    src_emb = torch.randn(B, Ls, d_model)
    src_mask = torch.ones((B, 1, 1, Ls), dtype=torch.bool)

    memory = enc(src_emb, src_mask)
    assert memory.shape == (B, Ls, d_model)
    assert not torch.isnan(memory).any()
