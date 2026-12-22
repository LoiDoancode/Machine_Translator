"""
Script tải và làm sạch cơ bản bộ dữ liệu IWSLT 2015 English - Vietnamese
vào thư mục `data/raw/` (train.en/.vi, val.en/.vi, test.en/.vi).

Cách chạy:
    python scripts/download_iwslt15.py

Yêu cầu:
    pip install datasets
"""
import html
import re
import sys
import unicodedata
from pathlib import Path


def clean_sentence(text: str) -> str:
    """Chuẩn hóa Unicode NFC (rất quan trọng cho tiếng Việt), giải mã HTML và gom khoảng trắng."""
    text = html.unescape(text)
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def download_iwslt15(output_dir: str = "data/raw") -> None:
    try:
        from datasets import load_dataset
    except ImportError:
        print("[LỖI] Chưa cài thư viện `datasets`.")
        print("Hãy chạy: pip install datasets  (hoặc pip install -r requirements.txt)")
        sys.exit(1)

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    print("Đang tải IWSLT 2015 En-Vi từ Hugging Face (IWSLT/mt_eng_vietnamese)...")
    try:
        ds = load_dataset("IWSLT/mt_eng_vietnamese", "iwslt2015-en-vi")
    except Exception:
        # Fallback cho một số phiên bản datasets cũ hơn cần trust_remote_code
        ds = load_dataset("IWSLT/mt_eng_vietnamese", "iwslt2015-en-vi", trust_remote_code=True)

    split_map = {
        "train": "train",
        "validation": "val",
        "test": "test",
    }

    print("\nĐang chuẩn hóa (Unicode NFC + giải mã HTML) và lưu file...")
    for hf_split, file_prefix in split_map.items():
        if hf_split not in ds:
            continue
        en_file = out_path / f"{file_prefix}.en"
        vi_file = out_path / f"{file_prefix}.vi"

        kept = 0
        skipped = 0
        with (
            open(en_file, "w", encoding="utf-8") as f_en,
            open(vi_file, "w", encoding="utf-8") as f_vi,
        ):
            for item in ds[hf_split]:
                tr = item["translation"]
                en_text = clean_sentence(tr.get("en", ""))
                vi_text = clean_sentence(tr.get("vi", ""))
                if not en_text or not vi_text:
                    skipped += 1
                    continue
                f_en.write(en_text + "\n")
                f_vi.write(vi_text + "\n")
                kept += 1

        print(f"  - {file_prefix:5s}: {kept:>7,} cặp câu đã lưu  (bỏ qua {skipped} dòng rỗng) -> {en_file.name}, {vi_file.name}")

    print(f"\n[HOÀN TẤT] Dữ liệu đã sẵn sàng tại: {out_path.resolve()}")


if __name__ == "__main__":
    download_iwslt15()
