import os
from pathlib import Path

from core.tools.file_reader import read_file

LIBRARY_DIR = Path(
    os.getenv(
        "LIBRARY_DIR",
        r"C:\Users\77tvl\Documents\Программирование\Материалы для программирования",
    )
)
EXT = {".pdf", ".docx", ".md", ".txt"}
_cache: dict = {}


def _index() -> list[dict]:
    if not LIBRARY_DIR.exists():
        return []
    items = []
    for p in sorted(LIBRARY_DIR.rglob("*")):
        if p.suffix.lower() not in EXT or not p.is_file():
            continue
        key = (str(p), p.stat().st_mtime)
        if key not in _cache:
            try:
                _cache[key] = read_file(p, max_chars=20000)["text"]
            except Exception:
                _cache[key] = ""
        items.append({"name": p.name, "text": _cache[key]})
    return items


def style_excerpts(query: str, limit: int = 2) -> list[dict]:
    words = [w for w in query.lower().split() if len(w) > 3]
    scored = []
    for it in _index():
        low = it["text"].lower()
        score = sum(low.count(w) for w in words)
        if score:
            scored.append((score, it))
    scored.sort(key=lambda t: -t[0])
    return [{"name": it["name"], "text": it["text"][:1500]} for _, it in scored[:limit]]
