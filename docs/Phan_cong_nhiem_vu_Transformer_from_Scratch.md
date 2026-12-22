# Cấu Trúc Dự Án & Phân Công Nhiệm Vụ Nhóm
## Dự án: Dịch máy Anh – Việt theo hướng Transformer from Scratch (PyTorch)

- **Ngày lập kế hoạch:** 22/12/2026
- **Lĩnh vực mục tiêu:** Dịch tài liệu **Luật pháp & Văn bản hành chính Nhà nước** (Anh → Việt), tự chủ/offline đảm bảo bảo mật dữ liệu.
- **Đánh giá thực tế:** Theo dõi `Val Loss` để kiểm tra hội tụ, nhưng **KHÔNG dùng `Val Loss` chọn best model** — bắt buộc dùng `SacreBLEU`, `chrF++`, `COMET/xCOMET` và `Term Accuracy` (thuật ngữ pháp lý) qua `benchmark_models.py`.
- **Thành viên nhóm (3 người):**
  1. **Hoàng Lâm Tùng**
  2. **Doãn Duy Lợi**
  3. **Hoàng Thị Linh Hương**
- **Nguyên tắc phân công cốt lõi:** Cả 3 thành viên **đều trực tiếp xây dựng các thành phần lõi của kiến trúc Transformer** (không tách kiểu "1 người làm model, 2 người làm dữ liệu/báo cáo"), đồng thời áp dụng quy trình **review code chéo** và **hợp đồng Tensor Shape** để cả 3 cùng nắm vững trọn vẹn kiến trúc Transformer.

---

## 1. Cấu trúc thư mục & file cơ bản của dự án (Project Structure)

Cấu trúc dưới đây được thiết kế theo hướng **tách nhỏ từng khối của Transformer thành từng file riêng biệt** trong `src/model/` để 3 thành viên có thể code song song trên Git mà không bị xung đột (merge conflict):

```text
Machine_Translator/
├── configs/
│   └── transformer_base.yaml         # Toàn bộ siêu tham số (d_model, n_heads, N, lr, warmup...)
├── data/
│   ├── raw/                          # Dữ liệu gốc IWSLT'15 En-Vi (train/tst2012/tst2013)
│   └── processed/                    # Dữ liệu sau làm sạch & file model SentencePiece (.model/.vocab)
├── docs/                             # Tài liệu đề xuất, phân công nhiệm vụ, báo cáo đồ án
├── src/
│   ├── data/
│   │   ├── tokenizer.py              # [Tùng] Huấn luyện & nạp SentencePiece / BPE
│   │   └── dataset.py                # [Tùng] Dataset, Collate_fn & DataLoader (padding batch)
│   ├── model/                        # === TRÁI TIM TRANSFORMER (Cả 3 cùng đóng góp) ===
│   │   ├── embeddings.py             # [Tùng] Token Embedding (×√d_model) + Positional Encoding
│   │   ├── attention.py              # [Tùng] Scaled Dot-Product Attention & Multi-Head Attention
│   │   ├── masks.py                  # [Tùng] Padding Mask & Causal (Look-Ahead) Mask
│   │   ├── layers.py                 # [Lợi]  Position-wise Feed-Forward (FFN) + Residual & LayerNorm
│   │   ├── encoder.py                # [Lợi]  EncoderLayer & Encoder (xếp chồng N lớp)
│   │   ├── decoder.py                # [Hương] DecoderLayer (Masked Self-Attn + Cross-Attn + FFN) & Decoder
│   │   └── transformer.py            # [Hương] Ghép toàn bộ Transformer + Generator (Linear → Softmax)
│   ├── training/
│   │   ├── optimizer.py              # [Lợi]  Noam Learning Rate Scheduler (Warmup + Decay)
│   │   ├── loss.py                   # [Lợi]  Label Smoothing Cross-Entropy Loss (bỏ qua PAD)
│   │   └── trainer.py                # [Lợi]  Vòng lặp Train/Val (Teacher Forcing, Grad Clip, Checkpoint)
│   ├── inference/
│   │   └── decode.py                 # [Hương] Greedy Search & Beam Search (tự hồi quy từng bước)
│   └── evaluation/
│       └── metrics.py                # [Hương] Tính điểm SacreBLEU, chrF, TER & lưu log lỗi dịch
├── tests/
│   ├── test_attention_masks.py       # [Tùng] Kiểm tra shape & giá trị Attention, Mask
│   ├── test_encoder.py               # [Lợi]  Kiểm tra shape Encoder & đường cong Noam LR
│   └── test_decoder_transformer.py   # [Hương] Kiểm tra end-to-end forward pass & Beam Search
├── app/
│   └── demo.py                       # [Hương + Cả nhóm] Web demo nhập câu Anh → Việt (Gradio)
├── train.py                          # Script chạy huấn luyện chính (gọi Trainer)
├── evaluate.py                       # Script đánh giá trên tập Test (IWSLT tst2013)
├── requirements.txt                  # torch, sentencepiece, sacrebleu, pyyaml, pytest, gradio
└── README.md                         # Hướng dẫn cài đặt, chạy train/test và kết quả
```

---

## 2. Phân công chi tiết cho 3 thành viên (Tập trung vào lõi Transformer)

### 2.1. Hoàng Lâm Tùng — Khối Đầu vào, Mã hóa Vị trí & Cơ chế Attention

- **Vai trò chính trong Transformer:** Xây dựng toàn bộ phần "đọc chữ thành vector" và "trái tim Attention" mà cả Encoder lẫn Decoder đều phải gọi lại.
- **Các module phụ trách:**
  1. `src/model/embeddings.py`:
     - Cài đặt `TokenEmbedding` (nhân với $\sqrt{d_{model}}$ theo đúng bài báo gốc để cân bằng độ lớn với tín hiệu vị trí).
     - Cài đặt `PositionalEncoding` bằng hàm `sin`/`cos` (giúp Transformer nhận biết thứ tự từ khi đọc song song cả câu).
  2. `src/model/attention.py`:
     - Cài đặt **Scaled Dot-Product Attention**: $\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V$.
     - Cài đặt **Multi-Head Attention**: Chiếu $Q, K, V$ qua các lớp Linear, tách thành `n_heads` đầu chú ý song song, tính Attention rồi ghép (concat) và chiếu ngược lại $d_{model}$.
  3. `src/model/masks.py`:
     - **Padding Mask:** Che các token `<pad>` để Attention không dồn trọng số vào khoảng trống.
     - **Causal (Look-Ahead) Mask:** Ma trận tam giác trên che các từ tương lai cho Decoder.
  4. `src/data/tokenizer.py` & `src/data/dataset.py`:
     - Huấn luyện từ điển Subword (`SentencePiece`, ~16k–32k tokens) trên IWSLT'15 và viết `DataLoader` xuất batch chuẩn.
  5. `tests/test_attention_masks.py`: Viết unit test kiểm tra output shape và xác minh trọng số Attention tại vị trí bị mask bằng `0`.
- **Kiến thức Transformer được củng cố:** Bản chất toán học của $Q, K, V$; lý do chia cho $\sqrt{d_k}$ (tránh bão hòa Softmax); cách tách/ghép tensor 4 chiều `(B, H, L, d_k)`; ý nghĩa của Positional Encoding và Masking.

---

### 2.2. Doãn Duy Lợi — Khối Tầng Xử lý, Kiến trúc Encoder & Chiến lược Huấn luyện

- **Vai trò chính trong Transformer:** Xây dựng các khối xử lý phi tuyến, kết nối tắt giúp mạng học sâu ổn định, ghép thành hoàn chỉnh nhánh **Encoder**, và thiết kế động cơ huấn luyện chuẩn Transformer.
- **Các module phụ trách:**
  1. `src/model/layers.py`:
     - Cài đặt **Position-wise Feed-Forward Network (FFN)**: Hai lớp Linear (`d_model → d_ff → d_model`) kẹp hàm kích hoạt ReLU/GELU và Dropout — đóng vai trò "xử lý và tinh luyện thông tin" độc lập tại từng vị trí từ sau khi đã tổng hợp ngữ cảnh bằng Attention.
     - Cài đặt **SublayerConnection (Residual Connection + LayerNorm)**: Công thức `x + Dropout(Sublayer(LayerNorm(x)))` (Pre-LN, dễ hội tụ hơn cho người mới) hoặc Post-LN.
  2. `src/model/encoder.py`:
     - Cài đặt `EncoderLayer`: Ghép `MultiHeadAttention` (của Tùng) + `FFN` + 2 khối `SublayerConnection`.
     - Cài đặt `Encoder`: Xếp chồng `N` lớp `EncoderLayer` (mặc định `N=6`, bản nhẹ `N=4`) kèm lớp `LayerNorm` cuối.
  3. `src/training/optimizer.py` & `src/training/loss.py`:
     - Cài đặt **Noam Learning Rate Scheduler** (tăng dần tuyến tính trong `warmup_steps`, sau đó giảm theo nghịch đảo căn bậc hai số bước).
     - Cài đặt **Label Smoothing Cross-Entropy Loss** (`label_smoothing=0.1`, bỏ qua `pad_idx`).
  4. `src/training/trainer.py` & `train.py`:
     - Vòng lặp huấn luyện dùng **Teacher Forcing**, `clip_grad_norm_(1.0)`, theo dõi `Train/Val Loss` để kiểm tra hội tụ, nhưng **chọn & lưu best checkpoint dựa trên điểm `Val SacreBLEU / chrF` sau khi giải mã thật** (không dùng `Val Loss` làm tiêu chí đánh giá mô hình thực tế).
  5. `tests/test_encoder.py`: Kiểm tra shape ra/vào của `Encoder`, kiểm tra gradient chạy thông (không `NaN`) và vẽ kiểm chứng đường cong Noam LR.
- **Kiến thức Transformer được củng cố:** Vai trò của FFN trong Transformer, vì sao Residual + LayerNorm giải quyết mất đạo hàm (vanishing gradient), sự khác biệt Pre-LN vs Post-LN, cơ chế Teacher Forcing và tại sao Transformer không thể hội tụ tốt nếu thiếu Warmup.

---

### 2.3. Hoàng Thị Linh Hương — Kiến trúc Decoder, Ghép Transformer Hoàn chỉnh & Giải mã

- **Vai trò chính trong Transformer:** Xây dựng nhánh **Decoder** (nơi diễn ra phép "dịch" thực sự nhờ Cross-Attention), lắp ráp toàn bộ kiến trúc **Transformer hoàn chỉnh**, và xây dựng thuật toán sinh câu dịch + đánh giá chất lượng.
- **Các module phụ trách:**
  1. `src/model/decoder.py`:
     - Cài đặt `DecoderLayer` gồm đủ 3 tầng con:
       1. *Masked Multi-Head Self-Attention* (nhìn các từ tiếng Việt đã sinh trước đó, dùng Causal Mask của Tùng).
       2. *Multi-Head Cross-Attention* (lấy `Q` từ Decoder để tra cứu `K, V` từ đầu ra của `Encoder` do Lợi xây dựng — đây là cầu nối trực tiếp Anh ↔ Việt).
       3. *Feed-Forward Network* (dùng lại khối FFN + SublayerConnection của Lợi).
     - Cài đặt `Decoder`: Xếp chồng `N` lớp `DecoderLayer`.
  2. `src/model/transformer.py`:
     - Ghép `TokenEmbedding` + `PositionalEncoding` (Tùng) + `Encoder` (Lợi) + `Decoder` (Hương) + lớp `Generator` (`Linear(d_model, tgt_vocab)`).
     - Khởi tạo trọng số chuẩn bằng `Xavier Uniform` (`nn.init.xavier_uniform_`) để mô hình học ổn định ngay từ epoch 1.
  3. `src/inference/decode.py`:
     - Cài đặt **Greedy Decoding** (nhanh, dùng để kiểm tra nhanh trong lúc train).
     - Cài đặt **Beam Search Decoding** (`num_beams=4`, kèm chuẩn hóa độ dài Length Penalty để tránh mô hình thích câu quá ngắn).
  4. `src/evaluation/metrics.py`, `evaluate.py` & `app/demo.py`:
     - Đo lường bằng **SacreBLEU**, **chrF**, **TER** trên tập `tst2013`, xuất bảng ví dụ phân tích lỗi dịch và tạo giao diện web demo đơn giản (Gradio).
  5. `tests/test_decoder_transformer.py`: Kiểm tra forward pass end-to-end với batch giả lập, xác minh Decoder không bị rò rỉ thông tin tương lai (causal leak test).
- **Kiến thức Transformer được củng cố:** Cơ chế Cross-Attention nối ngôn ngữ nguồn–đích, cách lắp ráp đầy đủ Encoder–Decoder + Generator, sự khác biệt căn bản giữa lúc Train (song song toàn câu) và lúc Inference (tự hồi quy sinh từng token), và thuật toán Beam Search.

---

## 3. Hợp đồng giao diện Tensor (Interface Contract)

Để 3 thành viên code độc lập mà ghép vào khớp ngay lập tức, cả nhóm thống nhất các quy ước kích thước (shape) sau:

| Thành phần | Đầu vào (Input Shape) | Đầu ra (Output Shape) | Người phụ trách |
| :--- | :--- | :--- | :--- |
| `TokenEmbedding + PosEnc` | `(B, L)` (kiểu `LongTensor`) | `(B, L, d_model)` | Hoàng Lâm Tùng |
| `MultiHeadAttention` | `Q: (B, Lq, d_model)`, `K, V: (B, Lk, d_model)`, `mask: (B, 1, Lq, Lk)` | `(B, Lq, d_model)` | Hoàng Lâm Tùng |
| `Padding Mask` | `seq: (B, L)` | `(B, 1, 1, L)` (`bool`, `True` = giữ) | Hoàng Lâm Tùng |
| `Causal Mask` | `size: int` (`L`) | `(1, 1, L, L)` (`bool`, tam giác dưới) | Hoàng Lâm Tùng |
| `Encoder` | `src_emb: (B, Ls, d_model)`, `src_mask: (B, 1, 1, Ls)` | `memory: (B, Ls, d_model)` | Doãn Duy Lợi |
| `Decoder` | `tgt_emb: (B, Lt, d_model)`, `memory: (B, Ls, d_model)`, `src_mask`, `tgt_mask` | `(B, Lt, d_model)` | Hoàng Thị Linh Hương |
| `Transformer.forward()` | `src: (B, Ls)`, `tgt: (B, Lt)` | `logits: (B, Lt, tgt_vocab)` | Hoàng Thị Linh Hương |

*(Ký hiệu: `B` = batch size, `Ls` = độ dài câu tiếng Anh, `Lt` = độ dài câu tiếng Việt, `d_model` = 512 hoặc 256).*

---

## 4. Lộ trình phối hợp 5 ngày (Ngày 1 – Ngày 5) & Cơ chế học chéo

| Ngày | Hoàng Lâm Tùng | Doãn Duy Lợi | Hoàng Thị Linh Hương | Mốc chung của cả nhóm |
| :---: | :--- | :--- | :--- | :--- |
| **Ngày 1** | Cài đặt `tokenizer.py`, `dataset.py`, `embeddings.py` | Cài đặt `layers.py` (FFN, Residual + LayerNorm) | Nghiên cứu chi tiết Decoder, thiết kế `transformer.py` & khung test | Thống nhất `configs/transformer_base.yaml` (`max_seq_len=256`) & Hợp đồng Tensor Shape |
| **Ngày 2** | Hoàn thiện `attention.py`, `masks.py` + `test_attention_masks.py` | Ghép `encoder.py` dùng Attention của Tùng + `test_encoder.py` | Ghép `decoder.py` & `transformer.py` + `test_decoder_transformer.py` | **Mốc 1:** Chạy thông `forward + backward` toàn bộ Transformer trên dữ liệu giả (dummy batch) |
| **Ngày 3** | Hỗ trợ debug Mask/Padding khi train thật, tinh chỉnh vocab size | Hoàn thiện `optimizer.py` (Noam), `loss.py`, `trainer.py` (chọn best theo BLEU) | Cài đặt `Greedy Decode` & `metrics.py` (`SacreBLEU/chrF++/Term Acc`) | **Mốc 2:** Huấn luyện xong Baseline V0/V1 đầu tiên, Loss giảm đều, dịch được câu đơn giản |
| **Ngày 4** | Thử nghiệm Dropout / BPE-Dropout cải thiện overfit | Chạy train `Transformer Base` & fine-tune `VinAI-v2` | Hoàn thiện `Beam Search (B=4)` + chạy `benchmark_models.py` | **Mốc 3:** Đối chiếu hoàn chỉnh V0/V1 (Scratch) → V2 (`VinAI-v2`) → V3 (`TranslateGemma`) |
| **Ngày 5** | Review chéo, viết phần Attention & luồng Đầu vào Vocab trong báo cáo | Viết phần Encoder, Huấn luyện & lý do không dùng `Val Loss` | Hoàn thiện `app/demo.py` (Gradio), phân tích câu luật & tổng hợp báo cáo | **Mốc 4:** Hoàn thiện báo cáo, slide và tập dượt hỏi đáp bảo vệ |

### Quy tắc học chéo bắt buộc (để cả 3 đều nắm vững Transformer)
1. **Code Review bắt buộc:** Mọi Pull Request trong `src/model/` phải được **cả 2 thành viên còn lại đọc và duyệt** trước khi merge vào `main`.
2. **3 buổi chia sẻ ngắn (30 phút/buổi):**
   - *Buổi 1 (Tùng trình bày):* Đi từng dòng code của `Scaled Dot-Product Attention`, `Multi-Head` và `Causal Mask`.
   - *Buổi 2 (Lợi trình bày):* Giải thích `EncoderLayer`, `Pre-LN vs Post-LN`, `Teacher Forcing` và `Noam Schedule`.
   - *Buổi 3 (Hương trình bày):* Giải thích `Cross-Attention` trong `DecoderLayer`, cách khởi tạo Xavier và `Beam Search`.
3. **Đọc hiểu toàn bộ luồng dữ liệu:** Trước khi bảo vệ, mỗi thành viên phải tự giải thích trôi chảy được hành trình của một câu tiếng Anh đi từ `tokenizer` → `Encoder` → `Decoder` → `Beam Search` → câu tiếng Việt.
