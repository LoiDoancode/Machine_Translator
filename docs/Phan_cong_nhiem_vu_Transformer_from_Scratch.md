# Phân Công Nhiệm Vụ Chi Tiết & Kế Hoạch 5 Ngày (Sprint Plan)
## Dự án: Dịch máy Anh – Việt cho Tài liệu Luật pháp & Văn bản Hành chính Nhà nước

- **Ngày cập nhật:** 22/12/2026
- **Lĩnh vực mục tiêu:** Dịch tài liệu **Luật pháp & Văn bản hành chính Nhà nước** (Anh → Việt), triển khai **nội bộ/offline** đảm bảo bảo mật dữ liệu dự thảo & hồ sơ pháp lý.
- **Chiến lược mô hình:**
  - **V0 / V1 (Baseline & Tối ưu lõi):** Tự xây dựng **Transformer from Scratch (PyTorch)** để cả 3 thành viên nắm vững 100% kiến trúc lõi.
  - **V2 (Cải tiến chính):** Fine-tuning **`vinai/vinai-translate-en2vi-v2`** (mBART 448M, hỗ trợ câu luật dài tới **1024 tokens**) trên dữ liệu Luật & Hành chính.
  - **V3 (Mở rộng tham khảo):** Đối chiếu với **`TranslateGemma 4B/12B`** chạy local kèm từ điển thuật ngữ pháp lý (Glossary).
- **Nguyên tắc đánh giá thực tế:** Chỉ dùng `Val Loss` để theo dõi đường cong hội tụ — **tuyệt đối KHÔNG dùng `Val Loss` để chọn best model**. Chọn checkpoint tốt nhất và đánh giá mô hình bằng **`SacreBLEU` + `chrF++` + `Term Accuracy` (% chuẩn thuật ngữ pháp lý) + `COMET/xCOMET` + `Latency (ms/câu)`**.
- **Nhóm 3 thành viên (cả 3 đều trực tiếp code lõi Transformer):**
  1. **Hoàng Lâm Tùng** — *Đầu vào Vocab, Embeddings, Multi-Head Attention & Masks*
  2. **Doãn Duy Lợi** — *FFN, Residual/LayerNorm, Encoder (N lớp), Trainer & Fine-tune V2*
  3. **Hoàng Thị Linh Hương** — *Decoder (Cross-Attention), Full Transformer, Beam Search, Benchmark & Demo*

---

## 1. Cấu trúc mã nguồn & chủ sở hữu từng file

```text
Machine_Translator/
├── configs/
│   └── transformer_base.yaml         # [Cả nhóm] Siêu tham số (d_model=512, max_seq_len=256...)
├── data/
│   ├── raw/                          # [Tùng] Dữ liệu gốc IWSLT'15 + mẫu song ngữ Luật/Hành chính
│   └── processed/                    # [Tùng] Dữ liệu sau làm sạch + SentencePiece (.model/.vocab)
├── docs/                             # Tài liệu đề xuất, hướng dẫn V1/V2 & phân công chi tiết
├── src/
│   ├── data/
│   │   ├── tokenizer.py              # [Tùng] SubwordTokenizer (SentencePiece, NFC, giữ Điều/Khoản)
│   │   └── dataset.py                # [Tùng] TranslationDataset, collate_fn, DataLoader
│   ├── model/                        # === LÕI TRANSFORMER (Cả 3 cùng đóng góp) ===
│   │   ├── embeddings.py             # [Tùng] TokenEmbedding (×√d_model) + PositionalEncoding
│   │   ├── attention.py              # [Tùng] scaled_dot_product_attention + MultiHeadAttention
│   │   ├── masks.py                  # [Tùng] make_padding_mask, make_causal_mask, make_decoder_mask
│   │   ├── layers.py                 # [Lợi]  PositionwiseFeedForward + SublayerConnection (Pre-LN)
│   │   ├── encoder.py                # [Lợi]  EncoderLayer + Encoder (N lớp)
│   │   ├── decoder.py                # [Hương] DecoderLayer (3 sub-layers) + Decoder (N lớp)
│   │   └── transformer.py            # [Hương] Transformer tổng thể + Generator + Xavier Init
│   ├── training/
│   │   ├── optimizer.py              # [Lợi]  NoamScheduler (Warmup + Inverse Sqrt Decay)
│   │   ├── loss.py                   # [Lợi]  Label Smoothing Cross-Entropy Loss
│   │   └── trainer.py                # [Lợi]  Trainer (Teacher Forcing, chọn best theo Val BLEU)
│   ├── inference/
│   │   └── decode.py                 # [Hương] greedy_decode + beam_search_decode (tái dùng encode)
│   └── evaluation/
│       └── metrics.py                # [Hương] SacreBLEU, chrF++, TER, Term Accuracy (+ COMET)
├── tests/
│   ├── test_attention_masks.py       # [Tùng] 4 unit tests cho Vocab/Emb/Attention/Masks
│   ├── test_encoder.py               # [Lợi]  3 unit tests cho FFN/Encoder/NoamScheduler
│   └── test_decoder_transformer.py   # [Hương] 3 unit tests cho Decoder/Full Model/Causal Leak
├── app/demo.py                       # [Hương + Cả nhóm] Web demo Gradio so sánh V1 vs V2
├── train.py                          # [Lợi]  Entry-point huấn luyện V0/V1
├── evaluate.py                       # [Hương] Entry-point đánh giá tập Test
├── benchmark_models.py               # [Hương + Lợi] So sánh V0/V1 vs V2 (VinAI-v2) vs V3
└── requirements.txt                  # Danh sách thư viện Python
```

---

## 2. Phân công chi tiết đến từng file, hàm & tiêu chí hoàn thành (DoD)

### 2.1. Thành viên 1: HOÀNG LÂM TÙNG
**Trụ cột Transformer:** *Đầu vào Vocab → Vector nhúng có vị trí → Trái tim Multi-Head Attention & Masking.*

| File phụ trách | Class / Hàm cần cài đặt chi tiết | Yêu cầu kỹ thuật cụ thể | Tiêu chí hoàn thành (Definition of Done) |
| :--- | :--- | :--- | :--- |
| `src/data/tokenizer.py` | `SubwordTokenizer` (`train`, `encode`, `decode`) | Huấn luyện SentencePiece (`vocab_size=16000`, `pad=0, unk=1, bos=2, eos=3`); chuẩn hóa Unicode **NFC**; không xóa số hiệu Điều/Khoản (`Article 5`, `No. 12/2026/ND-CP`). | Encode → Decode lại câu tiếng Việt có dấu khớp hoàn toàn; tạo được `.model`/`.vocab` trong `data/processed/`. |
| `src/data/dataset.py` | `TranslationDataset`, `collate_fn`, `build_dataloader` | Cắt câu theo `max_seq_len=256`; pad batch về cùng độ dài bằng `pad_id=0`. | DataLoader xuất batch `(src, tgt)` đúng kiểu `LongTensor`, shape `(B, Ls)`, `(B, Lt)`. |
| `src/model/embeddings.py` | `TokenEmbedding`, `PositionalEncoding` | `TokenEmbedding` nhân $\sqrt{d_{model}}$; `PositionalEncoding` dùng công thức `sin`/`cos` và `register_buffer("pe", pe)` để tự di chuyển theo GPU/CPU. | Đầu vào `(B, L)` → đầu ra `(B, L, d_model)`, không `NaN`, `pe` không bị tính gradient. |
| `src/model/attention.py` | `scaled_dot_product_attention`, `MultiHeadAttention` | Chiếu $W_Q, W_K, W_V$, tách thành `(B, H, L, d_k)`, tính $\frac{QK^T}{\sqrt{d_k}}$, áp `masked_fill(~mask, -1e9)`, `softmax`, dropout, ghép heads `(B, Lq, d_model)` qua $W_O$. | Chạy đúng cho cả **Self-Attention** (`Lq == Lk`) lẫn **Cross-Attention** (`Lq != Lk`). |
| `src/model/masks.py` | `make_padding_mask`, `make_causal_mask`, `make_decoder_mask` | Quy ước `bool`: `True` = giữ, `False` = che. Padding mask `(B, 1, 1, L)`; Causal mask tam giác dưới `(1, 1, L, L)`. | Trọng số Attention tại mọi vị trí bị che (padding & tương lai) bằng đúng `0.0`. |
| `tests/test_attention_masks.py` | 4 hàm `test_*` | Kiểm tra: (1) shape Emb+PosEnc, (2) shape MHA Self & Cross, (3) trọng số padding = 0, (4) trọng số tương lai = 0. | Chạy `pytest tests/test_attention_masks.py` đạt **4/4 PASSED**. |
| **Báo cáo & Dữ liệu Luật** | Chuẩn bị mẫu Luật + Viết mục Vocab/Attention | Sưu tầm & làm sạch bộ câu mẫu song ngữ Luật/Hành chính (`data/raw/`); viết phần giải thích *Đầu vào Vocab & Multi-Head Attention*. | Có ít nhất 50–100 cặp câu Luật sạch phục vụ test/fine-tune và hoàn thiện phần báo cáo. |

---

### 2.2. Thành viên 2: DOÃN DUY LỢI
**Trụ cột Transformer:** *Khối tầng xử lý FFN/LayerNorm → Kiến trúc Encoder (N lớp) → Động cơ huấn luyện V0/V1 & Fine-tune V2 (`vinai-translate-en2vi-v2`).*

| File phụ trách | Class / Hàm cần cài đặt chi tiết | Yêu cầu kỹ thuật cụ thể | Tiêu chí hoàn thành (Definition of Done) |
| :--- | :--- | :--- | :--- |
| `src/model/layers.py` | `PositionwiseFeedForward`, `SublayerConnection` | FFN: `Linear(d_model→d_ff)` → `ReLU/GELU` → `Dropout` → `Linear(d_ff→d_model)`. `SublayerConnection` cài theo **Pre-LN**: `x + dropout(sublayer(norm(x)))`. | Input/Output giữ nguyên shape `(B, L, d_model)`; Hương gọi tái sử dụng được ngay trong `DecoderLayer`. |
| `src/model/encoder.py` | `EncoderLayer`, `Encoder` | `EncoderLayer` ghép `MultiHeadAttention` (Tùng) + `FFN` + 2 `SublayerConnection`. `Encoder` xếp chồng `N` lớp (`ModuleList`) + `LayerNorm` cuối. | Input `(B, Ls, d_model)` + `src_mask` → Output `memory (B, Ls, d_model)`, chạy được backward pass. |
| `src/training/optimizer.py` | `NoamScheduler` (`get_lr`, `step`) | Công thức $lr = d_{model}^{-0.5} \cdot \min(\text{step}^{-0.5}, \text{step} \cdot \text{warmup}^{-1.5})$; xử lý an toàn `step >= 1`. | LR tăng tuyến tính trong `warmup_steps` đầu và giảm dần sau đó (có biểu đồ kiểm chứng). |
| `src/training/loss.py` | `build_criterion` | `CrossEntropyLoss(ignore_index=pad_id, label_smoothing=0.1)`. | Loss bỏ qua hoàn toàn các vị trí `pad_id=0`. |
| `src/training/trainer.py` & `train.py` | `Trainer` (`train_one_epoch`, `compute_val_loss`, `evaluate_translation`, `save_checkpoint`) | Dùng **Teacher Forcing** (`tgt[:, :-1]` → `tgt[:, 1:]`), `clip_grad_norm_(1.0)`. Log `val_loss` để xem hội tụ, nhưng **chọn & lưu best checkpoint theo `val_bleu` / `val_chrf`**. | Chạy thông `train.py` trên dữ liệu thật, Train Loss giảm ổn định, tự lưu `best_bleu.pt`. |
| `tests/test_encoder.py` | 3 hàm `test_*` | Kiểm tra: (1) shape `Encoder`, (2) gradient chạy thông không `NaN`, (3) Noam LR đạt đỉnh đúng tại `step == warmup_steps`. | Chạy `pytest tests/test_encoder.py` đạt **3/3 PASSED**. |
| **Cải tiến V2 & Báo cáo** | Fine-tune `vinai-translate-en2vi-v2` + Viết mục Encoder/Training | Chạy fine-tune `vinai/vinai-translate-en2vi-v2` (FP16 / LoRA, `metric_for_best_model="bleu"`); viết phần *Encoder, Noam & Vì sao không dùng Val Loss*. | Có checkpoint V2 hoặc kết quả chạy thử V2 + biểu đồ Train Loss vs Val BLEU. |

---

### 2.3. Thành viên 3: HOÀNG THỊ LINH HƯƠNG
**Trụ cột Transformer:** *Kiến trúc Decoder (Cross-Attention) → Ghép Full Transformer → Giải mã Beam Search, Đánh giá thực tế & Web Demo.*

| File phụ trách | Class / Hàm cần cài đặt chi tiết | Yêu cầu kỹ thuật cụ thể | Tiêu chí hoàn thành (Definition of Done) |
| :--- | :--- | :--- | :--- |
| `src/model/decoder.py` | `DecoderLayer`, `Decoder` | `DecoderLayer` ghép 3 tầng con: (1) Masked Self-Attention (`tgt_mask`), (2) **Cross-Attention** (`Q` từ Decoder, `K, V` từ `memory` Encoder với `src_mask`), (3) `FFN`. `Decoder` xếp chồng `N` lớp + `LayerNorm`. | Nhận `(B, Lt, d_model)` & `memory (B, Ls, d_model)` → xuất `(B, Lt, d_model)`. |
| `src/model/transformer.py` | `Transformer` (`encode`, `decode`, `forward`, `_init_weights`) | Ghép `TokenEmbedding + PosEnc` (Tùng) + `Encoder` (Lợi) + `Decoder` (Hương) + `Generator Linear(d_model, tgt_vocab)`. Khởi tạo `xavier_uniform_`. Tách riêng `encode()` để dùng lại khi Beam Search. | `model(src, tgt)` xuất `logits (B, Lt, tgt_vocab)` khớp 100% hợp đồng Tensor. |
| `src/inference/decode.py` | `greedy_decode`, `beam_search_decode` | **Bắt buộc chỉ gọi `model.encode()` 1 lần duy nhất** trước vòng lặp sinh từng token. `beam_search_decode` cài `beam_size=4`, `length_penalty=0.6`, dừng tại `<eos>` hoặc `max_len`. | Sinh được chuỗi token IDs hoàn chỉnh; Beam Search cải thiện rõ điểm BLEU so với Greedy. |
| `src/evaluation/metrics.py`, `evaluate.py`, `benchmark_models.py` | `compute_metrics`, `compute_term_accuracy`, `evaluate_predictions` | Tính **`SacreBLEU`**, **`chrF++`**, **`TER`**, **`Term Accuracy (%)`** (khớp `LEGAL_GLOSSARY`: *shall→phải*, *Decree→Nghị định*, *Circular→Thông tư*...), `Latency (ms/câu)`, và tùy chọn `COMET`. | Chạy `benchmark_models.py` xuất bảng so sánh thống nhất cho V0, V1, V2 (`VinAI-v2`) và V3 (`TranslateGemma`). |
| `app/demo.py` | `launch_demo` (Gradio) | Giao diện nhập câu Luật/Hành chính tiếng Anh → hiển thị song song bản dịch V1 (Scratch) vs V2 (`VinAI-v2`) kèm thời gian phản hồi (ms). | Chạy local `python app/demo.py` mở web thành công, dịch thử trực tiếp được khi bảo vệ. |
| `tests/test_decoder_transformer.py` | 3 hàm `test_*` | Kiểm tra: (1) forward pass toàn mạng, (2) **Causal Leak Test** (thay đổi token ở vị trí `t+1` không làm thay đổi logits ở vị trí `≤ t`), (3) `greedy_decode` hoạt động trên dummy model. | Chạy `pytest tests/test_decoder_transformer.py` đạt **3/3 PASSED**. |
| **Phân tích lỗi & Báo cáo** | Phân tích định tính câu luật + Tổng hợp slide/báo cáo | Lập bảng phân tích 10–20 câu Luật dịch sai/đúng giữa V0, V1 và V2; tổng hợp báo cáo và slide bảo vệ. | Có bảng bằng chứng định lượng + định tính thuyết phục chứng minh bản cải tiến tốt hơn. |

---

## 3. Hợp đồng giao diện Tensor (Interface Contract)

Bắt buộc tuân thủ chính xác các kích thước sau để ghép nối 3 nhánh không bị lỗi lệch chiều (`RuntimeError: shape mismatch`):

| Thành phần | Đầu vào (Input Shape) | Đầu ra (Output Shape) | Chủ sở hữu |
| :--- | :--- | :--- | :--- |
| `TokenEmbedding + PosEnc` | `(B, L)` (`LongTensor`) | `(B, L, d_model)` | Hoàng Lâm Tùng |
| `MultiHeadAttention` | `Q:(B,Lq,D)`, `K,V:(B,Lk,D)`, `mask:(B,1,Lq,Lk)` | `(B, Lq, d_model)` | Hoàng Lâm Tùng |
| `Padding Mask` | `seq: (B, L)` | `(B, 1, 1, L)` (`bool`, `True`=giữ) | Hoàng Lâm Tùng |
| `Causal Mask` | `size: int` (`L`) | `(1, 1, L, L)` (`bool`, tam giác dưới) | Hoàng Lâm Tùng |
| `Encoder` | `src_emb:(B,Ls,D)`, `src_mask:(B,1,1,Ls)` | `memory: (B, Ls, d_model)` | Doãn Duy Lợi |
| `Decoder` | `tgt_emb:(B,Lt,D)`, `memory:(B,Ls,D)`, `src_mask`, `tgt_mask` | `(B, Lt, d_model)` | Hoàng Thị Linh Hương |
| `Transformer.forward()` | `src: (B, Ls)`, `tgt: (B, Lt)` | `logits: (B, Lt, tgt_vocab)` | Hoàng Thị Linh Hương |

---

## 4. Lịch trình thực hiện chi tiết theo buổi (Ngày 1 – Ngày 5)

| Ngày & Buổi | Hoàng Lâm Tùng | Doãn Duy Lợi | Hoàng Thị Linh Hương | Mốc đồng bộ & Sản phẩm cuối ngày |
| :--- | :--- | :--- | :--- | :--- |
| **Ngày 1 – Sáng** | Cài môi trường, tải IWSLT'15 vào `data/raw/`, viết `tokenizer.py` (SentencePiece + NFC). | Cài đặt `src/model/layers.py` (`FFN` + `SublayerConnection` Pre-LN). | Đọc kỹ `configs/transformer_base.yaml`, viết khung chi tiết `decoder.py` & `transformer.py`. | **Sync 12h:** Cả nhóm chốt `vocab_size=16000`, `max_seq_len=256`, `pad/bos/eos` IDs. |
| **Ngày 1 – Chiều** | Hoàn thiện `dataset.py` (DataLoader) & `embeddings.py` (`TokenEmb + PosEnc`). | Viết `optimizer.py` (Noam LR) & `loss.py` (Label Smoothing). | Viết `src/evaluation/metrics.py` (`SacreBLEU`, `chrF++`, `Term Accuracy`). | **Deliverable Ngày 1:** Tạo được file vocab `.model`, DataLoader chạy ra batch chuẩn. |
| **Ngày 2 – Sáng** | Cài đặt `attention.py` (`scaled_dot_product` + `MHA`) & `masks.py`. | Ghép `encoder.py` dùng `MHA` của Tùng + viết `test_encoder.py`. | Ghép `decoder.py` & `transformer.py` (Xavier init) + viết `test_decoder_transformer.py`. | **Sync 12h:** Mở PR nhánh từng người, review chéo Tensor shape trên GitHub. |
| **Ngày 2 – Chiều** | Chạy `test_attention_masks.py` (4/4 pass); **Mini-seminar 1 (30p):** Tùng giảng Attention & Mask. | Fix lỗi ghép `Encoder`; viết xong `trainer.py` (`train_one_epoch` + `evaluate_translation`). | Chạy `test_decoder_transformer.py` (kể cả Causal Leak Test); cài `greedy_decode()`. | **Mốc 1 (Cuối Ngày 2):** `pytest tests/` đạt **10/10 PASSED**; chạy thông `forward + backward`! |
| **Ngày 3 – Sáng** | Sưu tầm & làm sạch 50–100 câu song ngữ Luật/Hành chính làm tập kiểm thử chuyên ngành. | Hoàn thiện `train.py`; chạy huấn luyện **Baseline V0** (Transformer Lite + Greedy) trên Colab/Kaggle T4. | Hoàn thiện `evaluate.py`; tích hợp `greedy_decode` vào vòng `evaluate_translation` của Lợi. | **Sync 12h:** Xác nhận Train Loss giảm đều, không bị `NaN`, dịch được câu ngắn. |
| **Ngày 3 – Chiều** | Kiểm tra & xử lý các lỗi padding/OOV trên tập câu Luật; tinh chỉnh dropout nếu overfit. | Chạy **Cải tiến V1** (Transformer Base + Noam + Label Smoothing, lưu best theo `Val BLEU`); **Mini-seminar 2 (30p):** Lợi giảng Encoder & Noam. | Cài xong `beam_search_decode(beam_size=4, length_penalty=0.6)`. | **Mốc 2 (Cuối Ngày 3):** Có checkpoint V0 & V1 cùng bảng điểm `BLEU / chrF++ / Term Acc` đầu tiên. |
| **Ngày 4 – Sáng** | Hỗ trợ chuẩn hóa dữ liệu Luật cho bước fine-tune V2; đo so sánh `Dropout` / `BPE-Dropout`. | Chạy **Cải tiến V2**: Fine-tune `vinai/vinai-translate-en2vi-v2` (FP16 / LoRA, `max_len=512–1024`, best theo `BLEU`). | Chạy `benchmark_models.py` so sánh trực tiếp V0, V1 và V2 (`VinAI-v2` gốc vs sau FT) trên cùng tập Test Luật. | **Sync 12h:** So sánh số liệu thực tế giữa V0/V1 và V2. |
| **Ngày 4 – Chiều** | Phân tích lỗi tách từ (Vocab) trên thuật ngữ pháp lý (`shall`, `Decree`, `Circular`). | Xuất biểu đồ đường cong `Train Loss` vs `Val BLEU` chứng minh vì sao không dùng `Val Loss`. | Thử nghiệm tham chiếu **V3 (`TranslateGemma 4B`)** nếu có GPU; **Mini-seminar 3 (30p):** Hương giảng Cross-Attention & Beam Search. | **Mốc 3 (Cuối Ngày 4):** Hoàn tất toàn bộ bảng số liệu thực nghiệm & ví dụ định tính. |
| **Ngày 5 – Sáng** | Viết phần báo cáo: *Đầu vào Vocab, Embeddings, Attention & Dữ liệu Luật*. | Viết phần báo cáo: *Encoder, Huấn luyện V0/V1/V2 & Lý do không dùng Val Loss*. | Hoàn thiện `app/demo.py` (Gradio so sánh V1 vs V2); viết phần *Decoder, Beam Search & Kết quả*. | **Sync 12h:** Ghép toàn bộ báo cáo, kiểm tra không còn ô `[Điền sau]`. |
| **Ngày 5 – Chiều** | Tập dượt trình bày & hỏi đáp chéo phần mình và phần bạn khác. | Tập dượt trình bày & kiểm tra chạy mượt demo/code trên máy chiếu. | Hoàn thiện slide thuyết trình & chạy thử demo live 5 câu Luật mẫu. | **Mốc 4 (Cuối Ngày 5):** Hoàn thiện repo `main`, báo cáo, slide & sẵn sàng bảo vệ! |

---

## 5. Quy trình làm việc Git & Bộ câu hỏi tự kiểm tra kiến thức Transformer

### 5.1. Quy ước nhánh Git (tránh xung đột code)
- Không push trực tiếp code chưa test lên `main`. Mỗi thành viên tạo nhánh riêng từ `main`:
  - Tùng: `feat/tung-attention-data`
  - Lợi: `feat/loi-encoder-trainer`
  - Hương: `feat/huong-decoder-eval`
- Quy chuẩn commit ngắn gọn: `feat(attention): implement multi-head attention`, `test(encoder): add noam lr test`, `fix(decoder): fix causal mask shape`.
- **Luật Review chéo:** Mọi Pull Request trong `src/model/` bắt buộc có **2 người còn lại đọc và approve** trước khi merge vào `main`.

### 5.2. 6 câu hỏi kiểm tra kiến thức (cả 3 thành viên phải trả lời trôi chảy trước khi bảo vệ)
1. *Đầu vào và đầu ra thực sự của Transformer là gì?* (Chuỗi Token IDs tra từ Vocab `(B, L)` → Phân phối xác suất trên toàn bộ Vocab đích `(B, Lt, |V_tgt|)`).
2. *Tại sao trong Scaled Dot-Product Attention phải chia cho $\sqrt{d_k}$?* (Tránh tích vô hướng quá lớn làm Softmax bị bão hòa, đạo hàm tiệm cận 0).
3. *Khác biệt giữa Padding Mask và Causal Mask là gì?* (Padding che ô trống `<pad>`; Causal che các từ tương lai trong Decoder).
4. *Cross-Attention trong Decoder lấy Q, K, V từ đâu?* (`Q` từ Decoder tiếng Việt; `K, V` từ `memory` của Encoder tiếng Anh).
5. *Tại sao trong dịch máy thực tế không dùng `Val Loss` để chọn mô hình tốt nhất?* (Exposure Bias từ Teacher Forcing, phạt oan từ đồng nghĩa đúng luật, nghịch lý Label Smoothing).
6. *Vì sao cần nâng cấp từ Transformer Scratch (V0/V1) lên `vinai/vinai-translate-en2vi-v2` (V2)?* (Khắc phục bệnh đói dữ liệu, tận dụng kiến thức tiền huấn luyện + độ dài 1024 tokens cho điều khoản luật dài).
