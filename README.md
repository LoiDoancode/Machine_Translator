# Machine Translator (Anh – Việt) – Transformer from Scratch

Dịch máy: tiếng Anh → tiếng Việt và ngược lại (trọng tâm ứng dụng: **Tài liệu Luật pháp & Văn bản hành chính Nhà nước**).

Dự án xây dựng mô hình **Transformer Encoder–Decoder từ đầu bằng PyTorch** (Baseline V0/V1) để cả nhóm nắm vững kiến trúc lõi, đồng thời thiết kế lộ trình nâng cấp lên mô hình tiền huấn luyện (**`vinai/vinai-translate-en2vi-v2`** – max 1024 token, và **`TranslateGemma 4B/12B`** chạy local) để đạt độ chuẩn xác thuật ngữ pháp lý và triển khai nội bộ bảo mật.

## Thành viên nhóm
- **Hoàng Lâm Tùng:** `src/model/embeddings.py`, `attention.py`, `masks.py`, `src/data/*`, `tests/test_attention_masks.py`
- **Doãn Duy Lợi:** `src/model/layers.py`, `encoder.py`, `src/training/*`, `train.py`, `tests/test_encoder.py`
- **Hoàng Thị Linh Hương:** `src/model/decoder.py`, `transformer.py`, `src/inference/*`, `src/evaluation/*`, `evaluate.py`, `app/demo.py`, `tests/test_decoder_transformer.py`

## Tài liệu dự án (`docs/`)
- `docs/De_xuat_Du_an_Dich_may_Anh_Viet.docx` — Đề xuất dự án hoàn chỉnh (Mục tiêu/Pain Point Luật & Hành chính, Đầu vào Vocab–Đầu ra, Baseline → Cải tiến, Đánh giá không dùng Val Loss)
- `docs/Phan_cong_nhiem_vu_Transformer_from_Scratch.md` & `.docx` — Phân công nhiệm vụ 3 thành viên (lộ trình 5 ngày & Hợp đồng Tensor Shape)
- `docs/Transformer_from_Scratch.docx` — Tài liệu kỹ thuật chi tiết cho Baseline V0/V1 Transformer from Scratch
- `docs/Finetune_VinAI_Translate_v2.docx` — Hướng dẫn chi tiết Cải tiến 2 (V2): Fine-tuning `vinai/vinai-translate-en2vi-v2` (mBART 448M, max 1024 token) cho Luật pháp & Hành chính

## Cài đặt nhanh & Tải dữ liệu mới (PhoMT + MTet + Luật)
Xem hướng dẫn từng bước tại `HUONG_DAN_CAI_DAT.txt`:
```bash
pip install -r requirements.txt
python scripts/download_legal_phomt.py
pytest tests/
```
