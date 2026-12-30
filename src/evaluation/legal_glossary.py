"""
[Phụ trách: Hoàng Lâm Tùng (dữ liệu & thuật ngữ) | Dùng chung cho benchmark_models.py & app/demo.py]
Nguồn sự thật duy nhất (SSOT) cho bộ từ điển thuật ngữ Luật pháp & Hành chính Anh -> Việt
(GLOSS-MT-007: Term Accuracy) và bộ câu mẫu kiểm thử nhanh.
"""
import re
from typing import Dict, List, Optional, Tuple

# Bộ câu mẫu Luật pháp & Văn bản Hành chính Nhà nước để test nhanh / demo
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
    (
        "Any amendment or supplement to this contract shall be made in writing and signed by the legal representatives of both parties.",
        "Mọi sửa đổi, bổ sung đối với hợp đồng này phải được lập thành văn bản và có chữ ký của người đại diện theo pháp luật của hai bên.",
    ),
    (
        "In case of any dispute arising out of this Agreement, the parties shall first resolve it through negotiation before submitting it to commercial arbitration.",
        "Trong trường hợp phát sinh tranh chấp từ Thỏa thuận này, các bên trước hết phải giải quyết thông qua thương lượng trước khi đưa ra trọng tài thương mại.",
    ),
]

# Từ điển thuật ngữ pháp lý & hành chính chuẩn (28 mục) phục vụ chấm Term Accuracy (GLOSS-MT-007)
LEGAL_GLOSSARY: Dict[str, List[str]] = {
    "shall": ["phải", "có nghĩa vụ", "có trách nhiệm", "có hiệu lực", "sẽ"],
    "force majeure": ["bất khả kháng"],
    "decree": ["nghị định"],
    "circular": ["thông tư"],
    "competent state authority": ["cơ quan nhà nước có thẩm quyền"],
    "pursuant to": ["căn cứ", "theo quy định"],
    "promulgate": ["ban hành"],
    "take effect": ["có hiệu lực"],
    "liable": ["chịu trách nhiệm"],
    "liability": ["trách nhiệm pháp lý", "trách nhiệm"],
    "enterprise": ["doanh nghiệp"],
    "legal representative": ["người đại diện theo pháp luật", "đại diện theo pháp luật"],
    "amendment": ["sửa đổi"],
    "supplement": ["bổ sung"],
    "dispute": ["tranh chấp"],
    "arbitration": ["trọng tài"],
    "jurisdiction": ["thẩm quyền", "quyền tài phán"],
    "resolution": ["nghị quyết"],
    "ordinance": ["pháp lệnh"],
    "article": ["điều"],
    "clause": ["khoản", "điều khoản"],
    "regulation": ["quy định"],
    "compliance": ["tuân thủ"],
    "violation": ["vi phạm"],
    "penalty": ["xử phạt", "hình phạt", "phạt"],
    "administrative": ["hành chính"],
    "contract": ["hợp đồng"],
    "agreement": ["thỏa thuận", "hiệp định"],
}


def _contains_term(text_lower: str, term_lower: str) -> bool:
    """Kiểm tra khớp theo ranh giới từ để tránh khớp nhầm chuỗi con (vd 'article' trong 'particles')."""
    pattern = r"(?<!\w)" + re.escape(term_lower) + r"(?!\w)"
    return re.search(pattern, text_lower) is not None


def match_legal_terms(
    source: str,
    prediction: str,
    glossary: Optional[Dict[str, List[str]]] = None,
) -> List[Dict[str, object]]:
    """
    Trả về danh sách các thuật ngữ pháp lý xuất hiện trong câu nguồn `source`
    kèm kết quả đối chiếu với câu dịch `prediction`.
    """
    active_glossary = glossary if glossary is not None else LEGAL_GLOSSARY
    s_low = source.lower()
    p_low = prediction.lower()

    results: List[Dict[str, object]] = []
    for en_term, vi_options in active_glossary.items():
        if _contains_term(s_low, en_term.lower()):
            matched_opt = next((opt for opt in vi_options if opt.lower() in p_low), None)
            results.append(
                {
                    "en_term": en_term,
                    "expected_vi": vi_options,
                    "matched": matched_opt is not None,
                    "matched_vi": matched_opt,
                }
            )
    return results


def compute_term_accuracy_detail(
    sources: List[str],
    predictions: List[str],
    glossary: Optional[Dict[str, List[str]]] = None,
) -> Tuple[Optional[float], int, int]:
    """
    Tính tỷ lệ (%) thuật ngữ pháp lý dịch đúng kèm tử số/mẫu số (CLAUDE.md §6.1-6.2).
    Trả về (accuracy_pct_hoặc_None, matched, total). Khi total == 0 trả về (None, 0, 0).
    """
    assert len(sources) == len(predictions), (
        f"sources ({len(sources)}) và predictions ({len(predictions)}) phải cùng độ dài"
    )
    total = 0
    matched = 0
    for src, pred in zip(sources, predictions):
        for item in match_legal_terms(src, pred, glossary=glossary):
            total += 1
            if item["matched"]:
                matched += 1
    if total == 0:
        return None, 0, 0
    return (matched / total) * 100.0, matched, total


def compute_term_accuracy(
    sources: List[str],
    predictions: List[str],
    glossary: Optional[Dict[str, List[str]]] = None,
) -> Optional[float]:
    """Wrapper gọn trả về tỷ lệ % (float) hoặc None nếu không có thuật ngữ nào xuất hiện."""
    acc, _, _ = compute_term_accuracy_detail(sources, predictions, glossary=glossary)
    return acc
