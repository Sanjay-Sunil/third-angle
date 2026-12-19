"""Evaluator backend that runs the open-weight model in-process from Hugging Face weights (4-bit).

    ollama-free: `hf:Qwen/Qwen3.5-4B` works anywhere `thirdangle.eval.run.run` does. Same weights as the layer
    traces, so behavioural results and layer evidence describe the same model. HF_MAX_NEW sets the reply budget
    (default 48 tokens; use ~700 for decompose mode). Greedy decoding, thinking off, one call at a time.
"""
from __future__ import annotations

import os
import threading
from pathlib import Path

from thirdangle.eval.backends import Backend, Response

_STATE: dict = {}
_LOCK = threading.Lock()


def _load(model_id: str):
    if model_id not in _STATE:
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig
        q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16,
                               llm_int8_skip_modules=["lm_head", "visual"])
        m = AutoModelForImageTextToText.from_pretrained(model_id, quantization_config=q, device_map="cuda")
        m.eval()
        p = AutoProcessor.from_pretrained(model_id, max_pixels=int(os.environ.get("HF_MAX_IMAGE_TOKENS", "700")) * 28 * 28)
        _STATE[model_id] = (m, p)
    return _STATE[model_id]


class HFLocal(Backend):
    name = "hf"

    def __init__(self, model: str, timeout: int = 600):
        super().__init__(model, timeout)
        self.key_salt = f"v1-max{os.environ.get('HF_MAX_NEW', '48')}-img{os.environ.get('HF_MAX_IMAGE_TOKENS', '700')}"  # reply budget is part of the cache key

    def _call(self, prompt, image, extra_images=()):
        import torch
        from PIL import Image
        with _LOCK:
            model, proc = _load(self.model)
            content, images = [], []
            if image is not None:
                content.append({"type": "image"})
                images.append(Image.open(Path(image)).convert("RGB"))
            content.append({"type": "text", "text": prompt})
            msgs = [{"role": "user", "content": content}]
            try:
                text = proc.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
            except TypeError:
                text = proc.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            inp = proc(text=[text], images=images or None, return_tensors="pt").to("cuda")
            with torch.no_grad():
                out = model.generate(**inp, max_new_tokens=int(os.environ.get("HF_MAX_NEW", "48")), do_sample=False)
            reply = proc.tokenizer.decode(out[0, inp["input_ids"].shape[1]:], skip_special_tokens=True)
            torch.cuda.empty_cache()
        if not reply.strip():
            return Response(text="", error="empty response")
        return Response(text=reply)
