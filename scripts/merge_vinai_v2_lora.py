"""
[Phụ trách: Doãn Duy Lợi]
Gộp LoRA adapter của V2 (`checkpoints/vinai_v2_legal/`) vào mô hình gốc `vinai/vinai-translate-en2vi-v2`
để tạo thư mục checkpoint đầy đủ (`checkpoints/vinai_v2_legal_merged/`) cho `benchmark_models.py` và `app/demo.py`.

Ví dụ chạy (Colab hoặc máy có GPU/RAM đủ):
    python scripts/merge_vinai_v2_lora.py \
        --base-model vinai/vinai-translate-en2vi-v2 \
        --lora-dir checkpoints/vinai_v2_legal \
        --output-dir checkpoints/vinai_v2_legal_merged \
        --verify-sample
"""
import argparse

from src.evaluation.legal_glossary import SAMPLE_LEGAL_PAIRS


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gộp LoRA adapter vào VinAI Translate v2")
    parser.add_argument("--base-model", type=str, default="vinai/vinai-translate-en2vi-v2")
    parser.add_argument("--lora-dir", type=str, required=True, help="Thư mục chứa adapter_config.json & adapter_model.safetensors")
    parser.add_argument("--output-dir", type=str, required=True, help="Thư mục lưu model đã gộp đầy đủ")
    parser.add_argument("--fp16", action="store_true", help="Nạp và lưu trọng số dạng float16 để tiết kiệm dung lượng")
    parser.add_argument("--verify-sample", action="store_true", help="Dịch thử 2 câu luật mẫu sau khi gộp")
    return parser.parse_args()


def main() -> None:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    args = parse_args()
    dtype = torch.float16 if args.fp16 else torch.float32

    print(f"[Merge LoRA] Nạp tokenizer từ {args.lora_dir}...")
    tokenizer = AutoTokenizer.from_pretrained(args.lora_dir, src_lang="en_XX", tgt_lang="vi_VN")
    vi_lang_id = tokenizer.lang_code_to_id["vi_VN"]

    print(f"[Merge LoRA] Nạp base model {args.base_model} (dtype={dtype})...")
    base_model = AutoModelForSeq2SeqLM.from_pretrained(args.base_model, dtype=dtype)

    print(f"[Merge LoRA] Gắn adapter từ {args.lora_dir} và gọi merge_and_unload()...")
    peft_model = PeftModel.from_pretrained(base_model, args.lora_dir)
    merged_model = peft_model.merge_and_unload()
    merged_model.config.decoder_start_token_id = vi_lang_id
    merged_model.config.forced_bos_token_id = None
    if getattr(merged_model, "generation_config", None) is not None:
        merged_model.generation_config.decoder_start_token_id = vi_lang_id
        merged_model.generation_config.forced_bos_token_id = None

    merged_model.save_pretrained(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)
    print(f"[Merge LoRA] Đã lưu model đầy đủ tại: {args.output_dir}")

    if args.verify_sample:
        device = "cuda" if torch.cuda.is_available() else "cpu"
        merged_model = merged_model.to(device).eval()
        sample_srcs = [s for s, _ in SAMPLE_LEGAL_PAIRS[:2]]
        encoded = tokenizer(sample_srcs, return_tensors="pt", padding=True, truncation=True, max_length=512).to(device)
        with torch.no_grad():
            generated = merged_model.generate(
                **encoded,
                decoder_start_token_id=vi_lang_id,
                forced_bos_token_id=None,
                max_new_tokens=256,
                num_beams=4,
                no_repeat_ngram_size=3,
            )
        preds = tokenizer.batch_decode(generated, skip_special_tokens=True)
        for src, pred in zip(sample_srcs, preds):
            print(f"  SRC : {src}")
            print(f"  PRED: {pred}")


if __name__ == "__main__":
    main()
