# Phân Công Nhiệm Vụ 3 Thành Viên — Hướng V2 Fine-tune VinAI Translate v2

> **Mã:** MT-DOC-05 | **Phiên bản:** 0.1.0 | **Ngày:** 2026-12-28 | **Trạng thái:** 🟡 Draft
> **Lịch sử bump:** 0.1.0 (2026-12-28, yêu cầu chủ dự án): tạo mới tài liệu phân công 3 thành viên tập trung cho nhánh cải tiến V2 (`vinai/vinai-translate-en2vi-v2`). Loại 2 theo `CLAUDE.md` §L4.
> **Depends On:** [glossary.md](glossary.md) · [adr-log.md](adr-log.md) (`ADR-MT-001`, `ADR-MT-002`, `ADR-MT-004`)
> **Nguồn:** `scripts/finetune_vinai_v2.py`, `scripts/COLAB_V2_RUNBOOK.md`, `scripts/download_legal_phomt.py`, `benchmark_models.py`, `docs/Phan_cong_nhiem_vu_Transformer_from_Scratch.md`

**Kết luận:** Nhánh **V2** tập trung fine-tune mô hình tiền huấn luyện **`vinai/vinai-translate-en2vi-v2`** (kiến trúc mBART 448M tham số, hỗ trợ câu luật dài tới 1024 tokens, triển khai nội bộ/offline theo `ADR-MT-001`) trên dữ liệu Luật pháp & Văn bản Hành chính Anh → Việt (`ADR-MT-004`), chọn best checkpoint theo **`SacreBLEU` / `chrF++` / `Term Accuracy`** (không dùng `eval_loss`, theo `ADR-MT-002`). Ba thành viên chia theo 3 trụ cột độc lập nhưng khớp nhau qua **Hợp đồng Dữ liệu – Checkpoint – Đánh giá** (§3):

1. **Hoàng Lâm Tùng** — *Dữ liệu Luật/Hành chính, làm sạch/lọc tập train/val/test/legal_test & Bộ thuật ngữ pháp lý (Glossary).*
2. **Doãn Duy Lợi** — *Fine-tuning `vinai/vinai-translate-en2vi-v2` (LoRA/FP16 trên Colab T4), tối ưu siêu tham số & gộp trọng số (`merge_and_unload`).*
3. **Hoàng Thị Linh Hương** — *Đo Baseline Zero-shot vs V2 Fine-tuned, chạy `benchmark_models.py`, phân tích lỗi định tính & hoàn thiện Web Demo Gradio (`app/demo.py`).*

---

## 1. Bản đồ file & chủ sở hữu cho nhánh V2

```text
Machine_Translator/
├── data/
│   └── raw/                                  # [Tùng] train/val/test/legal_test (.en/.vi) — đóng băng cho cả nhóm
├── scripts/
│   ├── download_legal_phomt.py               # [Tùng] Pipeline streaming PhoMT + MTet + Luật (ADR-MT-004)
│   ├── finetune_vinai_v2.py                  # [Lợi]  Script fine-tune VinAI-v2 (Seq2SeqTrainer + LoRA + FP16)
│   └── COLAB_V2_RUNBOOK.md                   # [Lợi]  Runbook chạy Colab T4, lưu Drive & merge LoRA
├── checkpoints/
│   ├── vinai_v2_legal/                       # [Lợi]  Adapter LoRA + tokenizer (lưu cục bộ/Drive, không push Git)
│   └── vinai_v2_legal_merged/                # [Lợi]  Model đầy đủ đã gộp (đầu vào cho Hương chạy benchmark & demo)
├── src/
│   └── evaluation/
│       └── metrics.py                        # [Hương] SacreBLEU (tokenize='13a'), chrF, TER
├── tests/
│   └── test_download_legal_phomt.py          # [Tùng] Unit test Tầng A cho pipeline làm sạch & lọc câu luật
├── benchmark_models.py                       # [Hương + Lợi] So sánh V0/V1 Scratch vs V2 Zero-shot vs V2 Fine-tuned
└── app/
    └── demo.py                               # [Hương + Cả nhóm] Web Demo Gradio dịch câu Luật offline
```

> **Phân tầng kiểm thử (`AGENT.md` §4.3):**
> - **Tầng A (chạy CPU, `pytest tests/`):** kiểm tra logic làm sạch dữ liệu, lọc câu luật, tách tập không rò rỉ, và hàm tính `Term Accuracy` / `metrics.py`.
> - **Tầng B (cần GPU Colab T4 / RTX):** `scripts/finetune_vinai_v2.py`, đo Zero-shot/Fine-tuned trên `benchmark_models.py`, và chạy `app/demo.py` với checkpoint thật.

---

## 2. Phân công chi tiết từng thành viên & Tiêu chí hoàn thành (DoD)

### 2.1. Thành viên 1: HOÀNG LÂM TÙNG
**Trụ cột V2:** *Chất lượng dữ liệu chuyên ngành Luật & Hành chính + Bộ từ điển thuật ngữ chuẩn (`GLOSS-MT-007`).*

| Hạng mục / File | Nội dung công việc cụ thể | Tiêu chí hoàn thành (Definition of Done) |
| :--- | :--- | :--- |
| **Tập dữ liệu đóng băng** (`scripts/download_legal_phomt.py`, `data/raw/`) | Chạy và kiểm tra chất lượng các tập `train`, `val`, `test`, `legal_test` (`.en`/`.vi`): chuẩn hóa Unicode NFC, loại nhiễu HTML, lọc tỷ lệ độ dài EN/VI, khử trùng lặp (**bắt buộc không rò rỉ câu từ `test`/`legal_test` vào `train`**). | Báo cáo thống kê rõ mẫu số (`n` câu, độ dài min/median/p95 theo token mBART) cho từng split; `pytest tests/test_download_legal_phomt.py` đạt **5/5 PASSED**. |
| **Bổ sung & làm sạch tập Luật chất lượng cao** (`data/raw/legal_test.*` & tập fine-tune chuyên ngành) | Rà soát tối thiểu 100–300 cặp câu Luật/Hành chính sạch (Nghị định, Thông tư, Luật Đầu tư/Doanh nghiệp, điều khoản dài > 80 từ) để thử thách khả năng 1024 tokens của VinAI-v2. | File `legal_test.en` và `legal_test.vi` khớp 100% số dòng, không lỗi font/dấu tiếng Việt, giữ nguyên số hiệu Điều/Khoản (`Article 5`, `No. 12/2026/ND-CP`). |
| **Mở rộng `LEGAL_GLOSSARY`** (`benchmark_models.py`) | Chuẩn hóa bảng ánh xạ thuật ngữ pháp lý bắt buộc (vd: `shall`, `force majeure`, `decree`, `circular`, `competent state authority`, `pursuant to`, `amendment`, `jurisdiction`, `liability`...) gửi sang Hương để chấm `Term Accuracy` (`GLOSS-MT-007`). | Có ít nhất 20–30 thuật ngữ pháp lý cốt lõi, có kiểm tra độ phủ (số lần xuất hiện thực tế trên `legal_test.en`). |
| **Phân tích dữ liệu cho báo cáo** | Viết mục *Dữ liệu & Tiền xử lý cho Văn bản Luật*: so sánh phân bố độ dài câu (vì sao `max_seq_len=256` ở V1 cắt cụt câu luật, còn VinAI-v2 xử lý được `512–1024` tokens). | Có bảng thống kê định lượng kèm mẫu số `n` (theo `CLAUDE.md` §6.1). |

---

### 2.2. Thành viên 2: DOÃN DUY LỢI
**Trụ cột V2:** *Huấn luyện Fine-tune `vinai/vinai-translate-en2vi-v2` (LoRA + FP16), kiểm soát hội tụ & bàn giao checkpoint đã gộp.*

| Hạng mục / File | Nội dung công việc cụ thể | Tiêu chí hoàn thành (Definition of Done) |
| :--- | :--- | :--- |
| **Hoàn thiện & kiểm tra `scripts/finetune_vinai_v2.py`** | Đảm bảo cấu hình chuẩn cho mBART: `src_lang="en_XX"`, `tgt_lang="vi_VN"`, truyền `forced_bos_token_id = tokenizer.lang_code_to_id["vi_VN"]` khi `generate()`, hỗ trợ `--resume` nếu Colab bị ngắt, và đặt `metric_for_best_model="bleu"` (`ADR-MT-002`). | Chạy smoke test 1 epoch trên tập nhỏ không lỗi OOM/NaN, log rõ `eval_loss`, `eval_bleu`, `eval_chrf` mỗi epoch. |
| **Chạy Fine-tune V2 trên Colab T4** (`scripts/COLAB_V2_RUNBOOK.md`) | Thực hiện fine-tune theo runbook với `--use-lora --fp16` (`r=16, lora_alpha=32, target_modules=["q_proj", "v_proj"]`), thử tối thiểu 2 cấu hình siêu tham số (vd: `lr=3e-5` vs `1e-4`, `max_length=512`, `num_epochs=3–5`), lưu toàn bộ log và checkpoint lên Google Drive. | Có thư mục `vinai_v2_legal/` chứa đủ `adapter_config.json`, `adapter_model.safetensors`, `trainer_state.json`, `tokenizer.json`; điểm `eval_bleu` tăng rõ so với epoch 1 hoặc bản gốc. |
| **Gộp LoRA & bàn giao bản `merged`** (Cell 5 `COLAB_V2_RUNBOOK.md`) | Chạy `PeftModel.from_pretrained(...)` → `merge_and_unload()` → lưu `checkpoints/vinai_v2_legal_merged/` để Hương nạp trực tiếp bằng `AutoModelForSeq2SeqLM.from_pretrained(...)` mà không phụ thuộc PEFT lúc demo. | Tải lại thư mục `vinai_v2_legal_merged/` và dịch thử 4 câu mẫu trong `SAMPLE_LEGAL_PAIRS` cho ra tiếng Việt hoàn chỉnh, không lặp từ, không vỡ mã. |
| **Báo cáo kỹ thuật Fine-tune** | Viết mục *Kiến trúc mBART (VinAI-v2), Kỹ thuật LoRA/FP16 & Đường cong huấn luyện*: giải thích số tham số train được (~1–2% tổng 448M), VRAM tiêu thụ trên T4, và biểu đồ `Train/Eval Loss vs Eval BLEU`. | Có đầy đủ bảng siêu tham số, thời gian train, và biểu đồ đối chiếu (kèm ghi chú bản quyền `AGPL-3.0` của VinAI-v2). |

---

### 2.3. Thành viên 3: HOÀNG THỊ LINH HƯƠNG
**Trụ cột V2:** *Benchmark đa thế hệ (Zero-shot V2 vs Fine-tuned V2 vs V0/V1), phân tích định tính câu Luật & Web Demo Gradio.*

| Hạng mục / File | Nội dung công việc cụ thể | Tiêu chí hoàn thành (Definition of Done) |
| :--- | :--- | :--- |
| **Đo Baseline V2 Zero-shot (trước khi fine-tune)** | Chạy `vinai/vinai-translate-en2vi-v2` gốc (chưa fine-tune) trên cùng hai tập đóng băng `test` (`n=2000` hoặc tập con cố định ghi rõ `n`) và `legal_test` (`n=300`), lưu lại toàn bộ câu dịch dự đoán để làm mốc đối chiếu. | Có bảng điểm mốc Zero-shot đầy đủ: `SacreBLEU (13a)`, `chrF++`, `TER`, `Term Accuracy (%)`, `Latency (ms/câu)` kèm mẫu số `n`. |
| **Hoàn thiện `benchmark_models.py`** | Nối loader thật cho `V2 Zero-shot` và `V2 Fine-tuned` (`checkpoints/vinai_v2_legal_merged/`), tùy chọn so sánh thêm `V0/V1 Scratch` (nếu đã có checkpoint) và `V3 TranslateGemma` (tham khảo). Xuất kết quả ra bảng Markdown/CSV tái lập được. | Chạy 1 lệnh xuất bảng so sánh thống nhất trên cùng tập dữ liệu đóng băng; không có chỉ số thiếu mẫu số hoặc ghi `0` cho mục chưa đo (`CLAUDE.md` §6.1–6.2). |
| **Hoàn thiện Web Demo `app/demo.py` (Gradio)** | Dựng giao diện nhập câu tiếng Anh pháp lý → hiển thị song song bản dịch **V2 gốc (Zero-shot)** vs **V2 Fine-tuned** (và V1 nếu có), kèm thời gian dịch (ms) và làm nổi bật thuật ngữ pháp lý khớp `LEGAL_GLOSSARY`. | Chạy local `python app/demo.py` mở web ổn định, dịch trực tiếp 5 câu Luật mẫu trong < 2 giây/câu (GPU) hoặc ổn định trên CPU. |
| **Phân tích lỗi định tính & Tổng hợp slide/báo cáo** | Chọn 10–15 cặp câu Luật điển hình (câu dài, câu có `shall` / `force majeure` / `pursuant to` / tên văn bản) để chỉ ra **V2 Fine-tuned sửa được lỗi gì so với V2 gốc** và còn lỗi gì chưa khắc phục được. | Có bảng phân tích lỗi phân nhóm rõ ràng (sai thuật ngữ, dịch thiếu mệnh đề, cứng văn phong hành chính) + slide bảo vệ hoàn chỉnh. |

---

## 3. Hợp đồng giao tiếp giữa 3 thành viên (tránh lệch khi ghép nối)

Để cả 3 làm song song không bị tắc hay phải làm lại:

1. **Hợp đồng Dữ liệu (Tùng → Lợi & Hương):**
   - Vị trí cố định: `data/raw/{train,val,test,legal_test}.{en,vi}` (mã hóa UTF-8, chuẩn hóa NFC, 1 câu/dòng, không dòng trống).
   - **Đóng băng trước khi train:** Một khi Tùng chốt phiên bản dữ liệu (ghi rõ số dòng `n` từng file và hash/ngày chốt), cả Lợi (train) và Hương (eval) phải dùng **đúng cùng bộ file đó**.
2. **Hợp đồng Checkpoint V2 (Lợi → Hương):**
   - Thư mục bàn giao: `checkpoints/vinai_v2_legal_merged/` (đã chạy `merge_and_unload()`).
   - Cách nạp chuẩn:
     ```python
     tokenizer = AutoTokenizer.from_pretrained(ckpt_dir, src_lang="en_XX", tgt_lang="vi_VN")
     model = AutoModelForSeq2SeqLM.from_pretrained(ckpt_dir)
     # Khi generate bắt buộc truyền: forced_bos_token_id=tokenizer.lang_code_to_id["vi_VN"]
     ```
   - Kèm file `trainer_state.json` để Hương trích đúng lịch sử `eval_bleu` / `eval_loss` vẽ biểu đồ.
3. **Hợp đồng Đánh giá (Hương — dùng chung toàn nhóm):**
   - Mọi so sánh phải báo đủ **5 chỉ số + mẫu số `n`**: `SacreBLEU (tokenize='13a')`, `chrF++`, `TER`, `Term Accuracy (%)`, `Latency (ms/câu)`.
   - Mục nào chưa đo ghi `None` / `Chưa đo`, tuyệt đối không điền `0.0` (`CLAUDE.md` §6.2).

---

## 4. Lộ trình thực hiện đề xuất (5 ngày)

| Ngày | Hoàng Lâm Tùng (Data & Glossary) | Doãn Duy Lợi (Fine-tune V2) | Hoàng Thị Linh Hương (Eval & Demo) | Mốc đồng bộ cuối ngày |
| :--- | :--- | :--- | :--- | :--- |
| **Ngày 1** | Chạy/kiểm tra `download_legal_phomt.py`, kiểm tra không rò rỉ `test`/`legal_test`, xuất thống kê độ dài câu (token mBART). | Rà lại `finetune_vinai_v2.py` (đảm bảo `forced_bos_token_id`, `--resume`), test chạy smoke 1 epoch trên Colab T4. | Viết loader inference cho `vinai/vinai-translate-en2vi-v2` trong `benchmark_models.py`, chuẩn bị hàm tính `Latency`. | **Sync 1:** Đóng băng bộ dữ liệu `data/raw/*` & xác nhận Colab T4 chạy thông. |
| **Ngày 2** | Làm sạch/bổ sung tập `legal_test` (300 câu) và mở rộng `LEGAL_GLOSSARY` (20–30 thuật ngữ) gửi Hương. | Chạy **V2 Fine-tune đợt 1** (`--use-lora --fp16`, `max_length=512`, `lr=3e-5`, 3 epochs) lưu lên Google Drive. | Chạy **Baseline V2 Zero-shot** trên `test` và `legal_test`, chốt bảng điểm mốc trước khi fine-tune. | **Sync 2:** Có bảng điểm V2 Zero-shot và checkpoint V2 đợt 1. |
| **Ngày 3** | Phân tích lỗi tách từ/dữ liệu từ output đợt 1 (câu nào bị cắt, thuật ngữ nào còn dịch sai văn phong luật). | Chạy **V2 Fine-tune đợt 2** (tinh chỉnh `lr`/epoch hoặc tăng tỉ trọng câu Luật nếu đợt 1 chưa vượt Zero-shot), chạy `merge_and_unload()`. | Chạy `benchmark_models.py` so sánh trực tiếp **V2 Zero-shot vs V2 Fine-tuned** (và V0/V1 nếu có) trên cùng tập đóng băng. | **Sync 3:** Xác nhận V2 Fine-tuned vượt mốc Zero-shot trên `legal_test` (`BLEU` & `Term Acc`). |
| **Ngày 4** | Hoàn thiện phần báo cáo *Dữ liệu Luật & Phân tích độ dài câu*. | Xuất biểu đồ `Loss vs Val BLEU`, hoàn thiện phần báo cáo *mBART, LoRA/FP16 & Kết quả train*. | Hoàn thiện `app/demo.py` (Gradio so sánh V2 gốc vs V2 Fine-tuned), lập bảng phân tích định tính 10–15 câu Luật. | **Sync 4:** Chạy thử demo live và rà soát số liệu khớp 100% giữa bảng và biểu đồ. |
| **Ngày 5** | Tập dượt trình bày & hỏi đáp chéo phần Data/Glossary và phần bạn khác. | Tập dượt trình bày & kiểm tra chạy mượt demo/notebook Colab. | Hoàn thiện slide thuyết trình & chạy tổng duyệt demo live 5 câu Luật mẫu. | **Mốc cuối:** Chốt nhánh `main`, báo cáo, slide & sẵn sàng bảo vệ. |

---

## 5. Quy ước Git & Bộ câu hỏi kiểm tra kiến thức V2 (cả 3 phải nắm)

### 5.1. Quy ước nhánh Git
- Mỗi thành viên làm việc trên nhánh riêng tách từ `main` (tên tiếng Anh ASCII theo `AGENT.md` §9):
  - Tùng: `feat/tung-v2-legal-data`
  - Lợi: `feat/loi-v2-finetune`
  - Hương: `feat/huong-v2-benchmark-demo`
- **Tuyệt đối không commit** file trọng số mô hình (`checkpoints/`, `*.safetensors`, `*.pt`, `*.bin`) hay dữ liệu lớn (`data/raw/*.en`, `data/raw/*.vi`) lên Git.

### 5.2. 6 câu hỏi bảo vệ trọng tâm cho hướng V2
1. *Vì sao chọn `vinai/vinai-translate-en2vi-v2` (mBART 448M) thay vì chỉ dùng Transformer from Scratch?* (Đã tiền huấn luyện trên lượng dữ liệu Anh–Việt rất lớn, hỗ trợ độ dài tới `1024` tokens phù hợp điều khoản luật dài, triển khai offline bảo mật — xem `ADR-MT-001`.)
2. *LoRA (`r=16, lora_alpha=32, target_modules=["q_proj", "v_proj"]`) hoạt động thế nào và vì sao cần dùng trên Colab T4?* (Đóng băng trọng số gốc 448M, chỉ huấn luyện hai ma trận hạng thấp chèn vào chiếu Query/Value → giảm mạnh VRAM và chống quên kiến thức nền.)
3. *Vì sao sau khi fine-tune bằng LoRA phải gọi `merge_and_unload()`?* (Cộng trực tiếp ma trận cập nhật $\Delta W = B A$ vào trọng số gốc để tạo model chuẩn, suy luận nhanh hơn và không phát sinh chi phí phụ ở `benchmark_models.py` / `app/demo.py`.)
4. *`forced_bos_token_id = tokenizer.lang_code_to_id["vi_VN"]` có tác dụng gì trong mBART?* (Ép token mở đầu của Decoder là mã ngôn ngữ đích tiếng Việt `vi_VN`, tránh việc mô hình đa ngữ sinh nhầm ngôn ngữ hoặc sinh sai định dạng.)
5. *Vì sao `Seq2SeqTrainingArguments` bắt buộc bật `predict_with_generate=True` và `metric_for_best_model="bleu"` thay vì `eval_loss`?* (Xem `ADR-MT-002`: `eval_loss` tính dưới Teacher Forcing, lệch với giải mã tự hồi quy thật và không phản ánh đúng chất lượng câu dịch luật.)
6. *Bản quyền `AGPL-3.0` của `vinai/vinai-translate-en2vi-v2` ảnh hưởng gì khi triển khai thực tế?* (Phù hợp cho nghiên cứu học thuật và triển khai nội bộ; nếu cung cấp thành dịch vụ mạng thương mại ra bên ngoài cần tuân thủ điều khoản công khai mã nguồn của AGPL-3.0 hoặc xin cấp phép riêng.)
