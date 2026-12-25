"""
[Phụ trách: Doãn Duy Lợi]
Script khung (Ngày 4) cho nhánh Cải tiến V2: Fine-tuning `vinai/vinai-translate-en2vi-v2`
trên dữ liệu song ngữ Luật pháp & Văn bản Hành chính Nhà nước (Anh -> Việt).

Bối cảnh kiến trúc (ADR-MT-001 & ADR-MT-002):
- Mô hình nền: `vinai/vinai-translate-en2vi-v2` (mBART 448M tham số, hỗ trợ tối đa 1024 tokens,
  phù hợp các điều khoản luật dài mà Transformer Scratch max_seq_len=256 bị cắt ngắn).
- Chọn best checkpoint bằng `metric_for_best_model="bleu"` (SacreBLEU), KHÔNG dùng `eval_loss`.
- Tầng kiểm thử: Script này thuộc **Tầng B** (cần GPU Colab/Kaggle T4 + gói `transformers`,
  `datasets`, `peft`, `sacrebleu`), KHÔNG chạy trong `pytest tests/` (Tầng A).

Cách chạy dự kiến trên GPU (Colab / Kaggle):
    python scripts/finetune_vinai_v2.py \
        --train-en data/raw/train.en --train-vi data/raw/train.vi \
        --val-en data/raw/val.en --val-vi data/raw/val.vi \
        --output-dir checkpoints/vinai_v2_legal \
        --use-lora --fp16
"""
import argparse
from typing import Any, Dict, List


MODEL_ID = "vinai/vinai-translate-en2vi-v2"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fine-tune vinai/vinai-translate-en2vi-v2 (V2)")
    parser.add_argument("--model-id", type=str, default=MODEL_ID)
    parser.add_argument("--train-en", type=str, default="data/raw/train.en")
    parser.add_argument("--train-vi", type=str, default="data/raw/train.vi")
    parser.add_argument("--val-en", type=str, default="data/raw/val.en")
    parser.add_argument("--val-vi", type=str, default="data/raw/val.vi")
    parser.add_argument("--output-dir", type=str, default="checkpoints/vinai_v2_legal")
    parser.add_argument("--max-length", type=int, default=512, help="Có thể nâng lên 1024 nếu đủ VRAM")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--grad-accum-steps", type=int, default=4)
    parser.add_argument("--learning-rate", type=float, default=3e-5)
    parser.add_argument("--num-epochs", type=int, default=3)
    parser.add_argument("--fp16", action="store_true", help="Bật FP16 giảm VRAM trên GPU T4")
    parser.add_argument("--use-lora", action="store_true", help="Fine-tune tiết kiệm VRAM bằng LoRA (peft)")
    return parser.parse_args()


def build_compute_metrics(tokenizer: Any):
    """
    Tạo hàm `compute_metrics(eval_preds)` trả về `{"bleu": ..., "chrf": ...}`
    cho `Seq2SeqTrainer` của Hugging Face.
    """
    import numpy as np
    import sacrebleu

    def compute_metrics(eval_preds):
        preds, labels = eval_preds
        if isinstance(preds, tuple):
            preds = preds[0]
        # HF dùng -100 để ignore loss; batch_decode sẽ lỗi nếu gặp -100
        labels = np.where(labels == -100, tokenizer.pad_token_id, labels)
        decoded_preds = tokenizer.batch_decode(preds, skip_special_tokens=True)
        decoded_labels = tokenizer.batch_decode(labels, skip_special_tokens=True)
        decoded_preds = [p.strip() for p in decoded_preds]
        decoded_labels = [l.strip() for l in decoded_labels]

        bleu = sacrebleu.corpus_bleu(decoded_preds, [decoded_labels]).score
        chrf = sacrebleu.corpus_chrf(decoded_preds, [decoded_labels], word_order=2).score
        return {"bleu": round(bleu, 2), "chrf": round(chrf, 2)}

    return compute_metrics


def main() -> None:
    args = parse_args()
    print(f"[V2 Fine-tune] Chuẩn bị fine-tune {args.model_id} -> {args.output_dir}")

    import numpy as np
    from datasets import Dataset
    from transformers import (
        AutoModelForSeq2SeqLM,
        AutoTokenizer,
        DataCollatorForSeq2Seq,
        Seq2SeqTrainer,
        Seq2SeqTrainingArguments,
    )

    # ---------------------------------------------------------------------
    # BƯỚC 1: Nạp tokenizer & model từ Hugging Face
    # ---------------------------------------------------------------------
    tokenizer = AutoTokenizer.from_pretrained(args.model_id, src_lang="en_XX", tgt_lang="vi_VN")
    model = AutoModelForSeq2SeqLM.from_pretrained(args.model_id)
    forced_bos_token_id = tokenizer.lang_code_to_id["vi_VN"]
    print(f"[V2 Fine-tune] Đã nạp model. forced_bos_token_id={forced_bos_token_id}")

    # ---------------------------------------------------------------------
    # BƯỚC 2: (Tùy chọn) Bọc LoRA để chạy mượt trên Colab T4 16GB
    # ---------------------------------------------------------------------
    if args.use_lora:
        from peft import LoraConfig, TaskType, get_peft_model

        lora_cfg = LoraConfig(
            task_type=TaskType.SEQ_2_SEQ_LM,
            r=16,
            lora_alpha=32,
            lora_dropout=0.05,
            target_modules=["q_proj", "v_proj"],
        )
        model = get_peft_model(model, lora_cfg)
        model.print_trainable_parameters()

    # ---------------------------------------------------------------------
    # BƯỚC 3: Đọc dữ liệu song ngữ & tokenize
    # ---------------------------------------------------------------------
    def load_pairs(en_path: str, vi_path: str):
        with open(en_path, "r", encoding="utf-8") as f:
            en = [l.strip() for l in f if l.strip()]
        with open(vi_path, "r", encoding="utf-8") as f:
            vi = [l.strip() for l in f if l.strip()]
        assert len(en) == len(vi), f"Lệch số dòng: {en_path} vs {vi_path}"
        return {"en": en, "vi": vi}

    def tokenize_fn(examples):
        return tokenizer(
            examples["en"],
            text_target=examples["vi"],
            max_length=args.max_length,
            truncation=True,
        )

    train_ds = Dataset.from_dict(load_pairs(args.train_en, args.train_vi)).map(
        tokenize_fn, batched=True, remove_columns=["en", "vi"]
    )
    val_ds = Dataset.from_dict(load_pairs(args.val_en, args.val_vi)).map(
        tokenize_fn, batched=True, remove_columns=["en", "vi"]
    )

    # ---------------------------------------------------------------------
    # BƯỚC 4: Seq2SeqTrainingArguments (ADR-MT-002: best theo bleu, KHÔNG dùng eval_loss)
    # ---------------------------------------------------------------------
    training_args = Seq2SeqTrainingArguments(
        output_dir=args.output_dir,
        predict_with_generate=True,
        generation_max_length=args.max_length,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="bleu",
        greater_is_better=True,
        fp16=args.fp16,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum_steps,
        learning_rate=args.learning_rate,
        num_train_epochs=args.num_epochs,
        save_total_limit=2,
        logging_steps=50,
        report_to="none",
    )

    # ---------------------------------------------------------------------
    # BƯỚC 5: DataCollator & Seq2SeqTrainer
    # ---------------------------------------------------------------------
    data_collator = DataCollatorForSeq2Seq(tokenizer, model=model)
    trainer = Seq2SeqTrainer(
        model=model,
        args=training_args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        data_collator=data_collator,
        compute_metrics=build_compute_metrics(tokenizer),
    )
    trainer.train()

    # ---------------------------------------------------------------------
    # BƯỚC 6: Lưu best model & tokenizer
    # ---------------------------------------------------------------------
    trainer.save_model(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)
    print(f"[V2 Fine-tune] Hoàn tất. Đã lưu model vào {args.output_dir}")
    print("[V2 Fine-tune] Bước tiếp: chạy benchmark_models.py so sánh V0/V1 vs V2.")


if __name__ == "__main__":
    main()
