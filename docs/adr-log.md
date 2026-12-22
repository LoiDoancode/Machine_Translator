# ADR Log — Machine_Translator (MT)

> **Mã:** MT-DOC-02 | **Phiên bản:** 0.1.0 | **Ngày:** 2026-12-22 | **Trạng thái:** 🟡 Draft
> **Lịch sử bump:** 0.1.0→0.2.0 (2026-12-22, đồng bộ `scripts/download_legal_phomt.py` & phản hồi bỏ `EnViT5`): thêm `ADR-MT-004` (chọn nguồn dữ liệu streaming `KietReal/Vietnamese-English-translation` thay thế IWSLT'15 làm nguồn chính) và ghi chú loại `EnViT5` ở `ADR-MT-001`. Loại 2 theo `CLAUDE.md` §L4.
> **Depends On:** [glossary.md](glossary.md)
> **Nguồn:** `README.md`, `docs/Phan_cong_nhiem_vu_Transformer_from_Scratch.md`

> ID nối cuối dãy, không renumber (`CLAUDE.md` §L3). Định dạng: Nygard (O3-A).

---

## ADR-MT-001: Xây dựng Transformer Encoder–Decoder từ đầu bằng PyTorch song song lộ trình nâng cấp Pre-trained EnViT5
**Trạng thái:** Accepted (`README.md`, 2026-12-22) | **Ngày:** 2026-12-22

### Bối cảnh
Dự án cần giải quyết đồng thời hai mục tiêu: (1) cả 3 thành viên nắm vững trọn vẹn kiến trúc lõi Transformer, và (2) đạt độ chuẩn xác thuật ngữ pháp lý & hành chính cao khi triển khai nội bộ offline (bảo mật dữ liệu).

### Phương án đã xem xét
| Phương án | Mô tả | Đánh giá |
|---|---|---|
| (a) Transformer from Scratch + lộ trình Pre-trained (`EnViT5` / `VinAI-v2`) | Tự cài đặt đầy đủ Transformer bằng PyTorch làm baseline V0/V1, sau đó fine-tune và đối chiếu với mô hình tiền huấn luyện | **Chọn** — đáp ứng cả mục tiêu học thuật lẫn chất lượng dịch thuật ngữ pháp lý |
| (b) Chỉ fine-tune mô hình tiền huấn luyện | Không cài đặt kiến trúc Transformer từ đầu | Loại — không đạt mục tiêu nắm vững kiến trúc lõi cho cả 3 thành viên |
| (c) Chỉ dùng API dịch đám mây bên thứ ba | Gọi API ngoài | Loại — không đáp ứng yêu cầu tự chủ/offline bảo mật cho văn bản Luật & Hành chính |

### Quyết định
Xây dựng hoàn chỉnh Transformer Encoder–Decoder từ đầu trong `src/model/` bằng PyTorch, đồng thời giữ lộ trình đối chiếu với mô hình tiền huấn luyện (`vinai/vinai-translate-en2vi-v2`, `TranslateGemma 4B/12B`) qua `benchmark_models.py` *(cập nhật 2026-12-22: chủ dự án loại bỏ `EnViT5`)*.

### Hệ quả
- **Tích cực:** Cả nhóm hiểu sâu từng tầng Attention, Mask, Encoder, Decoder, Noam LR, Beam Search; vẫn có hệ quy chiếu chất lượng cao ở giai đoạn nâng cấp.
- **Tiêu cực:** Tốn công cài đặt và kiểm thử hơn so với chỉ dùng thư viện có sẵn; mô hình from scratch trên dữ liệu nhỏ khó đạt chất lượng ngang mô hình tiền huấn luyện lớn.
- **Ràng buộc mới bắt buộc:** Mọi thành phần lõi trong `src/model/` phải có unit test CPU (`pytest tests/`).
- **Liên quan:** `GLOSS-MT-001`..`GLOSS-MT-006`, `ADR-MT-003`.

---

## ADR-MT-002: Không dùng `Val Loss` để chọn Best Model — chọn theo điểm giải mã thật
**Trạng thái:** Accepted (`Phan_cong_nhiem_vu_Transformer_from_Scratch.md`, 2026-12-22) | **Ngày:** 2026-12-22

### Bối cảnh
Trong dịch máy, `Val Loss` tính trên Teacher Forcing (`GLOSS-MT-006`) có thể giảm ngay cả khi chất lượng sinh câu tự hồi quy hoặc độ chính xác thuật ngữ pháp lý đi xuống.

### Phương án đã xem xét
| Phương án | Mô tả | Đánh giá |
|---|---|---|
| (a) Theo dõi `Val Loss` để kiểm hội tụ, chọn best model bằng `SacreBLEU`, `chrF++`, `COMET/xCOMET`, `Term Accuracy` | Đánh giá sau giải mã thật qua `src/evaluation/metrics.py` và `benchmark_models.py` | **Chọn** — phản ánh trực tiếp chất lượng câu dịch đầu ra và thuật ngữ pháp lý |
| (b) Chọn best checkpoint thuần theo `Val Loss` thấp nhất | Chỉ so sánh cross-entropy loss trên tập validation | Loại — lệch với mục tiêu chất lượng dịch thực tế |

### Quyết định
`src/training/trainer.py` chỉ dùng `Train/Val Loss` để quan sát hội tụ; quyết định lưu best checkpoint và báo cáo chất lượng mô hình phải dựa trên `SacreBLEU`, `chrF++`, `COMET/xCOMET` và `Term Accuracy` (`GLOSS-MT-007`).

### Hệ quả
- **Tích cực:** Kết quả đánh giá sát thực tế dịch văn bản Luật & Hành chính, tránh tối ưu giả theo loss.
- **Tiêu cực:** Vòng validation chậm hơn vì phải chạy bước giải mã (Greedy/Beam Search) trên tập validation.
- **Ràng buộc mới bắt buộc:** Mọi báo cáo điểm số phải ghi rõ tập test, mẫu số `n` và bộ chỉ số (`CLAUDE.md` §6).
- **Liên quan:** `GLOSS-MT-006`, `GLOSS-MT-007`.

---

## ADR-MT-003: Tách từng khối Transformer thành file riêng kèm Hợp đồng Tensor Shape
**Trạng thái:** Accepted (`Phan_cong_nhiem_vu_Transformer_from_Scratch.md`, 2026-12-22) | **Ngày:** 2026-12-22

### Bối cảnh
Nhóm gồm 3 thành viên cùng trực tiếp viết phần lõi Transformer trong lộ trình ngắn 5 ngày. Nếu dồn toàn bộ kiến trúc vào 1–2 file lớn sẽ liên tục phát sinh xung đột Git và lệch chiều tensor khi ghép nối.

### Phương án đã xem xét
| Phương án | Mô tả | Đánh giá |
|---|---|---|
| (a) Tách nhỏ `src/model/` theo khối + khóa Hợp đồng Tensor Shape | `embeddings.py`, `attention.py`, `masks.py` (Tùng); `layers.py`, `encoder.py` (Lợi); `decoder.py`, `transformer.py` (Hương) | **Chọn** — giảm tối đa merge conflict và cho phép viết unit test độc lập |
| (b) Một người viết toàn bộ model, hai người làm data/báo cáo | Phân chia theo vai trò truyền thống | Loại — không đạt mục tiêu cả 3 thành viên cùng nắm vững kiến trúc lõi |

### Quyết định
Chia module trong `src/model/` theo đúng bảng phân công và khóa Hợp đồng Tensor Shape (`GLOSS-MT-005`) tại `docs/Phan_cong_nhiem_vu_Transformer_from_Scratch.md` §3.

### Hệ quả
- **Tích cực:** 3 thành viên phát triển song song ít xung đột; mỗi khối có test độc lập (`test_attention_masks.py`, `test_encoder.py`, `test_decoder_transformer.py`).
- **Tiêu cực:** Nếu đổi shape hoặc chữ ký hàm ở một module (vd `MultiHeadAttention` hoặc `Padding Mask`), phải đồng bộ ngay các module gọi nó và cập nhật tài liệu hợp đồng.
- **Ràng buộc mới bắt buộc:** Thay đổi trong `src/model/` phải qua `pytest tests/` và review chéo giữa các thành viên.
- **Liên quan:** `GLOSS-MT-005`, `ADR-MT-001`.

---

## ADR-MT-004: Dùng streaming subset từ `KietReal/Vietnamese-English-translation` (PhoMT + MTet + Luật) thay IWSLT'15
**Trạng thái:** Accepted (chọn Lựa chọn 2, 2026-12-22) | **Ngày:** 2026-12-22

### Bối cảnh
`IWSLT 2015` (TED Talks, ~133K câu) là văn nói cũ, thiếu thuật ngữ Luật pháp & Hành chính Nhà nước (`Decree`, `Circular`, `shall`, `force majeure`). Trong khi đó, tải toàn bộ PhoMT/MTet (nhiều GB) quá nặng cho máy cá nhân và không kịp tiến độ 5 ngày.

### Phương án đã xem xét
| Phương án | Mô tả | Đánh giá |
|---|---|---|
| (a) Streaming subset từ `KietReal/Vietnamese-English-translation` (`150K train / 2K val / 2K test` + tách `legal_test`) | Lọc Unicode NFC, HTML, dedup, tỷ lệ EN/VI `[0.4, 2.5]` qua `scripts/download_legal_phomt.py` | **Chọn** — dữ liệu mới, có văn bản Luật/Hành chính, nhẹ, chạy kịp 5 ngày |
| (b) Chỉ dùng `IWSLT 2015` | Phụ đề TED Talks (~133K câu) | Giữ `scripts/download_iwslt15.py` làm dự phòng, không làm nguồn chính |
| (c) Tải toàn bộ 6.46M dòng về ổ cứng | Lưu trọn PhoMT + MTet + Luật | Loại — tốn ổ cứng và thời gian huấn luyện vượt khung 5 ngày |

### Quyết định
Sử dụng `scripts/download_legal_phomt.py` (`streaming=True`) làm pipeline tải dữ liệu chính cho cả 3 thành viên; giữ `data/raw/*` và `data/processed/*` trong `.gitignore`.

### Hệ quả
- **Tích cực:** Dữ liệu mới, có sẵn tập `legal_test.en/.vi` chấm `Term Accuracy` (`GLOSS-MT-007`), mỗi thành viên tự chạy 1 lệnh có dữ liệu đồng nhất.
- **Tiêu cực:** Phụ thuộc kết nối Hugging Face khi chạy lần đầu và tốc độ lọc streaming.
- **Ràng buộc mới bắt buộc:** Logic làm sạch/lọc (`clean_text`, `is_valid_pair`, `is_legal_sentence`, `extract_pair`, `collect_split`) có unit test Tầng A tại `tests/test_download_legal_phomt.py`.
- **Liên quan:** `GLOSS-MT-007`, `ADR-MT-001`, `ADR-MT-002`.

---

## Đọc tiếp
- [context-map.md](context-map.md) — sơ đồ ranh giới module và luồng dữ liệu dựa trên các ADR trên.
