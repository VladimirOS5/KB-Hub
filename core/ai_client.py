import base64
import os
from pathlib import Path

import requests

BASE_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
TIMEOUT = 300


def _img_b64(item) -> str:
    p = item if isinstance(item, Path) else Path(str(item))
    if p.exists():
        return base64.b64encode(p.read_bytes()).decode()
    return str(item)


class OllamaClient:
    def __init__(self, base_url: str = BASE_URL, model: str = DEFAULT_MODEL):
        self.base_url = base_url.rstrip("/")
        self.model = model

    def list_models(self) -> list[str]:
        r = requests.get(f"{self.base_url}/api/tags", timeout=10)
        r.raise_for_status()
        names = [m["name"] for m in r.json().get("models", [])]
        return names or [self.model]

    def ask(self, prompt, system="", context="", history=None, images=None) -> str:
        user = prompt
        if context:
            user = f"Контекст:\n{context}\n\nЗапрос: {prompt}"
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        for q, a in history or []:
            messages.append({"role": "user", "content": q})
            messages.append({"role": "assistant", "content": a})
        msg = {"role": "user", "content": user}
        if images:
            msg["images"] = [_img_b64(i) for i in images]
        messages.append(msg)
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"num_ctx": 8192, "num_predict": 4096},
        }
        r = requests.post(f"{self.base_url}/api/chat", json=payload, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()["message"]["content"].strip()
