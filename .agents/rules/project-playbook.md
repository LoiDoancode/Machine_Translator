---
trigger: always_on
description: Tự động nạp bộ quy chuẩn tài liệu (CLAUDE.md) và quy tắc vận hành (AGENT.md) của dự án Machine_Translator ở đầu mỗi phiên làm việc.
---

# Quy tắc tự động nạp Playbook dự án Machine_Translator (MT)

Trước khi chỉnh sửa code, viết tài liệu, hoặc thực hiện tác vụ kỹ thuật trong repo `Machine_Translator`, bạn **BẮT BUỘC gọi `read_file`** để đọc các nguồn sự thật gốc sau (không bỏ qua, không suy đoán từ trí nhớ):

1. `AGENT.md` — Ranh giới hành động, phân tầng test A (`pytest tests/`) vs B (`train.py`/`evaluate.py`/`benchmark_models.py`), và tự-review bằng chứng trước khi báo "xong".
2. `CLAUDE.md` — Phương pháp luận tài liệu (8 luật bất di bất dịch, mức S, O7-B, kỷ luật số liệu).
3. `docs/README.md` — Bản đồ Tier 0 (`glossary.md`, `adr-log.md`, `context-map.md`).
4. Khi tiếp tục việc dở hoặc cập nhật tiến độ: đọc `docs/HANDOFF.md` và `docs/roadmap.md` (`§TODO` — nguồn việc duy nhất theo O7-B).

## Ràng buộc cứng áp dụng ngay mỗi lượt (tóm tắt từ `AGENT.md` / `CLAUDE.md`)
- **§0 Giao tiếp (Pyramid Principle):** Kết luận (+ khuyến nghị nếu cần quyết) ngay câu đầu; thân ≤ 4 ý cùng loại; số liệu/lệnh/bằng chứng ở dưới.
- **§1 Ranh giới cấu hình:** Không tự sửa `configs/transformer_base.yaml` hoặc ghi đè `data/processed/` / checkpoint khi chưa có yêu cầu tường minh.
- **§3 SSOT công việc (O7-B):** Đổi code/script/doc thì cập nhật `docs/roadmap.md §TODO` (và `adr-log.md` nếu đảo quyết định) cùng commit.
- **§6 Bằng chứng trước khi tuyên bố:** Chỉ nói "xong" sau khi chạy lệnh kiểm tra thật trong phiên này.
- **§9 Đặt tên tiếng Anh:** Mọi tên file, thư mục, biến, hàm, class, test, nhánh luôn là tiếng Anh ASCII (không dùng tiếng Việt không dấu).
