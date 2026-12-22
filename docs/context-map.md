# Context Map — Machine_Translator (MT)

> **Mã:** MT-DOC-03 | **Phiên bản:** 0.1.0 | **Ngày:** 2026-12-22 | **Trạng thái:** 🟡 Draft
> **Depends On:** [glossary.md](glossary.md) · [adr-log.md](adr-log.md)
> **Nguồn:** `README.md`, `docs/Phan_cong_nhiem_vu_Transformer_from_Scratch.md`

## 1. Ranh giới hệ thống & luồng dữ liệu

```mermaid
flowchart LR
    DATA["src/data<br/>Tokenizer & DataLoader"] -->|"src, tgt tensors"| MODEL["src/model<br/>Transformer Core"]
    MODEL -->|"logits"| TRAIN["src/training<br/>Loss, Noam LR, Trainer"]
    MODEL -->|"logits"| INFER["src/inference<br/>Greedy & Beam Search"]
    INFER -->|"translated text"| EVAL["src/evaluation<br/>SacreBLEU, chrF++, Term Acc"]
    INFER -->|"translated text"| APP["app/demo.py<br/>Gradio UI"]
```

## 2. Bảng "Sở hữu / KHÔNG làm"

| Module / Context | Sở hữu | KHÔNG làm |
|---|---|---|
| `src/data` | Huấn luyện/nạp SentencePiece (`tokenizer.py`), Dataset & `collate_fn` (`dataset.py`) | Không chứa logic kiến trúc Transformer hay tính loss |
| `src/model` | Toàn bộ kiến trúc lõi (`embeddings`, `attention`, `masks`, `layers`, `encoder`, `decoder`, `transformer`) tuân thủ `GLOSS-MT-005` (`ADR-MT-003`) | Không đọc file dữ liệu trực tiếp, không chứa vòng lặp training/IO checkpoint |
| `src/training` | Noam LR Scheduler (`optimizer.py`), Label Smoothing Loss (`loss.py`), vòng lặp Train/Val & lưu checkpoint (`trainer.py`) | Không định nghĩa lại lớp Transformer; không chọn best model thuần bằng `Val Loss` (`ADR-MT-002`) |
| `src/inference` | Giải mã tự hồi quy Greedy Search & Beam Search (`decode.py`) | Không tính điểm benchmark hay dựng giao diện |
| `src/evaluation` + `benchmark_models.py` | Đo `SacreBLEU`, `chrF++`, `TER`, `COMET/xCOMET`, `Term Accuracy` và so sánh các phiên bản mô hình | Không sửa trọng số mô hình |
| `app/demo.py` | Giao diện web demo Gradio cho người dùng nhập câu Anh ↔ Việt | Không chứa logic train hoặc tiền xử lý dữ liệu huấn luyện |

## 3. Bất biến khi tổ hợp

- Mọi tensor đi giữa `src/data` → `src/model` → `src/training` / `src/inference` phải khớp đúng Hợp đồng Tensor Shape (`GLOSS-MT-005`, chi tiết tại `Phan_cong_nhiem_vu_Transformer_from_Scratch.md` §3).
- Mọi unit test trong `tests/` (Tầng A) phải chạy được trên CPU không cần GPU hay checkpoint lớn (`AGENT.md` §4.3).

## Đọc tiếp
- [adr-log.md](adr-log.md) — các quyết định đứng sau phân ranh giới trên.
- [roadmap.md](roadmap.md) — lộ trình và danh sách `§TODO`.
