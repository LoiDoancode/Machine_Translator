"""
[Phụ trách: Hoàng Lâm Tùng]
Dataset, hàm collate_fn (padding theo batch) và DataLoader cho cặp câu song ngữ En-Vi.
"""
from typing import List, Tuple
import torch
from torch.utils.data import Dataset, DataLoader


class TranslationDataset(Dataset):
    def __init__(self, src_sentences: List[str], tgt_sentences: List[str], tokenizer, max_len: int = 128):
        self.src_sentences = src_sentences
        self.tgt_sentences = tgt_sentences
        self.tokenizer = tokenizer
        self.max_len = max_len

    def __len__(self) -> int:
        return len(self.src_sentences)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        # TODO: encode câu src và tgt, cắt theo max_len, trả về LongTensor
        raise NotImplementedError


def collate_fn(batch, pad_id: int = 0) -> Tuple[torch.Tensor, torch.Tensor]:
    """Độn (pad) các câu trong cùng 1 batch về cùng độ dài -> shape (B, Ls), (B, Lt)."""
    # TODO: dùng torch.nn.utils.rnn.pad_sequence(..., batch_first=True, padding_value=pad_id)
    raise NotImplementedError


def build_dataloader(dataset: Dataset, batch_size: int, pad_id: int = 0, shuffle: bool = True) -> DataLoader:
    return DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        collate_fn=lambda b: collate_fn(b, pad_id=pad_id),
    )
