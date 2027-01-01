"""
[Phụ trách: Hoàng Lâm Tùng / Doãn Duy Lợi]
Lọc tập dữ liệu chuyên ngành Luật pháp & Hành chính sạch (Domain-focused SFT) từ `data/raw/`
phục vụ đợt fine-tune V2.1 (`vinai/vinai-translate-en2vi-v2`).

Nguyên tắc chống rò rỉ:
- CHỈ lọc từ `train.{en,vi}` và `val.{en,vi}`.
- Kiểm tra chéo đảm bảo 0 câu trùng với `legal_test.en` và `test.en`.

Ví dụ chạy:
    python scripts/filter_legal_sft.py --raw-dir data/raw --out-dir data/processed/legal_sft --min-term-hits 1
"""
import argparse
from pathlib import Path
from typing import List, Set, Tuple

from src.evaluation.legal_glossary import LEGAL_GLOSSARY, _contains_term


def _norm(text: str) -> str:
    return " ".join(text.strip().lower().split())


def count_legal_hits(en_text: str) -> int:
    """Đếm số thuật ngữ khác nhau trong LEGAL_GLOSSARY xuất hiện ở câu tiếng Anh."""
    s_low = en_text.lower()
    return sum(1 for term in LEGAL_GLOSSARY if _contains_term(s_low, term.lower()))


def filter_parallel_legal(
    en_lines: List[str],
    vi_lines: List[str],
    min_term_hits: int = 1,
    min_words: int = 5,
    max_words: int = 200,
    forbidden_en: Set[str] | None = None,
) -> Tuple[List[str], List[str]]:
    """Lọc cặp câu pháp lý sạch, khử trùng lặp và loại mọi câu nằm trong `forbidden_en`."""
    assert len(en_lines) == len(vi_lines), f"Lệch số dòng: {len(en_lines)} vs {len(vi_lines)}"
    seen: Set[str] = set()
    out_en: List[str] = []
    out_vi: List[str] = []
    blocked = forbidden_en or set()

    for en, vi in zip(en_lines, vi_lines):
        en_s = en.strip()
        vi_s = vi.strip()
        if not en_s or not vi_s:
            continue
        key = _norm(en_s)
        if key in blocked or key in seen:
            continue
        w = len(en_s.split())
        if not (min_words <= w <= max_words):
            continue
        if count_legal_hits(en_s) < min_term_hits:
            continue
        seen.add(key)
        out_en.append(en_s)
        out_vi.append(vi_s)

    return out_en, out_vi


def _read_lines(path: Path) -> List[str]:
    with open(path, "r", encoding="utf-8") as f:
        return [line.rstrip("\r\n") for line in f]


def _write_lines(path: Path, lines: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for line in lines:
            f.write(line + "\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lọc tập dữ liệu Luật/Hành chính cho V2.1 Fine-tune")
    parser.add_argument("--raw-dir", type=str, default="data/raw")
    parser.add_argument("--out-dir", type=str, default="data/processed/legal_sft")
    parser.add_argument("--min-term-hits", type=int, default=1, help="Số thuật ngữ pháp lý tối thiểu mỗi câu")
    parser.add_argument("--min-words", type=int, default=5)
    parser.add_argument("--max-words", type=int, default=200)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    raw_dir = Path(args.raw_dir)
    out_dir = Path(args.out_dir)

    forbidden: Set[str] = set()
    for eval_name in ("test.en", "legal_test.en"):
        p = raw_dir / eval_name
        if p.exists():
            forbidden.update(_norm(s) for s in _read_lines(p) if s.strip())

    train_en, train_vi = filter_parallel_legal(
        _read_lines(raw_dir / "train.en"),
        _read_lines(raw_dir / "train.vi"),
        min_term_hits=args.min_term_hits,
        min_words=args.min_words,
        max_words=args.max_words,
        forbidden_en=forbidden,
    )
    val_en, val_vi = filter_parallel_legal(
        _read_lines(raw_dir / "val.en"),
        _read_lines(raw_dir / "val.vi"),
        min_term_hits=args.min_term_hits,
        min_words=args.min_words,
        max_words=args.max_words,
        forbidden_en=forbidden,
    )

    _write_lines(out_dir / "train_legal.en", train_en)
    _write_lines(out_dir / "train_legal.vi", train_vi)
    _write_lines(out_dir / "val_legal.en", val_en)
    _write_lines(out_dir / "val_legal.vi", val_vi)

    print(
        f"[Legal SFT Filter] min_term_hits={args.min_term_hits} -> "
        f"train_legal={len(train_en)} cặp | val_legal={len(val_en)} cặp | "
        f"lưu tại {out_dir}"
    )


if __name__ == "__main__":
    main()
