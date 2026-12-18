import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

EXCLUDE_DIRS = {"90_System", ".obsidian", ".trash"}
STOP = {"что", "как", "для", "или", "это", "мой", "мне", "the", "and"}
MAX_NOTES = 3
MAX_CHARS = 1500
_cache: dict = {}


def vault_root() -> Path:
    root = Path(os.getenv("OBSIDIAN_VAULT", ""))
    if not str(root) or not root.exists():
        raise RuntimeError(
            "Укажи OBSIDIAN_VAULT в .env — путь к папке хранилища Obsidian"
        )
    return root


def list_notes() -> list[Path]:
    return [
        p
        for p in sorted(vault_root().rglob("*.md"))
        if not any(part in EXCLUDE_DIRS for part in p.parts)
    ]


def read_note(path: Path) -> str:
    key = (str(path), path.stat().st_mtime)
    if key not in _cache:
        _cache[key] = path.read_text(encoding="utf-8", errors="replace")
    return _cache[key]


def search_notes(query: str) -> list[tuple[Path, str]]:
    words = [w for w in query.lower().split() if len(w) > 2 and w not in STOP]
    scored = []
    for p in list_notes():
        text = read_note(p)
        low = text.lower()
        score = sum(low.count(w) for w in words)
        score += sum(3 for w in words if w in p.stem.lower())
        if score:
            scored.append((score, p, text))
    scored.sort(key=lambda t: -t[0])
    return [(p, t) for _, p, t in scored[:MAX_NOTES]]
