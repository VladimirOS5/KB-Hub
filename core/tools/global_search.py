"""Масштабный поиск KB Hub: чаты, Obsidian, библиотека методичек, интернет."""

import logging
from pathlib import Path

from core.paths import DATA_DIR
from core.tools import library_rag, net_tools
from core.tools.obsidian_reader import list_notes, read_note

log = logging.getLogger("kb_hub.search")

CHATS_DIR = DATA_DIR / "chats"
STOP = {"что", "как", "для", "или", "это", "мой", "мне", "the", "and"}


def _hits(text: str, words: list[str]) -> int:
    low = text.lower()
    return sum(low.count(w) for w in words)


def _snippet(text: str, q: str, size: int = 220) -> str:
    words = q.lower().split()
    first = words[0] if words else ""
    start = max(text.lower().find(first), 0)
    return text[start : start + size]


def search_all(q: str, history=None, web: bool = False, limit: int = 4) -> dict:
    words = [w for w in q.lower().split() if len(w) > 2 and w not in STOP]
    out = {"chats": [], "obsidian": [], "library": [], "web": []}
    if not words:
        return out

    docs = []
    if CHATS_DIR.exists():
        for p in sorted(CHATS_DIR.glob("*.md"), reverse=True):
            try:
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError as e:
                log.warning("Чат %s не читается: %s", p.name, e)
            else:
                docs.append((p.stem, text))
    if history:
        docs.append(("текущий чат", "\n".join(f"{a}\n{b}" for a, b in history)))
    for name, text in docs:
        score = _hits(text, words)
        if score:
            out["chats"].append(
                {"name": name, "score": score, "snippet": _snippet(text, q)}
            )

    try:
        notes = list_notes()
    except (OSError, RuntimeError) as e:
        log.warning("Obsidian недоступен: %s", e)
        notes = []
    for p in notes:
        try:
            text = read_note(p)
        except OSError as e:
            log.warning("Заметка %s не читается: %s", p.name, e)
            text = ""
        score = _hits(text, words)
        if score:
            out["obsidian"].append(
                {"name": p.stem, "score": score, "snippet": _snippet(text, q)}
            )

    try:
        for x in library_rag.style_excerpts(q, limit):
            out["library"].append(
                {"name": x["name"], "score": 1, "snippet": x["text"][:220]}
            )
    except (OSError, RuntimeError, ValueError) as e:
        log.warning("Библиотека методичек недоступна: %s", e)

    if web:
        for s in net_tools.search(q, limit):
            out["web"].append({"name": s["title"], "score": 0, "snippet": s["url"]})

    for key, items in out.items():
        items.sort(key=lambda d: -d["score"])
        out[key] = items[:limit]
    return out
