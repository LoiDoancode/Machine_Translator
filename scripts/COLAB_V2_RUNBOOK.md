# Chạy fine-tune V2 trên Colab — Runbook đầy đủ cho cả nhóm

Mục đích: kiểm tra dữ liệu (Tùng), chạy `scripts/finetune_vinai_v2.py` + gộp LoRA (Lợi), và benchmark Zero-shot vs Fine-tuned (Hương) trên GPU Colab T4, lưu kết quả vào Google Drive.

## Cách dùng

### Cell 1 — Chuẩn bị môi trường (chạy 1 lần)
```python
import os, getpass
token = getpass.getpass("GitHub token (Paste; for public repos you can leave blank): ")
repo_url = "https://github.com/LoiDoancode/Machine_Translator.git"
if token:
    repo_url = repo_url.replace("https://", f"https://{token}@")
!rm -rf Machine_Translator
!git clone {repo_url}
%cd Machine_Translator
!pip install -q "transformers>=4.40" "datasets>=2.18" "peft>=0.10" "sacrebleu>=2.4" "accelerate>=0.30" "gradio>=4.0"
```

### Cell 2 — Mount Google Drive & kiểm tra dữ liệu (Tùng)
```python
from google.colab import drive
drive.mount('/content/drive')

# Nếu chưa có data/raw/*.en, tải bằng pipeline chuẩn ADR-MT-004:
# !python scripts/download_legal_phomt.py
!PYTHONPATH=. python scripts/check_v2_data.py --raw-dir data/raw --json-out /content/drive/MyDrive/vinai_v2_data_report.json
```

### Cell 3 — Đo Baseline V2 Zero-shot trước khi fine-tune (Hương)
```python
!PYTHONPATH=. python benchmark_models.py \
    --split legal_test --max-samples 300 \
    --v2-base vinai/vinai-translate-en2vi-v2 \
    --batch-size 8 \
    --output-md /content/drive/MyDrive/benchmark_v2_zeroshot.md \
    --save-preds-dir /content/drive/MyDrive/preds_v2_zeroshot
```

### Cell 4 — Fine-tune V2 bằng LoRA + FP16 (Lợi)
```python
!PYTHONPATH=. python scripts/finetune_vinai_v2.py \
    --train-en data/raw/train.en --train-vi data/raw/train.vi \
    --val-en data/raw/val.en --val-vi data/raw/val.vi \
    --output-dir /content/drive/MyDrive/vinai_v2_legal \
    --merge-and-save-dir /content/drive/MyDrive/vinai_v2_legal_merged \
    --use-lora --fp16 --num-epochs 3 --batch-size 8 --grad-accum-steps 4
```
- Script tự khóa `decoder_start_token_id = tokenizer.lang_code_to_id["vi_VN"]` (và `forced_bos_token_id=None`, chuẩn mBART gốc của VinAI-v2) và chọn best checkpoint theo `bleu` (`tokenize='13a'`, `ADR-MT-002`).
- Nếu Colab ngắt giữa chừng, chạy lại Cell 4 và thêm `--resume-from-checkpoint auto`.
- Nếu muốn gộp LoRA riêng sau khi train:
```python
!PYTHONPATH=. python scripts/merge_vinai_v2_lora.py \
    --base-model vinai/vinai-translate-en2vi-v2 \
    --lora-dir /content/drive/MyDrive/vinai_v2_legal \
    --output-dir /content/drive/MyDrive/vinai_v2_legal_merged \
    --fp16 --verify-sample
```

### Cell 5 — Benchmark so sánh V2 Zero-shot vs V2 Fine-tuned (Hương)
```python
!PYTHONPATH=. python benchmark_models.py \
    --split legal_test --max-samples 300 \
    --v2-base vinai/vinai-translate-en2vi-v2 \
    --v2-finetuned /content/drive/MyDrive/vinai_v2_legal_merged \
    --batch-size 8 \
    --output-md /content/drive/MyDrive/benchmark_v2_comparison.md \
    --output-csv /content/drive/MyDrive/benchmark_v2_comparison.csv \
    --save-preds-dir /content/drive/MyDrive/preds_v2_comparison
```

### Cell 6 — Tải về máy cá nhân để chạy Demo (`app/demo.py`)
Kéo thư mục `/content/drive/MyDrive/vinai_v2_legal_merged` về `checkpoints/vinai_v2_legal_merged/` (đã nằm trong `.gitignore`), rồi chạy local:
```bash
python app/demo.py --v2-finetuned checkpoints/vinai_v2_legal_merged
```
