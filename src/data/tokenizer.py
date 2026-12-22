"""
[Phụ trách: Hoàng Lâm Tùng]
Huấn luyện và nạp bộ tách từ Subword (SentencePiece / BPE) cho tiếng Anh & tiếng Việt.
"""
from typing import List


class SubwordTokenizer:
    def __init__(self, model_path: str | None = None):
        self.model_path = model_path
        self.sp = None  # TODO: nạp sentencepiece.SentencePieceProcessor()

    @staticmethod
    def train(input_files: List[str], model_prefix: str, vocab_size: int = 16000) -> None:
        """Huấn luyện mô hình SentencePiece trên dữ liệu train."""
        # TODO: dùng sentencepiece.SentencePieceTrainer.train(...)
        # Lưu ý gán đúng pad_id=0, unk_id=1, bos_id=2, eos_id=3 theo configs/transformer_base.yaml
        raise NotImplementedError

    def encode(self, text: str, add_bos: bool = True, add_eos: bool = True) -> List[int]:
        """Chuyển câu văn thành danh sách token IDs."""
        raise NotImplementedError

    def decode(self, token_ids: List[int]) -> str:
        """Chuyển danh sách token IDs về lại câu văn hoàn chỉnh."""
        raise NotImplementedError
