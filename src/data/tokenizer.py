"""
[Phụ trách: Hoàng Lâm Tùng]
Huấn luyện và nạp bộ tách từ Subword (SentencePiece / BPE) cho tiếng Anh & tiếng Việt.
"""
import unicodedata
from typing import List

try:
    import sentencepiece as spm
except ImportError:
    spm = None

PAD_ID = 0
UNK_ID = 1
BOS_ID = 2
EOS_ID = 3


def _require_sentencepiece() -> None:
    if spm is None:
        raise ImportError(
            "Chưa cài thư viện sentencepiece. Chạy: pip install sentencepiece"
        )


def _normalize_text(text: str) -> str:
    """Chuẩn hóa Unicode NFC để giữ nguyên dấu tiếng Việt và số hiệu văn bản luật."""
    return unicodedata.normalize("NFC", text)


class SubwordTokenizer:
    def __init__(self, model_path: str | None = None):
        self.model_path = model_path
        self.pad_id = PAD_ID
        self.unk_id = UNK_ID
        self.bos_id = BOS_ID
        self.eos_id = EOS_ID
        self.sp = None
        if model_path is not None:
            self.load(model_path)

    def load(self, model_path: str) -> None:
        """Nạp file mô hình SentencePiece (.model) đã huấn luyện."""
        _require_sentencepiece()
        processor = spm.SentencePieceProcessor()
        processor.load(model_path)
        self.sp = processor
        self.model_path = model_path

    @property
    def vocab_size(self) -> int:
        if self.sp is None:
            raise ValueError("Tokenizer chưa nạp mô hình (.model).")
        return self.sp.get_piece_size()

    @staticmethod
    def train(
        input_files: List[str],
        model_prefix: str,
        vocab_size: int = 16000,
        character_coverage: float = 1.0,
        model_type: str = "bpe",
    ) -> None:
        """Huấn luyện mô hình SentencePiece trên dữ liệu train."""
        _require_sentencepiece()
        spm.SentencePieceTrainer.train(
            input=",".join(input_files),
            model_prefix=model_prefix,
            vocab_size=vocab_size,
            model_type=model_type,
            character_coverage=character_coverage,
            normalization_rule_name="identity",
            pad_id=PAD_ID,
            unk_id=UNK_ID,
            bos_id=BOS_ID,
            eos_id=EOS_ID,
            hard_vocab_limit=False,
        )

    def encode(self, text: str, add_bos: bool = True, add_eos: bool = True) -> List[int]:
        """Chuyển câu văn thành danh sách token IDs."""
        if self.sp is None:
            raise ValueError("Tokenizer chưa nạp mô hình (.model).")
        normalized = _normalize_text(text)
        ids = list(self.sp.encode(normalized, out_type=int))
        if add_bos:
            ids.insert(0, self.bos_id)
        if add_eos:
            ids.append(self.eos_id)
        return ids

    def decode(self, token_ids: List[int]) -> str:
        """Chuyển danh sách token IDs về lại câu văn hoàn chỉnh."""
        if self.sp is None:
            raise ValueError("Tokenizer chưa nạp mô hình (.model).")
        filtered = [
            int(tid)
            for tid in token_ids
            if tid not in (self.pad_id, self.bos_id, self.eos_id)
        ]
        return _normalize_text(self.sp.decode(filtered))
