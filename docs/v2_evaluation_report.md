# Báo Cáo Đánh Giá Mô Hình V2 — `vinai/vinai-translate-en2vi-v2` (Zero-shot vs Fine-tuned)

> **Mã:** MT-DOC-06 | **Ngày đo:** 2026-12-31 | **Nhánh:** `feat/v2-vinai-complete` (`e08108d`)
> **Tập dữ liệu đóng băng:** `data/raw/legal_test.{en,vi}` (`n = 300` câu Luật & Hành chính; `0/300` rò rỉ với `train`)
> **Thiết bị đo:** NVIDIA GeForce RTX 4050 Laptop GPU (`fp16`, `batch_size=8`, `num_beams=4`, `no_repeat_ngram_size=3`, `decoder_start_token_id=vi_VN (66770)`, `forced_bos_token_id=None`)
> **Lệnh tái lập:**
> ```powershell
> $env:PYTHONPATH="."; python benchmark_models.py --split legal_test --max-samples 300 --v2-base vinai/vinai-translate-en2vi-v2 --v2-finetuned checkpoints/vinai_v2_legal_merged --batch-size 8 --output-md checkpoints/preds_v2_legal_test/table.md --output-csv checkpoints/preds_v2_legal_test/table.csv --save-preds-dir checkpoints/preds_v2_legal_test
> ```

**Kết luận:** **Bản V2 Fine-tuned hiện tại đạt chất lượng dịch rất tốt (`SacreBLEU = 64.44`, `chrF++ = 75.86`, `Term Accuracy = 73.7%`), nhưng gần như HÒA với bản V2 Zero-shot gốc (`SacreBLEU = 64.47`, `chrF++ = 75.74`, `Term Accuracy = 74.2%`).** Fine-tune giúp giữ sát định dạng hành chính/câu dài hơn một chút, nhưng chưa tạo bước nhảy vượt trội và phát sinh vài lỗi thuật ngữ đáng lưu ý (`Nghị định` → `Thông tư`, `Chủ nhiệm` → `Chủ tịch`).

---

## 1. Bảng kết quả định lượng tổng hợp (`n = 300`)

| Mô hình | n | SacreBLEU (13a) | chrF++ | TER (↓) | Term Accuracy | Latency (ms/câu) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **V2 VinAI-v2 (Zero-shot)** | 300 | **64.47** | 75.74 | **0.2689** | **74.2% (285/384)** | **303.8** |
| **V2 VinAI-v2 (Fine-tuned)** | 300 | 64.44 | **75.86** | 0.2705 | 73.7% (283/384) | 361.6 |
| *Chênh lệch (FT − ZS)* | 300 | *-0.03* | *+0.12* | *+0.0016* | *-0.5% (-2/384)* | *+57.8* |

### Thống kê so sánh từng câu & theo nhóm độ dài
- **Mức độ giống nhau giữa 2 mô hình:** `124/300` câu (**41.3%**) có bản dịch giống hệt nhau từng ký tự.
- **Tỉ lệ thắng theo `sentence_bleu (13a)` (`n = 300`):** Fine-tuned thắng `80/300` · Zero-shot thắng `89/300` · Hòa/Giống hệt `131/300`.
- **Tỉ lệ độ dài từ (`total words`):** Tham chiếu `12,350` từ · Zero-shot `11,880` (`0.962`) · Fine-tuned `11,998` (`0.971`).
- **Nhóm câu luật dài (`> 50` từ, `n = 51`):** Zero-shot `BLEU = 59.21` vs Fine-tuned `BLEU = 59.37` (`+0.16`).

---

## 2. Phân tích `Term Accuracy` theo từng thuật ngữ (`n = 384` lượt xuất hiện)

| Thuật ngữ (EN) | Zero-shot | Fine-tuned | Ghi chú |
| :--- | ---: | ---: | :--- |
| `shall` | 44/126 (34.9%) | 42/126 (33.3%) | **-2 lượt**; cả 2 thấp do câu luật Việt hay ẩn `shall` (dùng `"được"`, `"không được"`, `"chịu"`) |
| `article` | 108/109 (99.1%) | 108/109 (99.1%) | Rất ổn định |
| `clause` | 33/33 (100.0%) | 33/33 (100.0%) | Tuyệt đối |
| `decree` | 29/29 (100.0%) | 29/29 (100.0%) | Tuyệt đối |
| `circular` | 19/20 (95.0%) | 19/20 (95.0%) | Rất ổn định |
| `regulation` | 11/19 (57.9%) | 11/19 (57.9%) | Thường diễn đạt lại bằng `"nội quy"`, `"thể lệ"` |
| `administrative` | 6/8 (75.0%) | 6/8 (75.0%) | Ổn định |
| `pursuant to` | 6/6 (100.0%) | 6/6 (100.0%) | Tuyệt đối |
| `enterprise` | 6/6 (100.0%) | 6/6 (100.0%) | Tuyệt đối |
| `agreement` | 4/5 (80.0%) | 4/5 (80.0%) | Ổn định |
| `violation`, `liability`, `contract`, `ordinance`, `promulgate`, `amendment`, `penalty`, `dispute`, `supplement` | 100.0% (14/14) | 100.0% (14/14) | Tuyệt đối trên các mẫu xuất hiện |
| `compliance`, `resolution` | 50.0% (2/4) | 50.0% (2/4) | Cỡ mẫu nhỏ (`n=2` mỗi từ) |
| `liable` | 0/2 (0.0%) | 0/2 (0.0%) | Chưa khớp từ khóa trong Glossary (`n=2`) |

*(Lưu ý theo `CLAUDE.md` §6.1: các thuật ngữ có `n < 5` cần đọc phân số thô thay vì chỉ nhìn phần trăm.)*

---

## 3. Phân tích định tính (Điểm mạnh & Lỗi tiêu biểu)

### 3.1. Những câu Fine-tuned làm tốt hơn Zero-shot
| # câu | Delta BLEU | Phân tích ngắn |
| :--- | ---: | :--- |
| `#206` | `+39.8` (`43.0 → 82.8`) | Giữ đúng văn phong mệnh lệnh điều khoản (`"Sửa đổi, bổ sung khoản 2..."`) thay vì đổi sang bị động (`"được sửa đổi, bổ sung"`). |
| `#139` | `+36.1` (`31.5 → 67.6`) | Dịch `"is prohibited"` là `"không được uống rượu, bia"` sát bản gốc pháp luật hơn `"cấm uống rượu, bia"`. |
| `#14` | `+24.5` (`67.4 → 91.9`) | Gọn sát `"Kiểm lâm"` thay vì thêm chữ `"cơ quan Kiểm lâm"`. |
| `#209` | `+23.9` (`69.7 → 93.5`) | Giữ sát cấu trúc dẫn chiếu `"những nội dung quy định tại các điều 11,14,16,22"`. |

### 3.2. Những lỗi Fine-tuned cần khắc phục (so với Zero-shot)
| # câu | Delta BLEU | Lỗi thực tế |
| :--- | ---: | :--- |
| `#290` | `-19.9` (`46.9 → 27.0`) | **Lỗi pháp lý nghiêm trọng (ảo giác loại văn bản):** `"Article 23 hereof"` (tham chiếu *Nghị định này*) bị FT dịch nhầm thành **`"Điều 23 Thông tư này"`**, trong khi ZS dịch đúng **`"Điều 23 Nghị định này"`**. |
| `#276` | `+54.9` (`4.8 → 59.7`) | **Điểm trừ ẩn dù BLEU tăng nhờ viết HOA:** `"CHAIRMAN OF THE OFFICE OF GOVERNMENT"` → ZS dịch đúng chức danh **`"Chủ nhiệm Văn phòng Chính phủ"`**, FT viết HOA đúng nhưng dịch sai chức danh thành **`"CHỦ TỊCH VĂN PHÒNG CHÍNH PHỦ"`**. |
| `#227` | `-24.9` (`100.0 → 75.1`) | ZS khớp 100% đáp án; FT đảo trật tự mệnh đề làm giảm điểm SacreBLEU dù vẫn đúng nghĩa. |
| `#31`, `#6` | `-19.5`, `-21.7` | ZS khớp 100% đáp án; FT bỏ/thêm từ nhẹ (`"của"`, `"các"`). |

---

## 4. Nguyên nhân gốc rễ & Khuyến nghị cải thiện cho đợt V2.1 (nếu train lại)

1. **Vì sao FT gần như hòa với ZS?**
   - Tập `train` (`200,000` câu) trộn lẫn câu đời thường (PhoMT/MTet) với câu Luật, khiến tín hiệu học chuyên ngành pháp lý bị loãng.
   - LoRA `r=16, target_modules=["q_proj", "v_proj"]` với `lr=3e-5` chỉ cập nhật rất nhẹ nên mô hình giữ gần nguyên hành vi bản gốc (`41.3%` câu giống hệt nhau).
   - Quá trình chọn `best_checkpoint` trong đợt train vừa rồi chạy trên cấu hình `forced_bos_token_id` cũ bị lỗi (`eval_bleu ~7.11`), nên chưa chắc đã chọn được epoch tối ưu nhất.
2. **Đề xuất cụ thể nếu muốn nâng rõ rệt vượt Zero-shot:**
   - **Lọc tập fine-tune chuyên ngành (Domain-focused SFT):** Thay vì train lại trên 200k câu trộn, chỉ lọc tập **Luật/Hành chính sạch** (vd: 10k–30k câu chứa thuật ngữ pháp lý) để mô hình học sâu văn phong pháp điển, chạy nhanh gấp ~7–10 lần trên Colab T4 (~15–30 phút).
   - **Chạy lại với bản code đã sửa (`e08108d`):** Đảm bảo `metric_for_best_model="bleu"` chấm đúng bằng `decoder_start_token_id=vi_VN`.
   - **Bổ sung `COMET/xCOMET` (nếu cần đánh giá ngữ nghĩa):** Phản ánh công bằng hơn cho những câu FT diễn đạt đúng nghĩa nhưng đảo trật tự như `#227`.
   - **Chuẩn hóa lại `LEGAL_GLOSSARY` cho `shall`:** Tách hoặc mở rộng cách kiểm tra `shall` trong văn bản luật Việt Nam (không ép mọi câu phải có từ `"phải"`).
