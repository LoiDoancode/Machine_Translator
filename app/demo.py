"""
[Phụ trách: Hoàng Thị Linh Hương + Cả nhóm]
Giao diện Web Demo (Gradio) so sánh song song bản dịch Luật pháp & Hành chính Anh -> Việt:
  - V2 Zero-shot : vinai/vinai-translate-en2vi-v2
  - V2 Fine-tuned: checkpoints/vinai_v2_legal_merged/ (sau khi Lợi gộp LoRA)

Kèm hiển thị thời gian dịch (ms) và bảng đối chiếu thuật ngữ pháp lý (GLOSS-MT-007).

Ví dụ chạy:
    python app/demo.py --v2-base vinai/vinai-translate-en2vi-v2 --v2-finetuned checkpoints/vinai_v2_legal_merged
"""
import argparse
import time
from pathlib import Path
from typing import Any, Optional, Tuple

from src.evaluation.legal_glossary import SAMPLE_LEGAL_PAIRS, match_legal_terms


def format_glossary_report(source: str, prediction: str) -> str:
    """Tạo bảng Markdown đối chiếu thuật ngữ pháp lý giữa câu nguồn và bản dịch (thuần CPU)."""
    items = match_legal_terms(source, prediction)
    if not items:
        return "_Không phát hiện thuật ngữ nào trong LEGAL_GLOSSARY ở câu nguồn._"

    matched_cnt = sum(1 for it in items if it["matched"])
    lines = [
        f"**Thuật ngữ pháp lý khớp:** {matched_cnt}/{len(items)}",
        "",
        "| Thuật ngữ nguồn (EN) | Kỳ vọng (VI) | Kết quả |",
        "| :--- | :--- | :--- |",
    ]
    for it in items:
        exp = ", ".join(it["expected_vi"])
        status = f"Khớp (`{it['matched_vi']}`)" if it["matched"] else "Chưa khớp"
        lines.append(f"| `{it['en_term']}` | {exp} | {status} |")
    return "\n".join(lines)


class VinAITranslator:
    """Wrapper suy luận lười (lazy-load) cho VinAI Translate v2 (Zero-shot hoặc Fine-tuned)."""

    def __init__(self, model_path_or_id: str, max_len: int = 512, num_beams: int = 4):
        self.model_path_or_id = model_path_or_id
        self.max_len = max_len
        self.num_beams = num_beams
        self._tokenizer: Any = None
        self._model: Any = None
        self._device: Optional[str] = None
        self._forced_bos_id: Optional[int] = None

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        self._device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.float16 if self._device == "cuda" else torch.float32
        self._tokenizer = AutoTokenizer.from_pretrained(
            self.model_path_or_id, src_lang="en_XX", tgt_lang="vi_VN"
        )
        self._model = AutoModelForSeq2SeqLM.from_pretrained(
            self.model_path_or_id, dtype=dtype
        ).to(self._device)
        self._model.eval()
        if hasattr(self._tokenizer, "lang_code_to_id"):
            self._decoder_start_id = self._tokenizer.lang_code_to_id.get("vi_VN")
        else:
            self._decoder_start_id = None

    def translate(self, text: str) -> Tuple[str, float]:
        """Dịch 1 câu tiếng Anh sang tiếng Việt; trả về (bản_dịch, latency_ms)."""
        if not text or not text.strip():
            return "", 0.0
        import torch

        self._ensure_loaded()
        start = time.perf_counter()
        encoded = self._tokenizer(
            [text.strip()],
            return_tensors="pt",
            truncation=True,
            max_length=self.max_len,
        ).to(self._device)
        gen_kwargs = {
            "max_new_tokens": min(self.max_len, 256),
            "num_beams": self.num_beams,
            "no_repeat_ngram_size": 3,
            "forced_bos_token_id": None,
        }
        if self._decoder_start_id is not None:
            gen_kwargs["decoder_start_token_id"] = self._decoder_start_id
        with torch.no_grad():
            out = self._model.generate(**encoded, **gen_kwargs)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        pred = self._tokenizer.batch_decode(out, skip_special_tokens=True)[0].strip()
        return pred, elapsed_ms


def build_demo_interface(
    v2_base_id: str = "vinai/vinai-translate-en2vi-v2",
    v2_finetuned_dir: Optional[str] = "checkpoints/vinai_v2_legal_merged",
    max_len: int = 512,
    num_beams: int = 4,
):
    """Khởi tạo ứng dụng Gradio Blocks so sánh V2 Zero-shot vs V2 Fine-tuned."""
    import gradio as gr

    base_translator = VinAITranslator(v2_base_id, max_len=max_len, num_beams=num_beams)
    has_finetuned = bool(v2_finetuned_dir and Path(v2_finetuned_dir).exists())
    ft_translator = (
        VinAITranslator(v2_finetuned_dir, max_len=max_len, num_beams=num_beams)
        if has_finetuned
        else None
    )

    def run_translation(en_text: str):
        base_pred, base_ms = base_translator.translate(en_text)
        base_report = f"**Latency:** {base_ms:.1f} ms\n\n" + format_glossary_report(en_text, base_pred)

        if ft_translator is not None:
            ft_pred, ft_ms = ft_translator.translate(en_text)
            ft_report = f"**Latency:** {ft_ms:.1f} ms\n\n" + format_glossary_report(en_text, ft_pred)
        else:
            ft_pred = (
                f"[Chưa tìm thấy checkpoint fine-tuned tại `{v2_finetuned_dir}`. "
                "Hãy chạy `scripts/finetune_vinai_v2.py` + `scripts/merge_vinai_v2_lora.py` trước.]"
            )
            ft_report = "_Chưa có mô hình V2 Fine-tuned để đối chiếu._"

        return base_pred, base_report, ft_pred, ft_report

    with gr.Blocks(title="En-Vi Legal Machine Translator (V2 VinAI)") as demo:
        gr.Markdown(
            "## Dịch máy Anh → Việt cho Văn bản Luật & Hành chính (V2: `vinai/vinai-translate-en2vi-v2`)\n"
            "So sánh trực tiếp **V2 Zero-shot** vs **V2 Fine-tuned**, kèm độ trễ (ms) và kiểm tra thuật ngữ pháp lý (`GLOSS-MT-007`)."
        )
        en_input = gr.Textbox(
            label="Câu tiếng Anh (Luật pháp / Hành chính)",
            lines=4,
            placeholder="Nhập câu tiếng Anh hoặc chọn một ví dụ bên dưới...",
        )
        run_btn = gr.Button("Dịch & Đối chiếu thuật ngữ", variant="primary")

        with gr.Row():
            with gr.Column():
                gr.Markdown("### V2 Gốc (Zero-shot)")
                base_out = gr.Textbox(label="Bản dịch V2 Zero-shot", lines=4)
                base_meta = gr.Markdown()
            with gr.Column():
                gr.Markdown("### V2 Fine-tuned (Luật & Hành chính)")
                ft_out = gr.Textbox(label="Bản dịch V2 Fine-tuned", lines=4)
                ft_meta = gr.Markdown()

        gr.Examples(
            examples=[[src] for src, _ in SAMPLE_LEGAL_PAIRS],
            inputs=[en_input],
            label="Câu Luật mẫu",
        )
        run_btn.click(
            fn=run_translation,
            inputs=[en_input],
            outputs=[base_out, base_meta, ft_out, ft_meta],
        )

    return demo


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Chạy Web Demo Gradio cho V2 VinAI Translate v2")
    parser.add_argument("--v2-base", type=str, default="vinai/vinai-translate-en2vi-v2")
    parser.add_argument("--v2-finetuned", type=str, default="checkpoints/vinai_v2_legal_merged")
    parser.add_argument("--max-len", type=int, default=512)
    parser.add_argument("--num-beams", type=int, default=4)
    parser.add_argument("--port", type=int, default=7860)
    parser.add_argument("--share", action="store_true")
    return parser.parse_args()


def launch_demo() -> None:
    args = parse_args()
    demo = build_demo_interface(
        v2_base_id=args.v2_base,
        v2_finetuned_dir=args.v2_finetuned,
        max_len=args.max_len,
        num_beams=args.num_beams,
    )
    demo.launch(server_port=args.port, share=args.share)


if __name__ == "__main__":
    launch_demo()
