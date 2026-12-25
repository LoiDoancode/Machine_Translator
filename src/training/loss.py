"""
[Phụ trách: Doãn Duy Lợi]
Hàm mất mát Label Smoothing Cross-Entropy (bỏ qua hoàn toàn các vị trí <pad>).

Vì sao dùng Label Smoothing (epsilon = 0.1)?
- Thay vì ép mô hình dự đoán xác suất 1.0 tuyệt đối cho 1 token đích (dễ overconfident),
  Label Smoothing phân bổ 0.1 xác suất sang các token còn lại trong từ điển.
- Giúp tăng khả năng tổng quát hóa và thường cải thiện điểm BLEU trên tập Test
  (nhưng làm giá trị Loss không thể về 0 -> thêm 1 lý do không chọn best model bằng Val Loss).

Tiêu chí hoàn thành (DoD):
- Vị trí có nhãn `pad_id` (mặc định 0) KHÔNG đóng góp vào Loss và Gradient.
- Hỗ trợ tham số `label_smoothing` lấy từ `configs/transformer_base.yaml`.
"""
import torch.nn as nn


def build_criterion(pad_id: int = 0, label_smoothing: float = 0.1) -> nn.Module:
    """
    Khởi tạo hàm mất mát CrossEntropyLoss với ignore_index và label_smoothing.

    Tham số:
        pad_id         : ID của token `<pad>` trong SentencePiece (mặc định 0).
        label_smoothing: hệ số làm mượt nhãn trong khoảng [0.0, 1.0) (mặc định 0.1).

    Trả về:
        nn.Module (nn.CrossEntropyLoss) dùng trong Trainer.

    Lưu ý shape khi gọi criterion trong Trainer:
        - `logits`: (B, Lt, V) -> reshape thành (B * Lt, V)
        - `target`: (B, Lt)    -> reshape thành (B * Lt,)
        - `loss = criterion(logits.reshape(-1, V), target.reshape(-1))`
    """
    # =========================================================================
    # HƯỚNG DẪN CODE CHO LỢI (build_criterion):
    # BƯỚC 1: Kiểm tra hợp lệ:
    #           if not (0.0 <= label_smoothing < 1.0):
    #               raise ValueError(...)
    # BƯỚC 2: Khởi tạo và trả về:
    #           return nn.CrossEntropyLoss(
    #               ignore_index=pad_id,
    #               label_smoothing=label_smoothing,
    #           )
    # =========================================================================
    if not(0.0 <= label_smoothing < 1.0):
        raise ValueError("label_smoothing phải nằm trong khoảng [0.0, 1.0)")
    return nn.CrossEntropyLoss(
        ignore_index=pad_id,
        label_smoothing=label_smoothing,
    )
