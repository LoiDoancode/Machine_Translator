"""
[Phụ trách: Doãn Duy Lợi]
Hàm mất mát Label Smoothing Cross-Entropy (bỏ qua vị trí pad_id).
"""
import torch
import torch.nn as nn


def build_criterion(pad_id: int = 0, label_smoothing: float = 0.1) -> nn.Module:
    # TODO: trả về nn.CrossEntropyLoss(ignore_index=pad_id, label_smoothing=label_smoothing)
    return nn.CrossEntropyLoss(ignore_index=pad_id, label_smoothing=label_smoothing)
