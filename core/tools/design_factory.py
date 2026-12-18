from html import escape
from pathlib import Path

from core.tools.file_factory import EXPORT_DIR, _safe_name


def save_svg(title: str, spec: dict) -> Path:
    w, h = int(spec.get("width", 800)), int(spec.get("height", 600))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="{spec.get("bg", "#FFFFFF")}"/>',
    ]
    for it in spec.get("items", []):
        t = it.get("type")
        if t == "rect":
            parts.append(
                f'<rect x="{it.get("x", 0)}" y="{it.get("y", 0)}" width="{it.get("w", 100)}" '
                f'height="{it.get("h", 40)}" rx="{it.get("r", 0)}" fill="{it.get("fill", "#1F6FEB")}"/>'
            )
        elif t == "circle":
            parts.append(
                f'<circle cx="{it.get("cx", 50)}" cy="{it.get("cy", 50)}" r="{it.get("r", 25)}" '
                f'fill="{it.get("fill", "#3FB950")}"/>'
            )
        elif t == "text":
            parts.append(
                f'<text x="{it.get("x", 0)}" y="{it.get("y", 0)}" font-family="{it.get("font", "Arial")}" '
                f'font-size="{it.get("size", 16)}" fill="{it.get("fill", "#111111")}">'
                f'{escape(str(it.get("text", "")))}</text>'
            )
    parts.append("</svg>")
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = EXPORT_DIR / f"{_safe_name(title)}.svg"
    path.write_text("\n".join(parts), encoding="utf-8")
    return path
