"""
[Phụ trách: Hoàng Lâm Tùng]
Dataset, hàm collate_fn (padding theo batch) và DataLoader cho cặp câu song ngữ En-Vi.
"""
from typing import List, Tuple
import torch
from torch.nn.utils.rnn import pad_sequence
from torch.utils.data import Dataset, DataLoader


def _truncate_ids(ids: List[int], max_len: int) -> List[int]:
    """Cắt chuỗi token ID theo max_len nhưng vẫn giữ lại token cuối (<eos>) nếu bị cắt."""
    if len(ids) <= max_len:
        return ids
    if max_len <= 0:
        return []
    return ids[: max_len - 1] + [ids[-1]]


class TranslationDataset(Dataset):
    def __init__(self, src_sentences: List[str], tgt_sentences: List[str], tokenizer, max_len: int = 256):
        if len(src_sentences) != len(tgt_sentences):
            raise ValueError(
                f"Số câu src ({len(src_sentences)}) không khớp tgt ({len(tgt_sentences)})."
            )
        self.src_sentences = src_sentences
        self.tgt_sentences = tgt_sentences
        self.tokenizer = tokenizer
        self.max_len = max_len

    def __len__(self) -> int:
        return len(self.src_sentences)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        src_ids = _truncate_ids(
            self.tokenizer.encode(self.src_sentences[idx], add_bos=True, add_eos=True),
            self.max_len,
        )
        tgt_ids = _truncate_ids(
            self.tokenizer.encode(self.tgt_sentences[idx], add_bos=True, add_eos=True),
            self.max_len,
        )
        return (
            torch.tensor(src_ids, dtype=torch.long),
            torch.tensor(tgt_ids, dtype=torch.long),
        )


def collate_fn(batch, pad_id: int = 0) -> Tuple[torch.Tensor, torch.Tensor]:
    """Độn (pad) các câu trong cùng 1 batch về cùng độ dài -> shape (B, Ls), (B, Lt)."""
    src_list, tgt_list = zip(*batch)
    src_padded = pad_sequence(src_list, batch_first=True, padding_value=pad_id)
    tgt_padded = pad_sequence(tgt_list, batch_first=True, padding_value=pad_id)
    return src_padded, tgt_padded


def build_dataloader(dataset: Dataset, batch_size: int, pad_id: int = 0, shuffle: bool = True) -> DataLoader:
    return DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        collate_fn=lambda b: collate_fn(b, pad_id=pad_id),
    )
