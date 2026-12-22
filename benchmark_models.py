"""
Script khung so sánh các thế hệ mô hình dịch Anh -> Việt (Luật pháp & Hành chính):
  - V0 / V1: Transformer from Scratch (của nhóm Tùng - Lợi - Hương)
  - V2:      vinai/vinai-translate-en2vi-v2 (448M, max_len=1024, AGPL-3.0)
  - V3:      TranslateGemma 4B/12B (chạy local qua Ollama hoặc Hugging Face)

Đo lường thực tế (KHÔNG dùng Val Loss):
  - SacreBLEU, chrF++, Term Accuracy (% chuẩn thuật ngữ pháp lý), Latency (ms/câu)
  - Gợi ý nâng cao: cài `unbabel-comet` để tính thêm COMET / xCOMET.
"""
import time
from typing import Dict, List, Tuple

# Bộ câu mẫu Luật pháp & Hành chính để chạy thử nhanh
SAMPLE_LEGAL_PAIRS: List[Tuple[str, str]] = [
    (
        "The enterprise shall submit the annual report to the Competent State Authority.",
        "Doanh nghiệp phải nộp báo cáo thường niên cho Cơ quan nhà nước có thẩm quyền.",
    ),
    (
        "Neither party shall be liable in the event of force majeure.",
        "Không bên nào phải chịu trách nhiệm pháp lý trong trường hợp xảy ra sự kiện bất khả kháng.",
    ),
    (
        "Pursuant to the Law on Investment, the Government hereby promulgates this Decree.",
        "Căn cứ Luật Đầu tư, Chính phủ ban hành Nghị định này.",
    ),
    (
        "This Circular shall take effect from January 1, 2027.",
        "Thông tư này có hiệu lực thi hành kể từ ngày 01 tháng 01 năm 2027.",
    ),
]

# Từ điển thuật ngữ bắt buộc (Glossary) dùng để chấm Term Accuracy
LEGAL_GLOSSARY: Dict[str, List[str]] = {
    "shall": ["phải", "có nghĩa vụ", "có hiệu lực"],
    "force majeure": ["bất khả kháng"],
    "decree": ["nghị định"],
    "circular": ["thông tư"],
    "competent state authority": ["cơ quan nhà nước có thẩm quyền"],
    "pursuant to": ["căn cứ"],
}


def compute_term_accuracy(sources: List[str], predictions: List[str]) -> float:
    """Tính tỷ lệ (%) thuật ngữ pháp lý xuất hiện trong câu nguồn được dịch đúng ở câu đích."""
    total, matched = 0, 0
    for src, pred in zip(sources, predictions):
        s_low, p_low = src.lower(), pred.lower()
        for en_term, vi_options in LEGAL_GLOSSARY.items():
            if en_term in s_low:
                total += 1
                if any(opt in p_low for opt in vi_options):
                    matched += 1
    return (matched / total * 100.0) if total > 0 else 0.0


def evaluate_predictions(
    model_label: str,
    sources: List[str],
    predictions: List[str],
    references: List[str],
    total_elapsed_sec: float,
) -> Dict[str, float]:
    """Đánh giá SacreBLEU, chrF++, Term Accuracy và Latency (ms/câu)."""
    import sacrebleu

    bleu = sacrebleu.corpus_bleu(predictions, [references]).score
    chrf = sacrebleu.corpus_chrf(predictions, [references], word_order=2).score
    term_acc = compute_term_accuracy(sources, predictions)
    latency_ms = (total_elapsed_sec / max(len(sources), 1)) * 1000.0

    result = {
        "bleu": round(bleu, 2),
        "chrf++": round(chrf, 2),
        "term_acc_%": round(term_acc, 1),
        "latency_ms": round(latency_ms, 1),
    }
    print(f"[{model_label}] {result}")
    return result


def translate_with_hf_seq2seq(model_id: str, sources: List[str], prefix: str = "", max_len: int = 1024) -> Tuple[List[str], float]:
    """
    Mẫu chạy suy luận cho VinAI Translate v2 (`prefix=''`, `max_len=1024`).
    Yêu cầu: pip install transformers sentencepiece torch
    """
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_id).to(device)
    model.eval()

    inputs = [prefix + s for s in sources]
    start = time.perf_counter()
    with torch.no_grad():
        encoded = tokenizer(inputs, return_tensors="pt", padding=True, truncation=True, max_length=max_len).to(device)
        outputs = model.generate(**encoded, max_length=max_len, num_beams=4, no_repeat_ngram_size=3)
    elapsed = time.perf_counter() - start
    preds = tokenizer.batch_decode(outputs, skip_special_tokens=True)
    return preds, elapsed


if __name__ == "__main__":
    srcs = [s for s, _ in SAMPLE_LEGAL_PAIRS]
    refs = [r for _, r in SAMPLE_LEGAL_PAIRS]
    print(f"Đã nạp {len(srcs)} câu mẫu Luật pháp & Hành chính.")
    print("Ví dụ chấm Term Accuracy trên bản dịch chuẩn:", f"{compute_term_accuracy(srcs, refs):.1f}%")
    print("\nGợi ý chạy thực tế khi đã cài `transformers` và GPU:")
    print('  preds, dt = translate_with_hf_seq2seq("vinai/vinai-translate-en2vi-v2", srcs, prefix="", max_len=1024)')
    print('  evaluate_predictions("V2 VinAI-v2", srcs, preds, refs, dt)')
