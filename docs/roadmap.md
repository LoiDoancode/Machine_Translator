# Roadmap & TODO — Machine_Translator (MT)

> **Nguồn sự thật duy nhất cho việc đang mở (O7-B).** Mọi vòng "raise issue → fix → verify" ghi vào mục `§3 TODO` bên dưới; không tạo `ISSUES.md` hay `CHANGELOG.md` rời (`CLAUDE.md` §L2).

## 1. Mốc chính (Lộ trình 5 ngày)

Chi tiết phân công 3 thành viên (Hoàng Lâm Tùng, Doãn Duy Lợi, Hoàng Thị Linh Hương) xem tại [Phan_cong_nhiem_vu_Transformer_from_Scratch.md](Phan_cong_nhiem_vu_Transformer_from_Scratch.md) §4:

- **Mốc 1 (Ngày 1–2):** Chạy thông `forward + backward` toàn bộ Transformer trên dummy batch (`pytest tests/`).
- **Mốc 2 (Ngày 3):** Huấn luyện xong Baseline V0/V1 đầu tiên, Loss giảm đều, dịch được câu đơn giản.
- **Mốc 3 (Ngày 4):** Hoàn thiện Beam Search (`B=4`) và đối chiếu V0/V1 (Scratch) → V2 (`VinAI-v2`) → V3 (`TranslateGemma`) qua `benchmark_models.py`.
- **Mốc 4 (Ngày 5):** Hoàn thiện `app/demo.py` (Gradio), phân tích câu luật, báo cáo và slide bảo vệ.

## 2. Quy ước trạng thái (`CLAUDE.md` §L5)

- `⬜ chưa làm` · `🔨 code xong CHƯA verify` · `✅ code+verify` (bắt buộc kèm lệnh verify thật + kết quả thật).

## 3. ★ TODO — việc còn mở (ưu tiên trên xuống)

- [x] **🟢 Khởi tạo khung tài liệu & quy tắc agent (Sprint 0)** — ✅ **code+verify 2026-12-22** (`CLAUDE.md`, `AGENT.md`, `docs/`): đưa `CLAUDE.md` và `AGENT.md` ra gốc repo, khởi tạo Tier 0 (`docs/README.md`, `glossary.md`, `adr-log.md`, `context-map.md`, `roadmap.md`, `HANDOFF.md`) theo mức S / O7-B và dọn bỏ `claude.general/`.
      **Verify:** kiểm tra danh sách file + không còn placeholder `<PROJ>` + link nội bộ hợp lệ.
- [ ] **🟡 Chạy xác nhận bộ test Tầng A (`pytest tests/`)** — ⬜ chưa làm (`tests/`): chạy toàn bộ unit test hiện có để xác lập baseline xanh trước khi sửa code mới.
- [ ] **🟡 Rà soát & cập nhật `.gitignore` cho file tạm Word (`~$*.docx`)** — ⬜ chưa làm (`.gitignore`): hiện `git status` đang báo các file lock tạm `docs/~$*.docx` khi mở Word.

## Đọc tiếp
- [HANDOFF.md](HANDOFF.md) — trạng thái phiên gần nhất.
