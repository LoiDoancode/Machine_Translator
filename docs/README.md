# Machine_Translator (MT) — Doc Index

> Bản đồ đọc cho toàn bộ tài liệu trong `docs/`. Người mới (và agent phiên sau) đọc file này TRƯỚC khi sửa code hay viết tài liệu mới.

> **Quy mô tài liệu (theo [`CLAUDE.md`](../CLAUDE.md) §2):** mức **S** — đồ án nhóm 3 người, 1 repo Python/PyTorch, tốc độ dev cao theo lộ trình 5 ngày. Lên mức **M** khi có consumer ngoài (API/SDK) hoặc tách nhiều service.
>
> **Đã chọn (`CLAUDE.md` §11):** O1-A (docs trong repo) · O2-A (gộp `adr-log.md`) · O3-A (Nygard) · O4-B (tên ngữ nghĩa) · O5-B (`git log`) · O6-B (link tại chỗ) · O7-B (`roadmap.md §TODO`, không dùng GitHub Issue/PR tự động) · O8-B (`README.md`) · O9-A (tài liệu tiếng Việt, code/file tiếng Anh) · O10-A (Mermaid) · O11-A (có `HANDOFF.md`).

## Tier 0 — đọc trước tiên

- **[glossary.md](glossary.md)** — Từ điển thuật ngữ (Ubiquitous Language), mỗi mục có ID `GLOSS-MT-*` và tên chuẩn trong code.
- **[adr-log.md](adr-log.md)** — Các quyết định kiến trúc & kỹ thuật (`ADR-MT-*`) kèm lý do và phương án đã loại.
- **[context-map.md](context-map.md)** — Ranh giới hệ thống và hợp đồng giữa các module (`src/data`, `src/model`, `src/training`, `src/inference`, `src/evaluation`, `app`).

## Tài liệu dự án & phân công

- **[Phan_cong_nhiem_vu_Transformer_from_Scratch.md](Phan_cong_nhiem_vu_Transformer_from_Scratch.md)** — Phân công chi tiết 3 thành viên (hướng V0/V1 Transformer from Scratch), Hợp đồng Tensor Shape và lộ trình 5 ngày.
- **[task_assignment_v2_vinai.md](task_assignment_v2_vinai.md)** — Phân công chi tiết 3 thành viên theo hướng V2 Fine-tune `vinai/vinai-translate-en2vi-v2` (Data/Glossary · LoRA/FP16 · Benchmark/Demo).
- **[v2_evaluation_report.md](v2_evaluation_report.md)** — Báo cáo đánh giá thật trên `legal_test` (`n=300`): so sánh định lượng & định tính V2 Zero-shot vs V2 Fine-tuned.
- **[roadmap.md](roadmap.md)** — Năng lực hiện có, mốc chính và nguồn `§TODO` duy nhất (theo O7-B).
- Tài liệu Word báo cáo/đề xuất gốc trong `docs/`:
  - `De_xuat_Du_an_Dich_may_Anh_Viet.docx`
  - `Transformer_from_Scratch.docx`
  - `Finetune_VinAI_Translate_v2.docx`
  - `Phan_cong_nhiem_vu_Transformer_from_Scratch.docx`

> **Đang tiếp tục việc dở?** Đọc **[HANDOFF.md](HANDOFF.md)** trước — trạng thái phiên gần nhất, việc đang dở, việc kế tiếp. File ngắn, sống-ngắn; nguồn sự thật đầy đủ vẫn là [`roadmap.md`](roadmap.md) `§TODO`.

## Quy tắc vận hành agent

[`../AGENT.md`](../AGENT.md) — ranh giới hành động · kỷ luật đổi cấu hình/checkpoint · nơi ghi việc (`docs/roadmap.md §TODO`) · phân tầng test A/B · **§6 bằng chứng trước khi tuyên bố (tự-review bắt buộc)**. [`../CLAUDE.md`](../CLAUDE.md) §0.5 yêu cầu agent đọc file đó đầu mỗi phiên.
