"""
[Phụ trách: Hoàng Thị Linh Hương | Phối hợp: Doãn Duy Lợi, Hoàng Lâm Tùng]
Script benchmark thống nhất các thế hệ mô hình dịch Anh -> Việt (Luật pháp & Hành chính):
  - V2 Zero-shot : vinai/vinai-translate-en2vi-v2 (mBART 448M, max_len=1024, AGPL-3.0)
  - V2 Fine-tuned: checkpoints/vinai_v2_legal_merged/ (sau khi fine-tune LoRA & merge_and_unload)

Đo lường thực tế (ADR-MT-002 — KHÔNG dùng Val Loss, CLAUDE.md §6 — luôn kèm mẫu số n):
  - SacreBLEU (tokenize='13a'), chrF++, TER, Term Accuracy (% + matched/total), Latency (ms/câu)

Ví dụ chạy:
    python benchmark_models.py --split legal_test --max-samples 300 --v2-base vinai/vinai-translate-en2vi-v2
    python benchmark_models.py --split legal_test --v2-base vinai/vinai-translate-en2vi-v2 --v2-finetuned checkpoints/vinai_v2_legal_merged --output-md results.md
"""
import argparse
import csv
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.evaluation.legal_glossary import (
    LEGAL_GLOSSARY,
    SAMPLE_LEGAL_PAIRS,
    compute_term_accuracy,
    compute_term_accuracy_detail,
)

BLEU_TOKENIZE = "13a"


def load_benchmark_split(
    split: str,
    raw_dir: str = "data/raw",
    max_samples: int = 0,
) -> Tuple[List[str], List[str]]:
    """Nạp cặp câu (sources, references) từ tập đóng băng hoặc SAMPLE_LEGAL_PAIRS."""
    if split == "sample":
        srcs = [s for s, _ in SAMPLE_LEGAL_PAIRS]
        refs = [r for _, r in SAMPLE_LEGAL_PAIRS]
    else:
        base = Path(raw_dir)
        with open(base / f"{split}.en", "r", encoding="utf-8") as f:
            srcs = [line.strip() for line in f if line.strip()]
        with open(base / f"{split}.vi", "r", encoding="utf-8") as f:
            refs = [line.strip() for line in f if line.strip()]
        assert len(srcs) == len(refs), f"Lệch số dòng ở split={split}: {len(srcs)} vs {len(refs)}"

    if max_samples > 0:
        srcs = srcs[:max_samples]
        refs = refs[:max_samples]
    return srcs, refs


def evaluate_predictions(
    model_label: str,
    sources: List[str],
    predictions: List[str],
    references: List[str],
    total_elapsed_sec: Optional[float] = None,
) -> Dict[str, Any]:
    """Đánh giá SacreBLEU (13a), chrF++, TER, Term Accuracy (kèm mẫu số) và Latency (ms/câu)."""
    import sacrebleu

    assert len(sources) == len(predictions) == len(references), (
        f"Độ dài không khớp: src={len(sources)}, pred={len(predictions)}, ref={len(references)}"
    )
    n = len(sources)
    bleu = sacrebleu.corpus_bleu(predictions, [references], tokenize=BLEU_TOKENIZE).score
    chrf = sacrebleu.corpus_chrf(predictions, [references], word_order=2).score
    ter = sacrebleu.corpus_ter(predictions, [references]).score / 100.0
    term_acc, term_matched, term_total = compute_term_accuracy_detail(sources, predictions)
    latency_ms = (
        round((total_elapsed_sec / max(n, 1)) * 1000.0, 1)
        if total_elapsed_sec is not None
        else None
    )

    result: Dict[str, Any] = {
        "model": model_label,
        "n": n,
        "bleu": round(bleu, 2),
        "chrf++": round(chrf, 2),
        "ter": round(ter, 4),
        "term_acc_%": round(term_acc, 1) if term_acc is not None else None,
        "term_matched": term_matched,
        "term_total": term_total,
        "latency_ms": latency_ms,
    }
    print(f"[{model_label}] {result}")
    return result


def translate_with_hf_seq2seq(
    model_id: str,
    sources: List[str],
    prefix: str = "",
    max_len: int = 1024,
    batch_size: int = 8,
    num_beams: int = 4,
    fp16: bool = True,
) -> Tuple[List[str], float]:
    """
    Chạy suy luận theo batch cho VinAI Translate v2 (mBART: src_lang='en_XX', tgt_lang='vi_VN',
    forced_bos_token_id cho tiếng Việt).
    """
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    use_fp16 = fp16 and device == "cuda"
    dtype = torch.float16 if use_fp16 else torch.float32

    tokenizer = AutoTokenizer.from_pretrained(model_id, src_lang="en_XX", tgt_lang="vi_VN")
    model = AutoModelForSeq2SeqLM.from_pretrained(model_id, dtype=dtype).to(device)
    model.eval()
    vi_lang_id = tokenizer.lang_code_to_id.get("vi_VN") if hasattr(tokenizer, "lang_code_to_id") else None

    inputs = [prefix + s for s in sources]
    preds: List[str] = []
    start = time.perf_counter()
    with torch.no_grad():
        for i in range(0, len(inputs), max(batch_size, 1)):
            batch = inputs[i : i + batch_size]
            encoded = tokenizer(
                batch,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=max_len,
            ).to(device)
            gen_kwargs: Dict[str, Any] = {
                "max_new_tokens": min(max_len, 256),
                "num_beams": num_beams,
                "no_repeat_ngram_size": 3,
                "forced_bos_token_id": None,
            }
            if vi_lang_id is not None:
                gen_kwargs["decoder_start_token_id"] = vi_lang_id
            outputs = model.generate(**encoded, **gen_kwargs)
            preds.extend(tokenizer.batch_decode(outputs, skip_special_tokens=True))
    elapsed = time.perf_counter() - start
    return [p.strip() for p in preds], elapsed


def format_results_markdown(rows: List[Dict[str, Any]], split: str = "") -> str:
    """Định dạng bảng Markdown chuẩn kỷ luật số liệu (CLAUDE.md §6: kèm n, None -> N/A)."""
    header = (
        f"### Kết quả Benchmark V2 (split={split})\n\n" if split else "### Kết quả Benchmark V2\n\n"
    )
    lines = [
        "| Mô hình | n | SacreBLEU (13a) | chrF++ | TER (↓) | Term Accuracy | Latency (ms/câu) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in rows:
        if r["term_acc_%"] is None:
            term_str = "N/A (0/0)"
        else:
            term_str = f"{r['term_acc_%']:.1f}% ({r['term_matched']}/{r['term_total']})"
        lat_str = f"{r['latency_ms']:.1f}" if r["latency_ms"] is not None else "N/A"
        lines.append(
            f"| {r['model']} | {r['n']} | {r['bleu']:.2f} | {r['chrf++']:.2f} | "
            f"{r['ter']:.4f} | {term_str} | {lat_str} |"
        )
    return header + "\n".join(lines) + "\n"


def save_results_csv(rows: List[Dict[str, Any]], csv_path: str) -> None:
    if not rows:
        return
    path = Path(csv_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Benchmark V2 VinAI Translate v2 (Zero-shot vs Fine-tuned)")
    parser.add_argument("--split", type=str, default="sample", choices=["sample", "val", "test", "legal_test"])
    parser.add_argument("--raw-dir", type=str, default="data/raw")
    parser.add_argument("--max-samples", type=int, default=0, help="Giới hạn số câu (0 = toàn bộ)")
    parser.add_argument("--v2-base", type=str, default=None, help="VD: vinai/vinai-translate-en2vi-v2")
    parser.add_argument("--v2-finetuned", type=str, default=None, help="VD: checkpoints/vinai_v2_legal_merged")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--max-len", type=int, default=512)
    parser.add_argument("--num-beams", type=int, default=4)
    parser.add_argument("--no-fp16", action="store_true")
    parser.add_argument("--output-md", type=str, default=None)
    parser.add_argument("--output-csv", type=str, default=None)
    parser.add_argument("--save-preds-dir", type=str, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    srcs, refs = load_benchmark_split(args.split, raw_dir=args.raw_dir, max_samples=args.max_samples)
    print(f"[Benchmark] Đã nạp split={args.split} (n={len(srcs)} câu).")

    targets: List[Tuple[str, str]] = []
    if args.v2_base:
        targets.append(("V2 VinAI-v2 (Zero-shot)", args.v2_base))
    if args.v2_finetuned:
        targets.append(("V2 VinAI-v2 (Fine-tuned)", args.v2_finetuned))

    if not targets:
        acc, matched, total = compute_term_accuracy_detail(srcs, refs)
        acc_str = f"{acc:.1f}% ({matched}/{total})" if acc is not None else "N/A (0/0)"
        print(f"Kiểm tra nhanh trên câu tham chiếu: Term Accuracy = {acc_str}")
        print("Truyền --v2-base và/hoặc --v2-finetuned để chạy benchmark thực tế trên GPU.")
        return

    rows: List[Dict[str, Any]] = []
    preds_dir = Path(args.save_preds_dir) if args.save_preds_dir else None
    if preds_dir:
        preds_dir.mkdir(parents=True, exist_ok=True)

    for label, model_path in targets:
        preds, dt = translate_with_hf_seq2seq(
            model_path,
            srcs,
            max_len=args.max_len,
            batch_size=args.batch_size,
            num_beams=args.num_beams,
            fp16=not args.no_fp16,
        )
        rows.append(evaluate_predictions(label, srcs, preds, refs, dt))
        if preds_dir:
            slug = label.lower().replace(" ", "_").replace("(", "").replace(")", "").replace("/", "_")
            with open(preds_dir / f"{args.split}_{slug}.vi", "w", encoding="utf-8") as f:
                f.write("\n".join(preds) + "\n")

    md_table = format_results_markdown(rows, split=args.split)
    print("\n" + md_table)
    if args.output_md:
        out_md = Path(args.output_md)
        out_md.parent.mkdir(parents=True, exist_ok=True)
        out_md.write_text(md_table, encoding="utf-8")
    if args.output_csv:
        save_results_csv(rows, args.output_csv)


if __name__ == "__main__":
    main()
