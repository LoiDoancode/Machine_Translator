# HANDOFF — 2026-12-22

> ⚠**ĐỪNG TIN NGUYÊN VĂN file này** — luôn đối chiếu `git log` / `git status` / code thật trước khi hành động. Nguồn sự thật đầy đủ là [`roadmap.md`](roadmap.md) `§TODO`; file này chỉ là con trỏ, sống-ngắn (`CLAUDE.md` §L6).

## 1. Vừa xong
- Đã lọc và kích hoạt khung tài liệu + quy tắc vận hành agent cho `Machine_Translator`: đưa `CLAUDE.md` và `AGENT.md` ra thư mục gốc, khởi tạo bộ Tier 0 trong `docs/` (`README.md`, `glossary.md`, `adr-log.md`, `context-map.md`, `roadmap.md`, `HANDOFF.md`) và xoá thư mục `claude.general/` dư thừa.

## 2. ĐANG DỞ (việc kế tiếp ngay)
- Chạy `pytest tests/` để xác nhận trạng thái Tầng A hiện tại của codebase.
- Kiểm tra `benchmark_models.py` (đang untracked trong `git status`) và quyết định thêm `~$*.docx` vào `.gitignore`.

## 3. Việc còn mở
- Xem nguồn duy nhất tại [`roadmap.md`](roadmap.md) `§TODO`.

## 4. Tham chiếu
- [docs/README.md](README.md) — Doc Index.
- [docs/Phan_cong_nhiem_vu_Transformer_from_Scratch.md](Phan_cong_nhiem_vu_Transformer_from_Scratch.md) — Phân công & Hợp đồng Tensor Shape.
