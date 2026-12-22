"""
[Phụ trách: Hoàng Thị Linh Hương]
Tính điểm SacreBLEU, chrF, TER trên tập kiểm thử (IWSLT tst2013).

Cách hoạt động tóm tắt (để trình bày khi review chéo):
- SacreBLEU: BLEU chuẩn hoá — precision n-gram (n=1..4) CÓ CLIP theo số lần
  xuất hiện tối đa trong tham chiếu, nhân log rồi lấy trung bình nhân (geomean),
  cuối cùng nhân Brevity Penalty (phạt câu dịch ngắn hơn tham chiếu).
  sacrebleu chuẩn hoá tokenization/phiên bản nên kết quả so sánh được giữa
  các thí nghiệm (khác BLEU gốc của mỗi phòng lab tự tính một kiểu).
- chrF: tương tự nhưng so n-gram KÝ TỰ (mặc định n=1..6) thay vì n-gram từ —
  không cần cụm từ khớp nguyên nên hợp với tiếng Việt hơn BLEU từ.
- TER: số thao tác sửa (thay + xoá + chèn) chia độ dài tham chiếu; THẤP là tốt.
  SacreBLEU không có TER, cần thư viện `ter` (pip install ter).
"""
from typing import Dict, List

import sacrebleu

# Tokenization chuẩn cho tiếng Việt: '13a' (tách cả từ ghép thành từng tiếng).
# Ghi lại cấu hình này (kèm phiên bản sacrebleu) vào báo cáo để tái lập kết quả.
TOKENIZE = "13a"


def compute_metrics(
    predictions: List[str],
    references: List[str],
) -> Dict[str, float]:
    """
    Tính SacreBLEU, chrF và TER cho toàn bộ tập dịch.

    Args:
        predictions: danh sách câu mô hình dịch được (str), CÙNG THỨ TỰ với tham chiếu.
        references:  danh sách câu tham chiếu gốc (str).

    Returns:
        {"bleu": ..., "chrf": ..., "ter": ...}
        bleu/chrf: càng cao càng tốt (0–100). ter: càng ThẤP càng tốt (0–1).
    """
    assert len(predictions) == len(references), (
        "predictions và references phải cùng số lượng câu"
    )

    # 1) SacreBLEU: corpus_bleu nhận ([danh sách hyp], [danh sách ref cho mỗi câu])
    bleu = sacrebleu.corpus_bleu(
        predictions,
        [references],          # 1 tham chiếu/câu -> [references]
        tokenize=TOKENIZE,
    )
    # bleu.format() in ra đủ thông tin tái lập: điểm, precision từng n-gram,
    # BP, độ dài hyp/ref (sacrebleu 2.6 không còn thuộc tính .signature riêng).
    print(f"[BLEU] {bleu.format()}")

    # 2) chrF: điểm dựa trên n-gram ký tự, hợp với tiếng Việt hơn BLEU từ
    chrf = sacrebleu.corpus_chrf(predictions, [references])
    print(f"[chrF] {chrf}")

    # 3) TER: import chậm để dự án vẫn chạy được khi chưa cài `ter`.
    try:
        import ter  # pip install ter
        import tempfile, os
        # ter tính trên file nên phải ghi ra file tạm (định dạng mỗi câu 1 dòng)
        hyp_file = tempfile.NamedTemporaryFile("w", suffix=".hyp", delete=False, encoding="utf-8")
        ref_file = tempfile.NamedTemporaryFile("w", suffix=".ref", delete=False, encoding="utf-8")
        hyp_file.write("\n".join(predictions) + "\n")
        ref_file.write("\n".join(references) + "\n")
        hyp_file.close(); ref_file.close()
        score = ter.computeTER(ref_file.name, hyp_file.name)
        os.unlink(hyp_file.name); os.unlink(ref_file.name)
        term = score["total"] / 100.0  # ter trả về phần trăm -> đổi về 0–1
    except ImportError:
        print("[TER] chưa cài thư viện `ter` (pip install ter) — bỏ qua TER.")
        term = float("nan")

    return {"bleu": bleu.score, "chrf": chrf.score, "ter": term}


if __name__ == "__main__":
    # Chạy thử nhanh không cần model/dữ liệu — kiểm tra metric hoạt động:
    refs = ["The cat sat on the mat ."]
    hyps = [
        "The cat sat on the mat .",   # khớp hoàn hảo -> BLEU 100
        "The dog sat on the mat .",   # sai 1 từ     -> BLEU ~64
        "Mat the on sat cat .",       # đúng từ sai trật tự -> BLEU rất thấp
        "Cat sat mat .",              # ngắn mà đúng -> bị Brevity Penalty
    ]
    print(compute_metrics(hyps, refs * len(hyps)))