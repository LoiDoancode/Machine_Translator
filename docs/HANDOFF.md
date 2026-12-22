# HANDOFF — 2026-12-22

> ⚠**ĐỪNG TIN NGUYÊN VĂN file này** — luôn đối chiếu `git log` / `git status` / code thật trước khi hành động. Nguồn sự thật đầy đủ là [`roadmap.md`](roadmap.md) `§TODO`; file này chỉ là con trỏ, sống-ngắn (`CLAUDE.md` §L6).

## 1. Vừa xong
- Đã đồng bộ toàn bộ 4 điểm lệch với `AGENT.md` / `CLAUDE.md`:
  - Đổi tên `HUONG_DAN_CAI_DAT.txt` → `SETUP_GUIDE.txt` (tiếng Anh theo `AGENT.md` §9) và cập nhật `README.md`.
  - Đồng bộ Tier 0 (`docs/README.md`, `docs/adr-log.md` với `ADR-MT-004` cho nguồn dữ liệu streaming `PhoMT + MTet + Luật` và ghi chú bỏ `EnViT5` ở `ADR-MT-001`).
  - Thêm 5 unit test Tầng A thuần CPU cho `scripts/download_legal_phomt.py` (`tests/test_download_legal_phomt.py`) và chạy xác nhận: `5 passed, 3 skipped in 3.28s`.
  - Cập nhật `docs/roadmap.md §TODO` (nguồn sự thật duy nhất theo O7-B).
- Đã cập nhật Global Rule (`~/.gemini/GEMINI.md`) và Workspace Rule (`.agents/rules/project-playbook.md`).

## 2. ĐANG DỞ (việc kế tiếp ngay)
- Commit và push các thay đổi đồng bộ trên nhánh `Loi_MT` khi chủ dự án yêu cầu.
- Bắt đầu triển khai lõi Transformer (`src/data/*`, `src/model/*`) theo lộ trình Ngày 1–2 và bỏ `@pytest.mark.skip` ở 3 file test khung.

## 3. Việc còn mở
- Xem nguồn duy nhất tại [`roadmap.md`](roadmap.md) `§TODO`.

## 4. Tham chiếu
- [docs/README.md](README.md) — Doc Index.
- [docs/Phan_cong_nhiem_vu_Transformer_from_Scratch.md](Phan_cong_nhiem_vu_Transformer_from_Scratch.md) — Phân công & Hợp đồng Tensor Shape.
