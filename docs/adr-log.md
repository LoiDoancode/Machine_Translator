# ADR Log — Machine_Translator (MT)

> **Mã:** MT-DOC-02 | **Phiên bản:** 0.1.0 | **Ngày:** 2026-12-22 | **Trạng thái:** 🟡 Draft
> **Lịch sử bump:** 0.1.0 (2026-12-22, tạo mới): đóng khung 3 ADR nền tảng đã có sẵn trong `README.md` và `docs/Phan_cong_nhiem_vu_Transformer_from_Scratch.md`.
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
Xây dựng hoàn chỉnh Transformer Encoder–Decoder từ đầu trong `src/model/` bằng PyTorch, đồng thời giữ lộ trình đối chiếu với mô hình tiền huấn luyện (`EnViT5`, `VinAI-v2`, `TranslateGemma`) qua `benchmark_models.py`.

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

## Đọc tiếp
- [context-map.md](context-map.md) — sơ đồ ranh giới module và luồng dữ liệu dựa trên các ADR trên.
