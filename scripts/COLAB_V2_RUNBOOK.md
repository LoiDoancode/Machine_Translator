# Chạy fine-tune V2 / V2.1 trên Colab — Runbook đầy đủ cho cả nhóm

Mục đích: kiểm tra & lọc dữ liệu chuyên ngành Luật (Tùng), chạy `scripts/finetune_vinai_v2.py` + gộp LoRA (Lợi), và benchmark Zero-shot vs Fine-tuned (Hương) trên GPU Colab T4, lưu kết quả vào Google Drive.

## Cách dùng

### Cell 1 — Chuẩn bị môi trường (chạy 1 lần)
```python
import os, getpass
token = getpass.getpass("GitHub token (Paste; for public repos you can leave blank): ")
repo_url = "https://github.com/LoiDoancode/Machine_Translator.git"
if token:
    repo_url = repo_url.replace("https://", f"https://{token}@")
!rm -rf Machine_Translator
!git clone -b feat/v2-vinai-complete {repo_url}
%cd Machine_Translator
!pip install -q "transformers>=4.40" "datasets>=2.18" "peft>=0.10" "sacrebleu>=2.4" "accelerate>=0.30" "gradio>=4.0"
```

### Cell 2 — Mount Google Drive & lọc tập chuyên ngành Luật (V2.1 — Tùng)
```python
from google.colab import drive
drive.mount('/content/drive')

# Nếu chưa có data/raw/*.en, tải bằng pipeline chuẩn ADR-MT-004:
# !python scripts/download_legal_phomt.py
!PYTHONPATH=. python scripts/check_v2_data.py --raw-dir data/raw --json-out /content/drive/MyDrive/vinai_v2_data_report.json
!PYTHONPATH=. python scripts/filter_legal_sft.py --raw-dir data/raw --out-dir data/processed/legal_sft --min-term-hits 1
```

### Cell 3 — Fine-tune V2.1 trên tập chuyên ngành Luật (Lợi)
```python
!PYTHONPATH=. python scripts/finetune_vinai_v2.py \
    --train-en data/processed/legal_sft/train_legal.en \
    --train-vi data/processed/legal_sft/train_legal.vi \
    --val-en data/processed/legal_sft/val_legal.en \
    --val-vi data/processed/legal_sft/val_legal.vi \
    --output-dir /content/drive/MyDrive/vinai_v2_1_legal \
    --merge-and-save-dir /content/drive/MyDrive/vinai_v2_1_legal_merged \
    --use-lora --lora-r 16 --lora-alpha 32 --lora-modules q_proj,k_proj,v_proj,out_proj \
    --fp16 --learning-rate 5e-5 --num-epochs 5 --early-stopping-patience 2 \
    --batch-size 8 --grad-accum-steps 4
```
- Script tự khóa `decoder_start_token_id = tokenizer.lang_code_to_id["vi_VN"]` (và `forced_bos_token_id=None`, chuẩn mBART gốc của VinAI-v2).
- Chọn best checkpoint theo `bleu` (`tokenize='13a'`, `ADR-MT-002`) và tự dừng sớm nếu sau `2` epoch `eval_bleu` không tăng (`--early-stopping-patience 2`).
- Nếu Colab ngắt giữa chừng, chạy lại Cell 3 và thêm `--resume-from-checkpoint auto`.

### Cell 4 — Benchmark so sánh V2 Zero-shot vs V2.1 Fine-tuned (Hương)
```python
!PYTHONPATH=. python benchmark_models.py \
    --split legal_test --max-samples 300 \
    --v2-base vinai/vinai-translate-en2vi-v2 \
    --v2-finetuned /content/drive/MyDrive/vinai_v2_1_legal_merged \
    --batch-size 16 \
    --output-md /content/drive/MyDrive/benchmark_v2_1_comparison.md \
    --output-csv /content/drive/MyDrive/benchmark_v2_1_comparison.csv \
    --save-preds-dir /content/drive/MyDrive/preds_v2_1_comparison
```

### Cell 5 — Tải về máy cá nhân để chạy Demo (`app/demo.py`)
Kéo thư mục `/content/drive/MyDrive/vinai_v2_1_legal_merged` về `checkpoints/vinai_v2_legal_merged/` (đã nằm trong `.gitignore`), rồi chạy local:
```bash
python app/demo.py --v2-finetuned checkpoints/vinai_v2_legal_merged
```
