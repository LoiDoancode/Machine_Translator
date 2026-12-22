"""
Layer A pure-CPU unit tests for `scripts/download_legal_phomt.py`.
No network access, no Hugging Face download, fully deterministic.
"""
from scripts.download_legal_phomt import (
    clean_text,
    collect_split,
    extract_pair,
    is_legal_sentence,
    is_valid_pair,
)


def test_clean_text_nfc_and_html():
    # Decomposed 'ệ' (e + combining marks) should normalize to NFC
    raw = "Nghị đi\u0323nh &amp; Thông tư\n\tso\u0301 12/2026"
    cleaned = clean_text(raw)
    assert "&amp;" not in cleaned
    assert "&" in cleaned
    assert "\n" not in cleaned
    assert "\t" not in cleaned


def test_is_valid_pair_filters_bad_alignments():
    assert is_valid_pair("The enterprise shall comply.", "Doanh nghiệp phải tuân thủ.")
    assert not is_valid_pair("", "Doanh nghiệp phải tuân thủ.")
    assert not is_valid_pair("Too short", "Quá ngắn")
    # Extreme EN/VI length mismatch (alignment error)
    assert not is_valid_pair(
        "The party shall submit all required annual financial reports to the authority.",
        "Nộp ngay lập tức.",
    )


def test_is_legal_sentence_detection():
    assert is_legal_sentence("Pursuant to Decree No. 12, the party shall comply.")
    assert not is_legal_sentence("I love drinking iced coffee on sunny mornings.")


def test_extract_pair_supports_multiple_schemas():
    assert extract_pair({"English": "Hi", "Vietnamese": "Chào"}) == ("Hi", "Chào")
    assert extract_pair({"en": "Hi", "vi": "Chào"}) == ("Hi", "Chào")
    assert extract_pair({"translation": {"en": "Hi", "vi": "Chào"}}) == ("Hi", "Chào")
    assert extract_pair({"foo": "bar"}) == (None, None)


def test_collect_split_deduplicates_and_separates_legal_test():
    fake_stream = [
        {"English": "I enjoy learning machine translation today.", "Vietnamese": "Tôi thích học dịch máy hôm nay."},
        {"English": "I enjoy learning machine translation today.", "Vietnamese": "Bản trùng lặp."},
        {"English": "Pursuant to this Decree, the enterprise shall comply.", "Vietnamese": "Căn cứ Nghị định này, doanh nghiệp phải tuân thủ."},
        {"English": "Weather in Hanoi is quite pleasant.", "Vietnamese": "Thời tiết ở Hà Nội khá dễ chịu."},
    ]
    seen = set()
    legal_bucket = []
    general = collect_split(
        fake_stream,
        target_size=10,
        seen_en=seen,
        legal_bucket=legal_bucket,
        max_legal_bucket=5,
    )
    assert len(general) == 2
    assert len(legal_bucket) == 1
    assert "Decree" in legal_bucket[0][0]
