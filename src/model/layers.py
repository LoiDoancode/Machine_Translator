"""
[Phụ trách: Doãn Duy Lợi]
Khối tầng xử lý Position-wise Feed-Forward Network (FFN) và SublayerConnection (Pre-LN).

Vai trò trong kiến trúc Transformer:
- Hai class trong file này được DÙNG CHUNG cho cả:
  1) `EncoderLayer` (`src/model/encoder.py` — Lợi phụ trách)
  2) `DecoderLayer` (`src/model/decoder.py` — Hương phụ trách)
- Vì Hương sẽ gọi trực tiếp 2 class này, BẮT BUỘC giữ nguyên tên class, tham số `__init__`
  và chữ ký `forward(...)` theo Hợp đồng Tensor Shape (GLOSS-MT-005).

Hợp đồng Tensor Shape:
- `PositionwiseFeedForward`:
    Input : x (B, L, d_model)
    Output:   (B, L, d_model)
- `SublayerConnection`:
    Input : x (B, L, d_model), sublayer: Callable[[Tensor], Tensor]
    Output:   (B, L, d_model)

Tiêu chí hoàn thành (DoD):
- Input và Output giữ nguyên shape `(B, L, d_model)`, không sinh `NaN`.
- `pytest tests/test_encoder.py` chạy qua phần kiểm tra `layers.py`.
"""
from typing import Callable

import torch
import torch.nn as nn


class PositionwiseFeedForward(nn.Module):
    """
    Mạng Feed-Forward áp dụng độc lập lên từng vị trí token (position-wise):
        FFN(x) = Linear_2(Dropout(Activation(Linear_1(x))))

    Thường dùng d_ff = 4 * d_model (ví dụ: d_model=512 -> d_ff=2048).
    """

    def __init__(self, d_model: int, d_ff: int, dropout: float = 0.1):
        super().__init__()
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (__init__):
        # BƯỚC 1: Khởi tạo 2 lớp chiếu tuyến tính (nn.Linear):
        #   - self.fc1 = nn.Linear(d_model, d_ff)   # mở rộng chiều đặc trưng
        #   - self.fc2 = nn.Linear(d_ff, d_model)   # thu gọn về lại d_model
        # BƯỚC 2: Khởi tạo hàm kích hoạt phi tuyến:
        #   - self.activation = nn.ReLU()  (chuẩn bài báo gốc 2017)
        #     hoặc nn.GELU() (mượt hơn, phổ biến ở Transformer hiện đại).
        # BƯỚC 3: Khởi tạo lớp Dropout chống overfitting:
        #   - self.dropout = nn.Dropout(dropout)
        # =====================================================================
        self.fc1 = nn.Linear(d_model, d_ff)
        self.fc2 = nn.Linear(d_ff, d_model)
        self.activation = nn.ReLU()
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Tham số:
            x: Tensor shape (B, L, d_model)
        Trả về:
            Tensor shape (B, L, d_model)
        """
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (forward):
        # BƯỚC 1: Cho x đi qua self.fc1 -> shape (B, L, d_ff)
        # BƯỚC 2: Áp dụng hàm kích hoạt self.activation(...)
        # BƯỚC 3: Áp dụng self.dropout(...)
        # BƯỚC 4: Cho đi qua self.fc2 -> trả về shape (B, L, d_model)
        #
        # Gợi ý viết gọn 1 dòng:
        #   return self.fc2(self.dropout(self.activation(self.fc1(x))))
        # =====================================================================
        return self.fc2(self.dropout(self.activation(self.fc1(x))))

class SublayerConnection(nn.Module):
    """
    Khối Kết nối tắt (Residual Connection) + Chuẩn hóa lớp (LayerNorm) theo chuẩn Pre-LN:
        out = x + Dropout(sublayer(LayerNorm(x)))

    Vì sao chọn Pre-LN thay vì Post-LN?
    - Post-LN: LayerNorm(x + Dropout(sublayer(x))) dễ mất ổn định gradient lúc mới train.
    - Pre-LN : chuẩn hóa trước khi vào sublayer, nhánh cộng tắt `x + ...` giữ đường truyền
      gradient sạch, giúp Transformer học nhanh và ít bị nổ/triệt tiêu gradient hơn.
    """

    def __init__(self, d_model: int, dropout: float = 0.1):
        super().__init__()
        # Đã khởi tạo sẵn 2 thành phần cốt lõi cho Lợi:
        self.norm = nn.LayerNorm(d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(
        self,
        x: torch.Tensor,
        sublayer: Callable[[torch.Tensor], torch.Tensor],
    ) -> torch.Tensor:
        """
        Tham số:
            x: Tensor shape (B, L, d_model)
            sublayer: hàm hoặc nn.Module nhận vào Tensor (B, L, d_model)
                      và trả ra Tensor cùng shape (B, L, d_model).
                      Ví dụ: `lambda t: self.self_attn(t, t, t, src_mask)` hoặc `self.ffn`.
        Trả về:
            Tensor shape (B, L, d_model)
        """
        # =====================================================================
        # HƯỚNG DẪN CODE CHO LỢI (forward - Pre-LN):
        # BƯỚC 1: Chuẩn hóa đầu vào: x_norm = self.norm(x)
        # BƯỚC 2: Đưa x_norm qua sublayer: sub_out = sublayer(x_norm)
        # BƯỚC 3: Áp dụng dropout rồi cộng kết nối tắt với x GỐC (chưa norm):
        #         return x + self.dropout(sub_out)
        #
        # LỖI HAY GẶP:
        # - Không cộng `x_norm + ...` mà phải cộng `x + ...` để giữ đúng Residual Path.
        # =====================================================================
        x_norm = self.norm(x)
        sub_out = sublayer(x_norm)
        return x + self.dropout(sub_out)
