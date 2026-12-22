# Machine Translator (Anh – Việt) – Transformer from Scratch

Dự án xây dựng mô hình **Transformer Encoder–Decoder từ đầu bằng PyTorch** cho bài toán Dịch máy Anh → Việt (IWSLT 2015).

## Thành viên nhóm
- **Hoàng Lâm Tùng:** `src/model/embeddings.py`, `attention.py`, `masks.py`, `src/data/*`, `tests/test_attention_masks.py`
- **Doãn Duy Lợi:** `src/model/layers.py`, `encoder.py`, `src/training/*`, `train.py`, `tests/test_encoder.py`
- **Hoàng Thị Linh Hương:** `src/model/decoder.py`, `transformer.py`, `src/inference/*`, `src/evaluation/*`, `evaluate.py`, `app/demo.py`, `tests/test_decoder_transformer.py`

Xem chi tiết phân công, hợp đồng Tensor Shape và lộ trình 5 ngày tại:
- `docs/Phan_cong_nhiem_vu_Transformer_from_Scratch.md`
- `docs/Phan_cong_nhiem_vu_Transformer_from_Scratch.docx`

## Cài đặt nhanh
```bash
pip install -r requirements.txt
pytest tests/
```
