import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _safe_name(title: str) -> str:
    name = "".join(c if c.isalnum() or c in " -_." else "_" for c in title).strip()
    return name or "Заметка"


def _unique(path: Path) -> Path:
    if not path.exists():
        return path
    i = 2
    while True:
        p = path.with_name(f"{path.stem} ({i}){path.suffix}")
        if not p.exists():
            return p
        i += 1


def render_note(
    title: str,
    body: str,
    kind: str = "note",
    url: str = "",
    source: str = "",
    status: str = "изучить",
) -> str:
    today = date.today().isoformat()
    status = status.replace(" ", "_")
    if kind == "link":
        return (
            f"# {title}\n- **Тип:** #тип/ссылка\n- **Категория:** #кат/инструменты\n"
            f"- **URL:** {url}\n- **Статус:** #статус/{status}\n- **Добавлено:** {today}\n\n"
            f"## 💡 Чем полезно\n{body}\n\n## 🔗 Связано\n[[]]\n"
        )
    if kind == "book":
        return (
            f"# {title}\n- **Тип:** #тип/книга\n- **Автор/Источник:** {source}\n"
            f"- **Статус:** #статус/{status}\n- **Добавлено:** {today}\n\n"
            f"## 📝 Конспект\n{body}\n\n## 🔑 Термины\n\n## 🔗 Связано\n[[]]\n"
        )
    return f"# {title}\n- **Тип:** #тип/заметка\n- **Добавлено:** {today}\n\n{body}\n"


def save_note(
    title: str,
    body: str,
    kind: str = "note",
    url: str = "",
    source: str = "",
    status: str = "изучить",
    vault=None,
) -> Path:
    root = Path(vault) if vault else Path(os.getenv("OBSIDIAN_VAULT", ""))
    if not str(root) or not root.exists():
        raise RuntimeError(
            "Укажи OBSIDIAN_VAULT в .env — путь к папке хранилища Obsidian"
        )
    path = _unique(root / f"{_safe_name(title)}.md")
    path.write_text(
        render_note(title, body, kind, url, source, status), encoding="utf-8"
    )
    return path
