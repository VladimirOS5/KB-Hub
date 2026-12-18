import base64
import os
from pathlib import Path

import requests

from core.tools.file_factory import EXPORT_DIR, _safe_name


def generate(prompt: str, title: str = "image") -> Path:
    backend = os.getenv("IMAGE_BACKEND", "off")
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = EXPORT_DIR / f"{_safe_name(title)}.png"
    if backend == "a1111":
        r = requests.post(
            "http://127.0.0.1:7860/sdapi/v1/txt2img",
            json={"prompt": prompt, "steps": 20, "width": 512, "height": 512},
            timeout=600,
        )
        r.raise_for_status()
        path.write_bytes(base64.b64decode(r.json()["images"][0]))
    elif backend == "openai":
        base = os.getenv("IMAGE_BASE_URL", "https://clodex.xyz/v1")
        key = os.getenv("CLODEX_API_KEY", "")
        r = requests.post(
            f"{base}/images/generations",
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": os.getenv("IMAGE_MODEL", "gpt-image-1"),
                "prompt": prompt,
                "n": 1,
                "size": "1024x1024",
            },
            timeout=300,
        )
        r.raise_for_status()
        item = r.json()["data"][0]
        if item.get("b64_json"):
            path.write_bytes(base64.b64decode(item["b64_json"]))
        else:
            path.write_bytes(requests.get(item["url"], timeout=120).content)
    else:
        raise RuntimeError(
            "Генерация изображений выключена: IMAGE_BACKEND=off. "
            "Включи a1111 (локальный Stable Diffusion) или openai (облако) в .env"
        )
    return path
