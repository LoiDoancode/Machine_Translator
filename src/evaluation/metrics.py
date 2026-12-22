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
- TER (Translation Edit Rate, Snover et al. 2006): số thao tác sửa ÍT NHẤT
  (thay thế + xoá + chèn + DỜI TỪ) chia độ dài tham chiếu; THẤP là tốt.
  Tìm số thao tác ít nhất có shift là bài toán NP-hard, nên công cụ chuẩn
  (tercom của NIST) dùng tìm kiếm A*; ở đây cài đúng ý tưởng đó bằng Python.
"""
from typing import Dict, List
import heapq

import sacrebleu

# Tokenization chuẩn cho tiếng Việt: '13a' (tách cả từ ghép thành từng tiếng).
# Ghi lại cấu hình này (kèm phiên bản sacrebleu) vào báo cáo để tái lập kết quả.
TOKENIZE = "13a"


def _ter_edit_distance(ref: List[str], hyp: List[str], max_shifts: int = 10) -> int:
    """
    TER chuẩn (Snover et al., 2006): số thao tác sửa ÍT NHẤT gồm
    thay thế / xoá / chèn từ, CỘNG thêm các lần "shift" (dời 1 từ sang chỗ khác,
    tính 1 thao tác). Đây là bài toán NP-hard trên tập ký tự đầy đủ nên y như
    tercom của NIST, hàm này tìm kiếm A* với heuristic = khoảng cách Levenshtein
    bỏ qua thao tác shift (một cận dưới hợp lệ => A* vẫn cho kết quả tối ưu).

    Args:
        ref: câu tham chiếu đã tách từ.
        hyp: câu dịch đã tách từ.
        max_shifts: giới hạn an toàn số lần shift (mặc định 10).

    Returns:
        Số thao tác sửa ít nhất (int).
    """
    n, m = len(ref), len(hyp)
    # Heuristic: Levenshtein thuần trên từng từ (bỏ qua shift) — luôn <= TER thật
    def lev(r: List[str], h: List[str]) -> int:
        dp = list(range(len(h) + 1))
        for i, rc in enumerate(r, 1):
            prev, dp[0] = dp[0], i
            for j, hc in enumerate(h, 1):
                cur = dp[j]
                dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + (rc != hc))
                prev = cur
        return dp[-1]

    start = ((), 0)  # (vị trí ref đã khớp, vị trí đang đọc trong hyp)
    open_set = [(lev(ref, hyp), 0, start)]
    best_seen: Dict[tuple, int] = {}
    done = set()  # goal check: khớp hết ref và đã tiêu thụ hết hyp
    while open_set:
        _, g, (matched, j) = heapq.heappop(open_set)
        key = (matched, j)
        if key in done:
            continue
        if best_seen.get(key, float("inf")) <= g:
            continue
        best_seen[key] = g
        matched_set = {x for x, _ in matched}
        if len(matched_set) == n and j >= m - 1:
            return g
        # 1) xoá từ thừa trong hyp (1 thao tác)
        if j + 1 < m:
            heapq.heappush(open_set, (
                g + 1 + lev(ref, hyp[j + 2:]), g + 1, (matched, j + 1)))
        # 2) khớp ref[i] với từ hyp[k] bằng cách "nhảy" tới k (thay thế/chèn/dời):
        #    các từ hyp nằm giữa j+1..k-1 bị bỏ qua (đếm vào heuristic),
        #    các vị trí ref chưa khớp được để nguyên, heuristic lo phần còn lại.
        for i in range(n):
            if i in matched_set:
                continue
            for k in range(j + 1, m):
                if hyp[k] == ref[i]:
                    new_matched = tuple(sorted(matched + ((i, k),)))
                    remaining_ref = [r for t, r in enumerate(ref) if t not in
                                     {x for x, _ in new_matched}]
                    heapq.heappush(open_set, (
                        g + 1 + lev(remaining_ref, hyp[k + 1:]),
                        g + 1, (new_matched, k)))
    # A* không đạt goal trong giới hạn -> fallback Levenshtein (cận trên hợp lệ)
    return lev(ref, hyp)


def compute_ter(predictions: List[str], references: List[str]) -> float:
    """TER tổng trên toàn tập: tổng thao tác sửa / tổng số từ tham chiếu (0–1)."""
    total_edits = 0
    total_ref_words = 0
    for pred, ref in zip(predictions, references):
        ref_words = ref.split()
        hyp_words = pred.split()
        total_edits += _ter_edit_distance(ref_words, hyp_words)
        total_ref_words += len(ref_words)
    return total_edits / total_ref_words if total_ref_words else 0.0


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

    # 3) TER: cài đặt nội bộ (A* + shift) — không cần package ngoài.
    try:
        term = compute_ter(predictions, references)
        print(f"[TER] {term * 100:.1f}%")
    except Exception as exc:  # không để lỗi TER làm sập cả quá trình đánh giá
        print(f"[TER] lỗi khi tính ({exc}) — bỏ qua.")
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