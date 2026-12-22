"""
[Phụ trách: Hoàng Thị Linh Hương]
Tính điểm SacreBLEU, chrF, TER trên tập kiểm thử (IWSLT tst2013).
"""
from typing import Dict, List


def compute_metrics(predictions: List[str], references: List[str]) -> Dict[str, float]:
    """
    Trả về dict gồm: {"bleu": ..., "chrf": ..., "ter": ...}
    Gợi ý: dùng sacrebleu.corpus_bleu(predictions, [references])
    """
    raise NotImplementedError
