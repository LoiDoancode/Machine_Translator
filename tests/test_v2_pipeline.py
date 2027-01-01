"""
Bộ Unit Tests Tầng A (thuần CPU, không tải model HF) cho toàn bộ pipeline V2 VinAI Translate v2:
  - Hoàng Lâm Tùng : src/evaluation/legal_glossary.py & scripts/check_v2_data.py
  - Doãn Duy Lợi   : scripts/finetune_vinai_v2.py (load_pairs, resolve_resume_checkpoint, build_compute_metrics)
  - Hoàng Thị Linh Hương: benchmark_models.py & app/demo.py (format_glossary_report)
"""
import unicodedata

import numpy as np

from app.demo import format_glossary_report
from benchmark_models import evaluate_predictions, format_results_markdown
from scripts.check_v2_data import analyze_split, detect_leakage
from scripts.finetune_vinai_v2 import (
    build_compute_metrics,
    load_pairs,
    resolve_resume_checkpoint,
)
from src.evaluation.legal_glossary import (
    LEGAL_GLOSSARY,
    SAMPLE_LEGAL_PAIRS,
    compute_term_accuracy_detail,
    match_legal_terms,
)


def test_legal_glossary_and_term_accuracy_detail():
    assert len(LEGAL_GLOSSARY) >= 25
    srcs = [s for s, _ in SAMPLE_LEGAL_PAIRS]
    refs = [r for _, r in SAMPLE_LEGAL_PAIRS]

    acc, matched, total = compute_term_accuracy_detail(srcs, refs)
    assert total > 0
    assert matched == total
    assert acc == 100.0

    # Không có thuật ngữ nào -> phải trả None, KHÔNG trả 0.0 (CLAUDE.md §6.2)
    acc_none, m0, t0 = compute_term_accuracy_detail(["Hello world."], ["Xin chào thế giới."])
    assert acc_none is None and m0 == 0 and t0 == 0

    # Ranh giới từ: 'particles' không được khớp nhầm thuật ngữ 'article'
    hits = match_legal_terms("Tiny particles float in air.", "Các hạt nhỏ bay trong không khí.")
    assert hits == []


def test_check_v2_data_detects_leakage_and_non_nfc():
    nfd_vi = unicodedata.normalize("NFD", "Nghị định này có hiệu lực.")
    en_lines = [
        "This Decree shall take effect.",
        "The enterprise shall comply with this regulation.",
    ]
    vi_lines = [nfd_vi, "Doanh nghiệp phải tuân thủ quy định này."]

    stats = analyze_split(en_lines, vi_lines)
    assert stats["aligned"] is True
    assert stats["non_nfc_vi"] == 1
    assert stats["glossary_total_occurrences"] >= 3

    leak = detect_leakage(
        train_en=["This Decree shall take effect.", "Unrelated sentence."],
        eval_splits={"legal_test": ["  this decree SHALL take effect. ", "Brand new legal clause."]},
    )
    assert leak["legal_test"]["leaked_count"] == 1
    assert leak["legal_test"]["total"] == 2
    assert leak["legal_test"]["leaked_pct"] == 50.0


def test_finetune_v2_helpers_and_compute_metrics(tmp_path):
    # 1. Test load_pairs + max_samples
    en_f = tmp_path / "train.en"
    vi_f = tmp_path / "train.vi"
    en_f.write_text("Line one.\nLine two.\nLine three.\n", encoding="utf-8")
    vi_f.write_text("Dòng một.\nDòng hai.\nDòng ba.\n", encoding="utf-8")
    pairs = load_pairs(str(en_f), str(vi_f), max_samples=2)
    assert len(pairs["en"]) == 2 and len(pairs["vi"]) == 2

    # 2. Test resolve_resume_checkpoint('auto')
    (tmp_path / "checkpoint-100").mkdir()
    (tmp_path / "checkpoint-500").mkdir()
    resolved = resolve_resume_checkpoint("auto", str(tmp_path))
    assert resolved is not None and resolved.endswith("checkpoint-500")

    # 3. Test build_compute_metrics xử lý -100 an toàn
    class FakeTokenizer:
        pad_token_id = 0
        vocab = {0: "", 1: "Chính phủ", 2: "ban hành", 3: "Nghị định"}

        def batch_decode(self, seqs, skip_special_tokens=True):
            out = []
            for seq in seqs:
                words = [self.vocab.get(int(t), "") for t in seq if int(t) != self.pad_token_id]
                out.append(" ".join(w for w in words if w))
            return out

    fn = build_compute_metrics(FakeTokenizer())
    preds = np.array([[1, 2, 3]])
    labels = np.array([[1, 2, 3, -100]])
    res = fn((preds, labels))
    assert res["bleu"] == 100.0
    assert res["chrf"] == 100.0


def test_benchmark_evaluate_and_markdown_formatting():
    srcs = ["Hello world."]
    refs = ["Xin chào thế giới."]
    preds = ["Xin chào thế giới."]

    row = evaluate_predictions("V2 Dummy", srcs, preds, refs, total_elapsed_sec=0.25)
    assert row["n"] == 1
    assert row["bleu"] == 100.0
    assert row["term_acc_%"] is None  # Không có thuật ngữ pháp lý -> None
    assert row["latency_ms"] == 250.0

    md = format_results_markdown([row], split="sample")
    assert "N/A (0/0)" in md
    assert "| V2 Dummy | 1 |" in md


def test_demo_format_glossary_report():
    src = "Pursuant to the Law on Investment, the Government hereby promulgates this Decree."
    pred = "Căn cứ Luật Đầu tư, Chính phủ ban hành Nghị định này."
    md = format_glossary_report(src, pred)
    assert "Thuật ngữ pháp lý khớp:" in md
    assert "`decree`" in md
    assert "Khớp (`nghị định`)" in md


def test_filter_legal_sft_blocks_eval_leakage():
    from scripts.filter_legal_sft import filter_parallel_legal

    en_in = [
        "This Decree shall take effect from January 1, 2027.",
        "I like eating pho in the morning with friends.",
        "Pursuant to the Law on Investment, the Government promulgates this Decree.",
    ]
    vi_in = [
        "Nghị định này có hiệu lực từ ngày 1/1/2027.",
        "Tôi thích ăn phở buổi sáng cùng bạn bè.",
        "Căn cứ Luật Đầu tư, Chính phủ ban hành Nghị định này.",
    ]
    blocked = {"this decree shall take effect from january 1, 2027."}
    out_en, out_vi = filter_parallel_legal(en_in, vi_in, min_term_hits=1, forbidden_en=blocked)
    assert len(out_en) == 1
    assert len(out_vi) == 1
    assert "Pursuant to" in out_en[0]
