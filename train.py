"""
[Phụ trách chính: Doãn Duy Lợi | Phối hợp cả nhóm]
Script chạy huấn luyện chính cho dự án Transformer from Scratch (En -> Vi).
"""
import yaml


def main(config_path: str = "configs/transformer_base.yaml"):
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    print(f"[Train] Đã nạp cấu hình: {cfg['project']['name']}")
    # TODO:
    # 1. Nạp tokenizer & DataLoader (Tùng)
    # 2. Khởi tạo Transformer (Hương)
    # 3. Khởi tạo Adam + NoamScheduler + Loss + Trainer (Lợi)
    # 4. Chạy vòng lặp epochs và lưu best checkpoint


if __name__ == "__main__":
    main()
