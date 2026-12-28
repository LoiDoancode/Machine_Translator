"""
[Phụ trách: Hoàng Lâm Tùng]
Kiểm tra chất lượng tập dữ liệu đóng băng cho V2 Fine-tune VinAI Translate v2:
  1. Khớp số dòng .en / .vi, không dòng trống, chuẩn hóa Unicode NFC.
  2. Kiểm tra rò rỉ dữ liệu (data leakage) giữa val/test/legal_test và train.
  3. Thống kê phân bố độ dài câu (min / median / p95 / max, tỉ lệ câu dài > 80 từ).
  4. Đo độ phủ thực tế của LEGAL_GLOSSARY (GLOSS-MT-007) trên legal_test và test.

Ví dụ chạy:
    python scripts/check_v2_data.py --raw-dir data/raw
    python scripts/check_v2_data.py --raw-dir data/raw --json-out data/processed/v2_data_report.json
"""
import argparse
import json
import math
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from src.evaluation.legal_glossary import LEGAL_GLOSSARY, _contains_term


def read_lines(path: Path) -> List[str]:
    with open(path, "r", encoding="utf-8") as f:
        return [line.rstrip("\r\n") for line in f]


def percentile(values: Sequence[int], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((p / 100.0) * len(ordered)) - 1))
    return float(ordered[idx])


def normalize_for_dedup(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).strip().lower().split())


def analyze_split(en_lines: Sequence[str], vi_lines: Sequence[str]) -> Dict[str, Any]:
    """Phân tích định lượng 1 split (.en / .vi) độc lập, chạy thuần CPU."""
    n_en = len(en_lines)
    n_vi = len(vi_lines)
    empty_en = sum(1 for s in en_lines if not s.strip())
    empty_vi = sum(1 for s in vi_lines if not s.strip())
    non_nfc_vi = sum(1 for s in vi_lines if s != unicodedata.normalize("NFC", s))

    en_word_lens = [len(s.split()) for s in en_lines if s.strip()]
    vi_word_lens = [len(s.split()) for s in vi_lines if s.strip()]
    long_en_80 = sum(1 for w in en_word_lens if w > 80)

    glossary_hits = 0
    matched_terms = set()
    for s in en_lines:
        s_low = s.lower()
        for term in LEGAL_GLOSSARY:
            if _contains_term(s_low, term.lower()):
                glossary_hits += 1
                matched_terms.add(term)

    return {
        "n_en": n_en,
        "n_vi": n_vi,
        "aligned": n_en == n_vi,
        "empty_en": empty_en,
        "empty_vi": empty_vi,
        "non_nfc_vi": non_nfc_vi,
        "en_words_min": min(en_word_lens) if en_word_lens else 0,
        "en_words_median": percentile(en_word_lens, 50),
        "en_words_p95": percentile(en_word_lens, 95),
        "en_words_max": max(en_word_lens) if en_word_lens else 0,
        "vi_words_median": percentile(vi_word_lens, 50),
        "vi_words_p95": percentile(vi_word_lens, 95),
        "en_gt_80_words": long_en_80,
        "glossary_total_occurrences": glossary_hits,
        "glossary_unique_terms": len(matched_terms),
        "glossary_catalog_size": len(LEGAL_GLOSSARY),
    }


def detect_leakage(
    train_en: Sequence[str],
    eval_splits: Dict[str, Sequence[str]],
) -> Dict[str, Dict[str, Any]]:
    """Đếm số câu nguồn trong val/test/legal_test bị trùng với tập train."""
    train_set = {normalize_for_dedup(s) for s in train_en if s.strip()}
    report: Dict[str, Dict[str, Any]] = {}
    for name, lines in eval_splits.items():
        n = len(lines)
        leaked = sum(1 for s in lines if normalize_for_dedup(s) in train_set)
        report[name] = {
            "leaked_count": leaked,
            "total": n,
            "leaked_pct": round((leaked / n * 100.0), 3) if n > 0 else None,
        }
    return report


def check_raw_dir(raw_dir: Path, splits: Tuple[str, ...] = ("train", "val", "test", "legal_test")) -> Dict[str, Any]:
    split_stats: Dict[str, Any] = {}
    en_by_split: Dict[str, List[str]] = {}

    for split in splits:
        en_path = raw_dir / f"{split}.en"
        vi_path = raw_dir / f"{split}.vi"
        if not en_path.exists() or not vi_path.exists():
            split_stats[split] = {"missing": True}
            continue
        en_lines = read_lines(en_path)
        vi_lines = read_lines(vi_path)
        en_by_split[split] = en_lines
        split_stats[split] = analyze_split(en_lines, vi_lines)

    leakage: Dict[str, Any] = {}
    if "train" in en_by_split:
        eval_only = {k: v for k, v in en_by_split.items() if k != "train"}
        leakage = detect_leakage(en_by_split["train"], eval_only)

    return {"raw_dir": str(raw_dir), "splits": split_stats, "leakage_vs_train": leakage}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Kiểm tra chất lượng & rò rỉ dữ liệu V2 (Tùng)")
    parser.add_argument("--raw-dir", type=str, default="data/raw")
    parser.add_argument("--json-out", type=str, default=None, help="Đường dẫn lưu báo cáo JSON (tùy chọn)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    report = check_raw_dir(Path(args.raw_dir))

    print(f"=== Báo cáo dữ liệu V2 ({report['raw_dir']}) ===")
    for split, st in report["splits"].items():
        if st.get("missing"):
            print(f"- {split}: THIẾU FILE")
            continue
        print(
            f"- {split}: n={st['n_en']}/{st['n_vi']} (aligned={st['aligned']}, "
            f"empty={st['empty_en']}/{st['empty_vi']}, non_nfc_vi={st['non_nfc_vi']}) | "
            f"EN words med={st['en_words_median']:.0f}, p95={st['en_words_p95']:.0f}, max={st['en_words_max']} "
            f"(>80w: {st['en_gt_80_words']}) | "
            f"Glossary: {st['glossary_unique_terms']}/{st['glossary_catalog_size']} terms "
            f"({st['glossary_total_occurrences']} hits)"
        )

    print("=== Kiểm tra rò rỉ (Leakage vs train) ===")
    for split, lk in report["leakage_vs_train"].items():
        print(f"- {split}: {lk['leaked_count']}/{lk['total']} ({lk['leaked_pct']}%)")

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"Đã lưu báo cáo JSON: {out_path}")


if __name__ == "__main__":
    main()
