"""
[Phụ trách: Doãn Duy Lợi]
Bộ 3 Unit Tests (Tầng A — chạy thuần CPU) kiểm tra toàn bộ khối do Lợi phụ trách:
  1. `test_encoder_output_shape`        — Kiểm tra shape & không NaN của FFN, SublayerConnection, Encoder.
  2. `test_encoder_gradient_flow`       — Kiểm tra backward pass chạy thông, mọi tham số có gradient hợp lệ.
  3. `test_noam_scheduler_peak_at_warmup` — Kiểm tra đường cong Noam LR đạt đỉnh đúng tại `step == warmup_steps`.

HƯỚNG DẪN CHẠY CHO LỢI:
- Sau khi hoàn thiện `layers.py`, `encoder.py`, `optimizer.py` (và Tùng đã xong `attention.py`),
  hãy XÓA các dòng `@pytest.mark.skip(...)` tương ứng rồi chạy:
      $env:PYTHONPATH="."; python -m pytest tests/test_encoder.py -v
- Lưu ý: `test_noam_scheduler_peak_at_warmup` KHÔNG phụ thuộc vào code của Tùng — Lợi có thể
  bỏ skip và chạy test này NGAY sau khi code xong `src/training/optimizer.py`!
"""
import pytest
import torch
import torch.nn as nn


def test_encoder_output_shape():
    """
    DoD (1/3):
    - PositionwiseFeedForward giữ nguyên shape (B, L, d_model).
    - SublayerConnection giữ nguyên shape (B, L, d_model).
    - Encoder (N lớp) xuất memory đúng shape (B, Ls, d_model) và không chứa NaN.
    """
    from src.model.encoder import Encoder
    from src.model.layers import PositionwiseFeedForward, SublayerConnection

    B, Ls, d_model = 2, 12, 64

    # 1. Kiểm tra FFN độc lập
    ffn = PositionwiseFeedForward(d_model=d_model, d_ff=128, dropout=0.1)
    x = torch.randn(B, Ls, d_model)
    ffn_out = ffn(x)
    assert ffn_out.shape == (B, Ls, d_model)
    assert not torch.isnan(ffn_out).any()

    # 2. Kiểm tra SublayerConnection (Pre-LN) độc lập
    sublayer = SublayerConnection(d_model=d_model, dropout=0.1)
    sub_out = sublayer(x, ffn)
    assert sub_out.shape == (B, Ls, d_model)
    assert not torch.isnan(sub_out).any()

    # 3. Kiểm tra Encoder xếp chồng nhiều lớp
    enc = Encoder(num_layers=2, d_model=d_model, n_heads=4, d_ff=128, dropout=0.1)
    src_mask = torch.ones((B, 1, 1, Ls), dtype=torch.bool)
    memory = enc(x, src_mask)

    assert memory.shape == (B, Ls, d_model)
    assert not torch.isnan(memory).any()


def test_encoder_gradient_flow():
    """
    DoD (2/3):
    - Lan truyền ngược (backward) qua toàn bộ Encoder không phát sinh NaN/Inf.
    - Mọi tham số cần học (requires_grad=True) đều nhận được gradient khác None.
    """
    from src.model.encoder import Encoder

    torch.manual_seed(42)
    B, Ls, d_model = 2, 10, 64
    enc = Encoder(num_layers=2, d_model=d_model, n_heads=4, d_ff=128, dropout=0.0)
    src_emb = torch.randn(B, Ls, d_model, requires_grad=True)
    src_mask = torch.ones((B, 1, 1, Ls), dtype=torch.bool)

    # Giả lập 2 vị trí cuối bị padding (False) để kiểm tra mask không làm sinh NaN khi backward
    src_mask[:, :, :, -2:] = False

    memory = enc(src_emb, src_mask)
    loss = memory.sum()
    loss.backward()

    assert src_emb.grad is not None
    assert not torch.isnan(src_emb.grad).any()

    for name, param in enc.named_parameters():
        if param.requires_grad:
            assert param.grad is not None, f"Tham số {name} không nhận được gradient!"
            assert not torch.isnan(param.grad).any(), f"Gradient của {name} chứa NaN!"
            assert not torch.isinf(param.grad).any(), f"Gradient của {name} chứa Inf!"


def test_noam_scheduler_peak_at_warmup():
    """
    DoD (3/3):
    - LR tăng dần trong giai đoạn warmup (1 -> warmup_steps).
    - LR đạt giá trị lớn nhất ĐÚNG tại step == warmup_steps.
    - LR giảm dần sau warmup (step > warmup_steps).
    - Gọi `scheduler.step()` cập nhật đúng `param_groups[0]['lr']` của optimizer.
    """
    from src.training.optimizer import NoamScheduler

    d_model = 64
    warmup_steps = 100
    dummy_model = nn.Linear(d_model, d_model)
    optimizer = torch.optim.Adam(dummy_model.parameters(), lr=0.0, betas=(0.9, 0.98), eps=1e-9)
    scheduler = NoamScheduler(optimizer, d_model=d_model, warmup_steps=warmup_steps)

    # Kiểm tra an toàn với step <= 0
    assert scheduler.get_lr(0) > 0.0

    # Ghi lại đường cong LR qua 250 bước
    lrs = []
    for _ in range(250):
        lr = scheduler.step()
        lrs.append(lr)
        assert optimizer.param_groups[0]["lr"] == pytest.approx(lr)

    # Giai đoạn warmup: tăng nghiêm ngặt
    for i in range(warmup_steps - 1):
        assert lrs[i] < lrs[i + 1], f"LR phải tăng trong warmup (step {i + 1} -> {i + 2})"

    # Đỉnh LR phải nằm đúng tại step == warmup_steps (index = warmup_steps - 1)
    peak_idx = max(range(len(lrs)), key=lambda idx: lrs[idx])
    assert peak_idx == warmup_steps - 1, f"Đỉnh LR ở step {peak_idx + 1}, kỳ vọng {warmup_steps}"

    # Giai đoạn sau warmup: giảm nghiêm ngặt
    for i in range(warmup_steps, len(lrs) - 1):
        assert lrs[i] > lrs[i + 1], f"LR phải giảm sau warmup (step {i + 1} -> {i + 2})"
