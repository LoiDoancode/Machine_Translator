# Chạy fine-tune V2 trên Colab — bộ script dùng một lần

Mục đích: chạy `scripts/finetune_vinai_v2.py` trên GPU Colab T4 và giữ kết quả
(config.json, tokenizer, trainer_state.json, adapter…) vào Google Drive để không mất.

## Cách dùng (khoảng 5 phút)

### Cell 1 — Chuẩn bị môi trường (chạy 1 lần)
```python
# If the repo is private, create a GitHub token first (Settings → Developer settings)
import os, getpass
token = getpass.getpass("GitHub token (Paste; for public repos you can leave blank): ")
repo_url = "https://github.com/LoiDoancode/Machine_Translator.git"
if token:
    repo_url = repo_url.replace("https://", f"https://{token}@")
!rm -rf Machine_Translator
!git clone {repo_url}
%cd Machine_Translator
!pip install -q "transformers>=4.40" "datasets>=2.18" "peft>=0.10" "sacrebleu>=2.4" "accelerate>=0.30"
```

### Cell 2 — Mount Google Drive (chạy 1 lần)
```python
from google.colab import drive
drive.mount('/content/drive')
```

### Cell 3 — Fine-tune (chạy sau Cell 1–2; T4 16GB đủ với --use-lora --fp16)
```python
!python scripts/finetune_vinai_v2.py \
    --train-en data/raw/train.en --train-vi data/raw/train.vi \
    --val-en data/raw/val.en --val-vi data/raw/val.vi \
    --output-dir /content/drive/MyDrive/vinai_v2_legal \
    --use-lora --fp16 --num-epochs 3
```
Theo dõi log: mỗi epoch in `eval_bleu` và `eval_chrf`; điểm BLEU là tiêu chí
chọn model theo ADR-MT-002 (không dùng eval_loss).

### Cell 4 — Sau khi chạy xong, kiểm tra kết quả trong Drive
```python
import os
out = '/content/drive/MyDrive/vinai_v2_legal'
print(sorted(os.listdir(out)))
```
Thư mục này phải chứa: `config.json`, `generation_config.json`,
`tokenizer.json`, `tokenizer_config.json`, `vocab.json`, `trainer_state.json`,
`adapter_config.json`, `adapter_model.safetensors` (khi dùng LoRA), và các
`checkpoint-*/` trung gian.

### Cell 5 — Gộp LoRA về model đầy đủ (bắt buộc nếu Cell 3 dùng --use-lora)
```python
import torch
from peft import PeftModel
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

base = "vinai/vinai-translate-en2vi-v2"
lora = '/content/drive/MyDrive/vinai_v2_legal'
merged_dir = '/content/drive/MyDrive/vinai_v2_legal_merged'

tok = AutoTokenizer.from_pretrained(lora)
base_m = AutoModelForSeq2SeqLM.from_pretrained(base, torch_dtype=torch.float16)
model = PeftModel.from_pretrained(base_m, lora)
model = model.merge_and_unload()
model.save_pretrained(merged_dir)
tok.save_pretrained(merged_dir)
print("Saved:", merged_dir)
```

### Cell 6 — Tải về máy cá nhân
Mỗi thư mục Drive: chuột phải → Download, hoặc kéo về thư mục dự án:
`checkpoints/vinai_v2_legal/` (bản LoRA) và `checkpoints/vinai_v2_legal_merged/`
(bản gộp — dùng bản này cho `benchmark_models.py`).
Lưu ý thêm `checkpoints/` vào `.gitignore` nếu chưa có, vì trọng số model rất nặng.

## Ghi chú
- Nếu hết VRAM dù đã --use-lora: giảm `--batch-size 4 --grad-accum-steps 8`
  và giữ nguyên effective batch.
- Session Colab ngắt không sao — kết quả nằm trong Drive.
- Muốn resume: truyền `--output-dir` trỏ đúng thư mục cũ và Trainer sẽ
  tự tìm `checkpoint-*/` gần nhất (có thể cần thêm dòng `resume_from_checkpoint`
  vào script nếu muốn tự động).