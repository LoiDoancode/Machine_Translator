"""
Script tải trực tiếp (streaming) bộ dữ liệu MỚI & CHUYÊN NGÀNH LUẬT/HÀNH CHÍNH
từ Hugging Face (`KietReal/Vietnamese-English-translation` — 6.46M cặp gồm PhoMT,
MTet và văn bản luật) mà KHÔNG cần tải toàn bộ nhiều GB về máy.

Tự động:
  - Chuẩn hóa Unicode NFC (quan trọng cho dấu thanh tiếng Việt)
  - Giải mã HTML, gom khoảng trắng, lọc trùng lặp (dedup)
  - Lọc độ dài & tỷ lệ ký tự EN/VI bất thường ([0.4, 2.5])
  - Lưu 6 file chuẩn vào `data/raw/`:
      train.en / train.vi   (mặc định 150,000 cặp — chạy kịp tiến độ 5 ngày)
      val.en   / val.vi     (mặc định 2,000 cặp)
      test.en  / test.vi    (mặc định 2,000 cặp)
  - Ngoài ra tách riêng `data/raw/legal_test.en/.vi` gồm các câu chứa thuật ngữ
    Luật pháp & Hành chính để chấm Term Accuracy!

Cách chạy:
    python scripts/download_legal_phomt.py
    # Hoặc tùy chỉnh số lượng:
    python scripts/download_legal_phomt.py --train-size 200000 --val-size 2000 --test-size 2000

Yêu cầu:
    pip install datasets
"""
import argparse
import html
import re
import sys
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

DATASET_ID = "KietReal/Vietnamese-English-translation"

# Từ khóa nhận diện câu Luật pháp & Hành chính Nhà nước (dùng để gom tập legal_test)
LEGAL_KEYWORDS = (
    "decree", "circular", "article ", "clause ", "pursuant to", "notwithstanding",
    "shall ", "force majeure", "competent state authority", "competent authority",
    "law on ", "regulation", "government", "ministry of", "prime minister",
    "liable", "liability", "compliance", "working days", "effective from",
    "take effect", "ordinance", "resolution", "statute", "provision",
)


def clean_text(text: str) -> str:
    """Chuẩn hóa Unicode NFC, giải mã HTML và gom khoảng trắng."""
    text = html.unescape(str(text))
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def is_valid_pair(en: str, vi: str, min_words: int = 3, max_words: int = 120) -> bool:
    """Lọc cặp câu rỗng, quá ngắn/quá dài hoặc căn gióng sai (tỷ lệ độ dài lệch)."""
    if not en or not vi:
        return False
    en_words = len(en.split())
    vi_words = len(vi.split())
    if en_words < min_words or vi_words < min_words:
        return False
    if en_words > max_words or vi_words > max_words:
        return False
    ratio = len(en) / max(len(vi), 1)
    if ratio < 0.4 or ratio > 2.5:
        return False
    return True


def is_legal_sentence(en: str) -> bool:
    en_low = en.lower()
    return any(kw in en_low for kw in LEGAL_KEYWORDS)


def extract_pair(item: Dict) -> Tuple[Optional[str], Optional[str]]:
    """Tự động nhận diện tên cột (English/Vietnamese hoặc en/vi hoặc translation dict)."""
    if "English" in item and "Vietnamese" in item:
        return item["English"], item["Vietnamese"]
    if "english" in item and "vietnamese" in item:
        return item["english"], item["vietnamese"]
    if "en" in item and "vi" in item:
        return item["en"], item["vi"]
    if "translation" in item and isinstance(item["translation"], dict):
        tr = item["translation"]
        return tr.get("en"), tr.get("vi")
    return None, None


def collect_split(
    ds_stream,
    target_size: int,
    seen_en: Set[str],
    legal_bucket: Optional[List[Tuple[str, str]]] = None,
    max_legal_bucket: int = 500,
) -> List[Tuple[str, str]]:
    """Đọc streaming từ Hugging Face cho tới khi đủ `target_size` cặp sạch."""
    pairs: List[Tuple[str, str]] = []
    for item in ds_stream:
        raw_en, raw_vi = extract_pair(item)
        if raw_en is None or raw_vi is None:
            continue
        en = clean_text(raw_en)
        vi = clean_text(raw_vi)
        if not is_valid_pair(en, vi):
            continue
        key = en.lower()
        if key in seen_en:
            continue
        seen_en.add(key)

        if legal_bucket is not None and len(legal_bucket) < max_legal_bucket and is_legal_sentence(en):
            legal_bucket.append((en, vi))
            continue

        pairs.append((en, vi))
        if len(pairs) >= target_size:
            break
    return pairs


def save_pairs(pairs: List[Tuple[str, str]], out_dir: Path, prefix: str) -> None:
    en_path = out_dir / f"{prefix}.en"
    vi_path = out_dir / f"{prefix}.vi"
    with (
        open(en_path, "w", encoding="utf-8") as f_en,
        open(vi_path, "w", encoding="utf-8") as f_vi,
    ):
        for en, vi in pairs:
            f_en.write(en + "\n")
            f_vi.write(vi + "\n")
    print(f"  - {prefix:10s}: {len(pairs):>7,} cặp câu -> {en_path.name}, {vi_path.name}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Tải subset mới (PhoMT + MTet + Luật) dạng streaming.")
    parser.add_argument("--dataset", default=DATASET_ID, help="Hugging Face dataset ID")
    parser.add_argument("--train-size", type=int, default=150000, help="Số cặp câu train")
    parser.add_argument("--val-size", type=int, default=2000, help="Số cặp câu validation")
    parser.add_argument("--test-size", type=int, default=2000, help="Số cặp câu test")
    parser.add_argument("--legal-test-size", type=int, default=300, help="Số cặp câu test riêng cho Luật/Hành chính")
    parser.add_argument("--output-dir", default="data/raw", help="Thư mục lưu file")
    args = parser.parse_args()

    try:
        from datasets import load_dataset
    except ImportError:
        print("[LỖI] Chưa cài thư viện `datasets`.")
        print("Hãy chạy: pip install datasets  (hoặc pip install -r requirements.txt)")
        sys.exit(1)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    seen_en: Set[str] = set()
    legal_test: List[Tuple[str, str]] = []

    print(f"Đang mở luồng streaming từ: {args.dataset}")
    print("(Chỉ tải đúng số câu cần dùng, không tải hết 6.46M dòng về ổ cứng)\n")

    test_stream = load_dataset(args.dataset, split="test", streaming=True)
    test_pairs = collect_split(
        test_stream,
        target_size=args.test_size,
        seen_en=seen_en,
        legal_bucket=legal_test,
        max_legal_bucket=args.legal_test_size,
    )

    val_stream = load_dataset(args.dataset, split="validation", streaming=True)
    val_pairs = collect_split(
        val_stream,
        target_size=args.val_size,
        seen_en=seen_en,
        legal_bucket=legal_test,
        max_legal_bucket=args.legal_test_size,
    )

    train_stream = load_dataset(args.dataset, split="train", streaming=True)
    train_pairs = collect_split(
        train_stream,
        target_size=args.train_size,
        seen_en=seen_en,
        legal_bucket=legal_test,
        max_legal_bucket=args.legal_test_size,
    )

    print("Đang lưu dữ liệu đã làm sạch (Unicode NFC + lọc trùng + lọc tỷ lệ độ dài):")
    save_pairs(train_pairs, out_dir, "train")
    save_pairs(val_pairs, out_dir, "val")
    save_pairs(test_pairs, out_dir, "test")
    if legal_test:
        save_pairs(legal_test, out_dir, "legal_test")

    print(f"\n[HOÀN TẤT] Dữ liệu mới đã sẵn sàng tại: {out_dir.resolve()}")


if __name__ == "__main__":
    main()
