import json
import re

from core import plugins
from core.orchestrator import parse_json_block
from core.tools.design_factory import save_svg
from core.tools.file_factory import (
    save_docx,
    save_md,
    save_pdf,
    save_pptx,
    save_xlsx,
    save_zip,
)
from core.tools.file_reader import read_file
from core.tools.obsidian_reader import search_notes
from core.tools.obsidian_writer import save_note
from core.tools.repo_tools import apply_fixes, git_summary, read_repo
from core.tools.zip_reader import list_archive

MAX_STEPS = 30
OBS_LIMIT = 2000
SAVERS = {
    "md": save_md,
    "docx": save_docx,
    "xlsx": save_xlsx,
    "pptx": save_pptx,
    "pdf": save_pdf,
}

PROTOCOL_BASE = """Ты агент с инструментами. Отвечай ТОЛЬКО одним JSON без пояснений.
Шаг: {"tool": "<имя>", "args": {...}}
Финал: {"final": "<текст пользователю>"}
Инструменты:
- read_file {"path": str} -> текст файла
- list_zip {"path": str} -> состав архива
- save_file {"fmt": "md|docx|xlsx|pptx|pdf", "title": str, "content": str} -> путь (создаёт заново)
- append_file {"fmt": "md|docx", "title": str, "content": str} -> путь (дописывает в конец существующего файла; для книг и длинных докладов пиши по главе за шаг)
- save_zip {"title": str, "paths": [str]} -> путь
- obsidian_search {"query": str} -> заметки
- obsidian_save {"title": str, "body": str, "kind": "note|link|book"} -> путь
- repo_read {"root": str} -> дерево и код проекта
- git_info {"root": str} -> status и diff
- repo_fix {"root": str, "fixes": [{"file": str, "new_content": str}]} -> diff, бэкапы автоматически
- make_svg {"title": str, "spec": {...}} -> путь
Правила: один инструмент за шаг; после наблюдения решай следующий; выполнена задача — {"final": ...}. Не выдумывай пути."""


def build_protocol():
    lines = [PROTOCOL_BASE]
    extra = plugins.protocol_lines()
    if extra:
        lines.append("Дополнительные навыки (плагины):")
        lines.append(extra)
    return "\n".join(lines)


def _salvage_save(raw):
    """Восстановить вызов save_file из обрезанного JSON-ответа модели."""
    m = re.search(r'"fmt"\s*:\s*"(\w+)"', raw)
    c = re.search(r'"content"\s*:\s*"', raw)
    if not m or not c:
        return None
    t = re.search(r'"title"\s*:\s*"([^"]*)"', raw)
    body = re.sub(r'["}\s]+$', "", raw[c.end() :])
    try:
        content = json.loads('"' + body + '"')
    except Exception:
        content = body.replace("\\n", "\n").replace('\\"', '"')
    return {
        "fmt": m.group(1),
        "title": t.group(1) if t else "документ",
        "content": content,
    }


def _append_file(args):
    from core.paths import DATA_DIR

    ext = args.get("fmt", "md")
    title = args.get("title", "документ")
    content = args.get("content", "")
    path = DATA_DIR / "export" / f"{title}.{ext}"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        return str(SAVERS[ext](title, content))
    if ext == "md":
        with path.open("a", encoding="utf-8") as f:
            f.write("\n\n" + content)
    elif ext == "docx":
        from docx import Document

        doc = Document(path)
        for line in content.splitlines():
            if line.startswith("# "):
                doc.add_heading(line[2:].strip(), level=2)
            elif line.startswith("- "):
                doc.add_paragraph(line[2:].strip(), style="List Bullet")
            elif line.strip():
                doc.add_paragraph(line)
        doc.save(path)
    else:
        raise ValueError("append_file поддерживает md и docx")
    return str(path)


def _exec(name, args):
    if name == "read_file":
        r = read_file(args["path"])
        return r["text"] or f"(текста нет, изображений: {len(r['images'])})"
    if name == "list_zip":
        return json.dumps(list_archive(args["path"]), ensure_ascii=False)
    if name == "save_file":
        return str(SAVERS[args["fmt"]](args["title"], args["content"]))
    if name == "append_file":
        return _append_file(args)
    if name == "save_zip":
        return str(save_zip(args["title"], args["paths"]))
    if name == "obsidian_search":
        return json.dumps(
            [{"note": p.stem, "text": t[:500]} for p, t in search_notes(args["query"])],
            ensure_ascii=False,
        )
    if name == "obsidian_save":
        return str(
            save_note(args["title"], args["body"], kind=args.get("kind", "note"))
        )
    if name == "repo_read":
        return read_repo(args["root"])
    if name == "git_info":
        return git_summary(args["root"])
    if name == "repo_fix":
        return apply_fixes(args["root"], args["fixes"])
    if name == "make_svg":
        return str(save_svg(args["title"], args["spec"]))
    if plugins.has(name):
        return plugins.call(name, args)
    raise ValueError(f"неизвестный инструмент: {name}")


def run(client, prompt, context="", max_steps=MAX_STEPS):
    log, history, ctx = [], [], context
    protocol = build_protocol()
    for step in range(max_steps):
        raw = client.ask(
            prompt if step == 0 else "Продолжай, наблюдение выше.",
            system=protocol,
            context=ctx,
            history=history,
        )
        obj = parse_json_block(raw)
        if not obj:
            salv = _salvage_save(raw)
            if salv and salv["fmt"] in SAVERS:
                try:
                    path = SAVERS[salv["fmt"]](salv["title"], salv["content"])
                    return (
                        f"Файл сохранён: {path}\n(ответ модели обрезался, вызов восстановлен)",
                        log + [f"[salvage] save_file -> {path}"],
                    )
                except Exception as e:
                    return f"Не удалось сохранить файл: {e}", log
            return raw, log + ["(ответ не JSON — цикл остановлен)"]
        if "final" in obj:
            return obj["final"], log
        name, args = obj.get("tool"), obj.get("args", {})
        try:
            obs = _exec(name, args)
        except Exception as e:
            obs = f"ошибка: {e}"
        log.append(f"[{step + 1}] {name} -> {str(obs)[:200]}")
        history.append((prompt if step == 0 else f"шаг {step}", raw))
        ctx = (ctx + f"\n\nНаблюдение {name}: {str(obs)[:OBS_LIMIT]}")[-6000:]
    return "Лимит шагов исчерпан.\n" + "\n".join(log), log
