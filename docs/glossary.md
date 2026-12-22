# Glossary — Machine_Translator (MT)

> **Mã:** MT-DOC-01 | **Phiên bản:** 0.1.0 | **Ngày:** 2026-12-22 | **Trạng thái:** 🟡 Draft
> **Lịch sử bump:** 0.1.0 (2026-12-22, tạo mới): trích xuất các khái niệm cốt lõi từ `README.md` và `docs/Phan_cong_nhiem_vu_Transformer_from_Scratch.md`.
> **Depends On:** — (Tier 0, không phụ thuộc doc khác)
> **Nguồn:** `README.md`, `docs/Phan_cong_nhiem_vu_Transformer_from_Scratch.md`

## Kiến trúc Transformer & Dữ liệu

| ID | Thuật ngữ | Tên trong code (EN) | Định nghĩa | Trạng thái | Nguồn |
|---|---|---|---|---|---|
| GLOSS-MT-001 | Token Embedding | `TokenEmbedding` | Lớp nhúng chỉ số token sang vector `d_model`, nhân thêm `sqrt(d_model)` để cân bằng độ lớn với tín hiệu vị trí. | 🔒 Locked | `Phan_cong_nhiem_vu_Transformer_from_Scratch.md` §2.1 |
| GLOSS-MT-002 | Positional Encoding | `PositionalEncoding` | Mã hóa vị trí bằng hàm `sin`/`cos` cộng vào embedding giúp Transformer nhận biết thứ tự từ khi xử lý song song. | 🔒 Locked | `Phan_cong_nhiem_vu_Transformer_from_Scratch.md` §2.1 |
| GLOSS-MT-003 | Padding Mask | `src_mask` | Mask boolean shape `(B, 1, 1, L)` (`True` = giữ) che các token `<pad>` để Attention không dồn trọng số vào vùng đệm. | 🔒 Locked | `Phan_cong_nhiem_vu_Transformer_from_Scratch.md` §2.1, §3 |
| GLOSS-MT-004 | Causal (Look-Ahead) Mask | `tgt_mask` | Ma trận tam giác dưới shape `(1, 1, L, L)` che các token tương lai của câu đích trong Masked Self-Attention của Decoder. | 🔒 Locked | `Phan_cong_nhiem_vu_Transformer_from_Scratch.md` §2.1, §3 |
| GLOSS-MT-005 | Hợp đồng Tensor Shape | `Interface Contract` | Quy ước cố định về chiều tensor vào/ra giữa các khối `embeddings`, `attention`, `masks`, `encoder`, `decoder`, `transformer` để 3 thành viên code song song khớp nhau. | 🔒 Locked | `Phan_cong_nhiem_vu_Transformer_from_Scratch.md` §3 |

## Huấn luyện & Đánh giá

| ID | Thuật ngữ | Tên trong code (EN) | Định nghĩa | Trạng thái | Nguồn |
|---|---|---|---|---|---|
| GLOSS-MT-006 | Teacher Forcing | `teacher_forcing` | Chiến lược huấn luyện đưa chuỗi đích thật dịch phải vào Decoder để tính song song toàn câu thay vì tự hồi quy từng token. | 🔒 Locked | `Phan_cong_nhiem_vu_Transformer_from_Scratch.md` §2.2 |
| GLOSS-MT-007 | Term Accuracy | `term_accuracy` | Tỉ lệ dịch chính xác các thuật ngữ chuyên ngành Luật pháp & Văn bản hành chính trong câu đích so với bộ thuật ngữ chuẩn. | 🟡 Proposed | `Phan_cong_nhiem_vu_Transformer_from_Scratch.md` đầu trang |

## Nhập nhằng đã giải quyết

- **`Val Loss` ≠ tiêu chí chọn Best Model.** `Val Loss` chỉ dùng để theo dõi sự hội tụ trong lúc huấn luyện; tiêu chí chọn & lưu best checkpoint bắt buộc dựa trên điểm giải mã thật (`SacreBLEU`, `chrF++`, `COMET/xCOMET`, `Term Accuracy`), xem `ADR-MT-002`.
- **`src_mask` (`Padding Mask`) ≠ `tgt_mask` (`Causal Mask`).** `src_mask` che vị trí `<pad>` trên câu nguồn; `tgt_mask` kết hợp che `<pad>` và che các vị trí tương lai trên câu đích.

## Thuật ngữ CỐ Ý chưa đưa vào (kèm trigger)

⏸ **Hoãn — Trigger:** Danh mục thuật ngữ pháp lý Song ngữ Anh–Việt chi tiết và tiêu chí chấm `COMET/xCOMET` sẽ bổ sung vào Glossary khi triển khai bộ đánh giá chuyên sâu cho `benchmark_models.py` (Ngày 4).

## Đọc tiếp
- [adr-log.md](adr-log.md) — quyết định kiến trúc đứng sau các thuật ngữ này.
