"""
[Phụ trách chính: Hoàng Thị Linh Hương | Phối hợp cả nhóm]
Script chạy đánh giá mô hình trên tập Test (IWSLT tst2013) bằng Greedy / Beam Search.
"""
import yaml


def main(config_path: str = "configs/transformer_base.yaml"):
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    print(f"[Evaluate] Đã nạp cấu hình: {cfg['project']['name']}")
    # TODO:
    # 1. Nạp checkpoint tốt nhất & tokenizer
    # 2. Giải mã tập Test bằng greedy_decode / beam_search_decode
    # 3. Tính và in điểm SacreBLEU, chrF, TER


if __name__ == "__main__":
    main()
