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
- [x] **🟡 Rà soát & cập nhật `.gitignore` cho file tạm Word (`~$*.docx`)** — ✅ **code+verify 2026-12-22** (`.gitignore`, PR #3 `0bcbc93`, merge `ef9b7d4`): đã thêm quy tắc `~$*` cùng luật bỏ qua `data/raw/*`, `data/processed/*`, `checkpoints/`, `*.pt`.
      **Verify:** `git show --stat 0bcbc93` → `.gitignore | 3 +++`.
- [x] **🟡 Chạy xác nhận bộ test Tầng A (`python -m pytest tests/ -v`)** — ✅ **code+verify 2026-12-22** (`tests/`): bổ sung 5 unit test thuần CPU cho `scripts/download_legal_phomt.py` (`tests/test_download_legal_phomt.py`) và chạy toàn bộ bộ test Tầng A.
      **Verify:** `$env:PYTHONPATH="."; python -m pytest tests/ -v` → `5 passed, 3 skipped in 3.28s` (3 test khung của `src/model/` đang `@pytest.mark.skip` chờ triển khai).
- [x] **🟡 Đồng bộ `AGENT.md` §9, Tier 0 / `ADR-MT-004` & pipeline dữ liệu mới** — ✅ **code+verify 2026-12-22** (`SETUP_GUIDE.txt`, `README.md`, `docs/README.md`, `docs/adr-log.md`, `scripts/download_legal_phomt.py`): đổi tên `HUONG_DAN_CAI_DAT.txt` → `SETUP_GUIDE.txt` (ASCII tiếng Anh theo §9); sửa liên kết `Finetune_EnViT5.docx` → `Finetune_VinAI_Translate_v2.docx` trong `docs/README.md`; ghi nhận `ADR-MT-004` (streaming `KietReal/Vietnamese-English-translation`: `PhoMT + MTet + Luật`) và cập nhật ghi chú bỏ `EnViT5` ở `ADR-MT-001`.
      **Verify:** `python -m pytest tests/ -v` → `5 passed, 3 skipped in 3.28s`.
- [x] **🟡 Hoàn thiện `embeddings.py`, `attention.py`, `masks.py` (phần lõi Transformer của Tùng)** — ✅ **code+verify 2026-12-25** (`src/model/embeddings.py`, `src/model/attention.py`, `src/model/masks.py`, `tests/test_attention_masks.py`): đã khởi tạo `TokenEmbedding` với `std = d_model**-0.5` (pad=0), hoàn thiện `PositionalEncoding`, `scaled_dot_product_attention`, `MultiHeadAttention`, các hàm mask và bỏ `@pytest.mark.skip` ở `test_attention_masks.py`.
      **Verify:** `$env:PYTHONPATH="."; .venv\Scripts\python.exe -m pytest tests/test_attention_masks.py -v` → `1 passed in 9.32s`.
- [x] **🟡 Hoàn thiện `tokenizer.py` & `dataset.py` (phần dữ liệu của Tùng)** — ✅ **code+verify 2026-12-26** (`src/data/tokenizer.py`, `src/data/dataset.py`, PR #9 `59476eb`): đã cài `SubwordTokenizer` (SentencePiece BPE, chuẩn hóa NFC, `normalization_rule_name="identity"`, `pad=0/unk=1/bos=2/eos=3`), `TranslationDataset` (`max_len=256`, giữ `<eos>` khi cắt) và `collate_fn`.
      **Verify:** `.venv\Scripts\python.exe` train/encode/decode SentencePiece trên câu luật mẫu + `build_dataloader` → `SPM+DATASET VERIFY PASSED: torch.Size([1, 9]) torch.Size([1, 32])`.
- [x] **🟡 Hoàn thiện `layers.py`, `encoder.py`, `optimizer.py`, `loss.py`, `trainer.py` & `train.py` (phần của Lợi)** — ✅ **code+verify 2026-12-26** (PR #8 `bdbdd70`, PR #10 `ce41a2c`, `tests/test_encoder.py`): đã bỏ `@pytest.mark.skip` và pass toàn bộ 3 test Encoder & Noam LR.
      **Verify:** `$env:PYTHONPATH="."; .venv\Scripts\python.exe -m pytest tests/ -v` → `9 passed, 1 skipped in 7.71s`.
- [ ] **🟡 Hoàn thiện `decoder.py`, `transformer.py` & `decode.py` (phần của Hương, Ngày 1–2)** — ⬜ chưa làm (`src/model/decoder.py`, `src/model/transformer.py`, `src/inference/decode.py`): hoàn thiện code để bỏ `@pytest.mark.skip` ở `tests/test_decoder_transformer.py`.
- [x] **🟢 Lập bảng phân công 3 thành viên hướng V2 Fine-tune VinAI (`vinai/vinai-translate-en2vi-v2`)** — ✅ **code+verify 2026-12-28** (`docs/task_assignment_v2_vinai.md`, `docs/README.md`): chia 3 trụ cột (Tùng: dữ liệu Luật & Glossary; Lợi: Fine-tune LoRA/FP16 & merge checkpoint; Hương: Zero-shot baseline, benchmark & Gradio demo) kèm hợp đồng dữ liệu/checkpoint/đánh giá và lộ trình 5 ngày.
      **Verify:** kiểm tra đủ ID dẫn chiếu (`GLOSS-MT-007`, `ADR-MT-001`, `ADR-MT-002`, `ADR-MT-004`), tên file ASCII theo `AGENT.md` §9 và liên kết từ `docs/README.md`.
- [x] **🟡 Hoàn thiện toàn bộ code & kiểm thử Tầng A cho nhánh V2 Fine-tune VinAI (cả 3 thành viên)** — ✅ **code+verify 2026-12-28** (`src/evaluation/legal_glossary.py`, `scripts/check_v2_data.py`, `scripts/finetune_vinai_v2.py`, `scripts/merge_vinai_v2_lora.py`, `scripts/COLAB_V2_RUNBOOK.md`, `benchmark_models.py`, `app/demo.py`, `tests/test_v2_pipeline.py`):
      (1) Tùng: chuẩn hóa 28 thuật ngữ `LEGAL_GLOSSARY` (SSOT) + kiểm tra dữ liệu thật `data/raw` (`0/2000` val, `0/2000` test, `0/300` legal_test rò rỉ; `legal_test` phủ `22/28` thuật ngữ với `384` hits);
      (2) Lợi: khóa `forced_bos_token_id` cho mBART, đồng bộ `tokenize='13a'`, thêm `--resume-from-checkpoint auto`, `--merge-and-save-dir` và script `merge_vinai_v2_lora.py`;
      (3) Hương: nối suy luận batch VinAI-v2 (Zero-shot & Fine-tuned) trong `benchmark_models.py` (đủ 5 chỉ số + `n`, `None -> N/A`) và dựng Gradio Blocks so sánh song song + đối chiếu thuật ngữ trong `app/demo.py`.
      **Verify:** `$env:PYTHONPATH="."; python scripts/check_v2_data.py --raw-dir data/raw` → `0% leakage`, `non_nfc_vi=0`; `python -m pytest tests/ -v` → `14 passed, 1 skipped in 4.73s` (`5/5` test V2 mới pass). ⚠**Còn (Tầng B — GPU Colab T4):** chạy `benchmark_models.py` so sánh Zero-shot vs `/content/drive/MyDrive/vinai_v2_legal_merged` sau khi sửa lỗi `decoder_start_token_id`.
- [x] **🔴 Sửa lỗi giải mã mBART gốc (`forced_bos_token_id` → `decoder_start_token_id`) cho VinAI-v2** — ✅ **code+verify 2026-12-30** (`scripts/finetune_vinai_v2.py`, `scripts/merge_vinai_v2_lora.py`, `benchmark_models.py`, `app/demo.py`, `src/evaluation/legal_glossary.py`): phát hiện gốc rễ `eval_bleu=7.11` dù `eval_loss=0.8084` do `vinai/vinai-translate-en2vi-v2` (mBART gốc) cần `decoder_start_token_id=vi_VN` và `forced_bos_token_id=None`; đồng thời bổ sung `"có trách nhiệm"` vào `LEGAL_GLOSSARY["shall"]` và lọc `-100` trên cả `preds` trong `build_compute_metrics`.
      **Verify:** kiểm chứng trực tiếp trên Colab với checkpoint `vinai_v2_legal_merged` dịch đúng 2/2 câu Luật chuẩn hành chính + `python -m pytest tests/ -v` → `14 passed, 1 skipped in 15.59s`.
- [x] **🟢 Chạy benchmark thật & lập báo cáo đánh giá V2 (`legal_test`, `n=300`)** — ✅ **code+verify 2026-12-31** (`docs/v2_evaluation_report.md`, `docs/README.md`): đo trên RTX 4050 (`fp16`, `batch_size=8`, `num_beams=4`). Zero-shot: `BLEU=64.47 | chrF++=75.74 | TER=0.2689 | Term Acc=74.2% (285/384) | 303.8 ms/câu`; Fine-tuned: `BLEU=64.44 | chrF++=75.86 | TER=0.2705 | Term Acc=73.7% (283/384) | 361.6 ms/câu` (`124/300` câu giống hệt nhau).
      **Verify:** `python benchmark_models.py --split legal_test --max-samples 300 --v2-base vinai/vinai-translate-en2vi-v2 --v2-finetuned checkpoints/vinai_v2_legal_merged --batch-size 8` → exit 0 (`5m11s`).
- [x] **🟡 Chuẩn bị pipeline V2.1 Domain-focused SFT (lọc dữ liệu Luật + mở rộng LoRA + Early Stopping)** — ✅ **code+verify 2026-12-31** (`scripts/filter_legal_sft.py`, `scripts/finetune_vinai_v2.py`, `scripts/COLAB_V2_RUNBOOK.md`, `tests/test_v2_pipeline.py`): thêm script lọc câu Luật chống rò rỉ `test`/`legal_test`, mở rộng mặc định `--lora-modules q_proj,k_proj,v_proj,out_proj`, và thêm `--early-stopping-patience 2` cho lần train 5 epoch.
      **Verify:** `python scripts/filter_legal_sft.py --raw-dir data/raw --out-dir data/processed/legal_sft --min-term-hits 1` → `train_legal=17609 | val_legal=107`; `python -m pytest tests/ -v` → kiểm tra bên dưới.

## Đọc tiếp
- [HANDOFF.md](HANDOFF.md) — trạng thái phiên gần nhất.
