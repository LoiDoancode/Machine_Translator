---
trigger: always_on
description: Tự động nạp bộ quy chuẩn tài liệu (CLAUDE.md) và quy tắc vận hành (AGENT.md) của dự án Machine_Translator ở đầu mỗi phiên làm việc.
---

# Quy tắc tự động nạp Playbook dự án Machine_Translator (MT)

Trước khi chỉnh sửa code, viết tài liệu, hoặc thực hiện tác vụ kỹ thuật trong repo `Machine_Translator`, bạn **BẮT BUỘC** đọc và tuân thủ các nguồn sự thật gốc sau (không tự bịa quy tắc):

1. `AGENT.md` — Ranh giới hành động, kỷ luật cấu hình/checkpoint, phân tầng test A (`pytest tests/`) vs B (`train.py`/`evaluate.py`/`benchmark_models.py`), đặt tên code tiếng Anh, và bước tự-review + bằng chứng trước khi báo "xong".
2. `CLAUDE.md` — Phương pháp luận tài liệu (8 luật bất di bất dịch, mức S, O7-B, kỷ luật số liệu cho báo cáo đánh giá).
3. `docs/README.md` — Bản đồ tài liệu Tier 0 (`glossary.md`, `adr-log.md`, `context-map.md`) và tài liệu phân công.
4. Khi tiếp tục công việc dở hoặc cập nhật tiến độ: kiểm tra `docs/HANDOFF.md` và `docs/roadmap.md` (`§TODO` — nguồn việc duy nhất theo O7-B).
