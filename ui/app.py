import base64
import json
import logging
import os
import sys
import threading
import time
import uuid
from pathlib import Path
from tkinter import filedialog

import webview

from core import agent, db, plugins
from core.ai_client import OllamaClient
from core.orchestrator import (
    ANALYZE_PROMPT,
    SPEC_PROMPT,
    VISUAL_PROMPT,
    detect_design,
    detect_format,
    detect_image,
    detect_visual,
    parse_fixes,
    parse_json_block,
    parse_transcript,
    verify_with_sources,
    wants_conversion,
    wants_processing,
)
from core.paths import DATA_DIR, WEB_DIR
from core.tools import chart_factory, global_search, library_rag, net_tools
from core.tools.design_factory import save_svg
from core.tools.file_factory import (
    save_docx,
    save_md,
    save_pdf,
    save_pptx,
    save_transcript,
    save_xlsx,
    save_zip,
)
from core.tools.file_reader import read_file
from core.tools.image_gen import generate as gen_image
from core.tools.obsidian_reader import MAX_CHARS, search_notes
from core.tools.obsidian_writer import save_note
from core.tools.repo_tools import apply_fixes, git_summary, read_repo

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("kb_hub")

SETTINGS_PATH = DATA_DIR / "settings.json"
EXPORTS = {
    "MD": save_md,
    "DOCX": save_docx,
    "XLSX": save_xlsx,
    "PPTX": save_pptx,
    "PDF": save_pdf,
}
KINDS = {"Заметка": "note", "Ссылка": "link", "Книга": "book"}
VISION_MODEL = os.getenv("VISION_MODEL", "qwen3-vl:8b")
CHAT_MODEL = os.getenv("CHAT_MODEL", "qwen3.7:9b")
CODE_MODEL = os.getenv("CODE_MODEL", "qwen2.5-coder:7b")
THINK_MODEL = os.getenv("THINK_MODEL", "deepseek-r1:7b")
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
CODE_WORDS = (
    "код",
    "функци",
    "баг",
    "скрипт",
    "рефактор",
    "дебаг",
    "python",
    "javascript",
    "java",
    "c#",
    "sql",
    "api",
    "класс",
    "метод",
)
THINK_WORDS = (
    "реши",
    "докажи",
    "математ",
    "логик",
    "рассуж",
    "головолом",
    "задач",
    "теорем",
)
DEFAULT_SETTINGS = {
    "autostart": False,
    "to_tray": True,
    "sound": True,
    "image_backend": os.getenv("IMAGE_BACKEND", "off"),
}


def pick_model(prompt, files, available):
    low = prompt.lower()
    if files and any(p.suffix.lower() in IMG_EXT for p in files):
        want = VISION_MODEL
    elif any(w in low for w in CODE_WORDS):
        want = CODE_MODEL
    elif any(w in low for w in THINK_WORDS):
        want = THINK_MODEL
    else:
        want = CHAT_MODEL
    return want if want in available else None


def load_settings() -> dict:
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    if SETTINGS_PATH.exists():
        try:
            return {
                **DEFAULT_SETTINGS,
                **json.loads(SETTINGS_PATH.read_text(encoding="utf-8")),
            }
        except Exception as e:
            log.warning("settings.json повреждён, использую дефолт: %s", e)
    return dict(DEFAULT_SETTINGS)


def save_settings(s: dict):
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_PATH.write_text(
        json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def set_autostart(on: bool):
    try:
        import winreg

        exe = (
            f'"{sys.executable}"'
            if getattr(sys, "frozen", False)
            else f'"{sys.executable}" "{Path("main.py").resolve()}"'
        )
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE,
        )
        if on:
            winreg.SetValueEx(key, "KBHub", 0, winreg.REG_SZ, exe)
        else:
            try:
                winreg.DeleteValue(key, "KBHub")
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
    except Exception as e:
        log.warning("Автозапуск не изменён: %s", e)


class Api:
    def __init__(self):
        self.client = OllamaClient()
        self.settings = load_settings()
        self.history = []
        self.files = []
        self.last_answer = ""
        self.jobs = {}
        self._window = None
        plugins.load_plugins()

    def state(self):
        try:
            models = self.client.list_models()
        except Exception:
            models = [self.client.model]
        return {
            "models": models,
            "model": self.client.model,
            "settings": self.settings,
            "history": self.history,
            "files": [p.name for p in self.files],
        }

    def set_settings(self, s):
        self.settings.update(s)
        save_settings(self.settings)
        set_autostart(self.settings.get("autostart", False))
        os.environ["IMAGE_BACKEND"] = self.settings.get("image_backend", "off")
        return self.settings

    def attach(self):
        paths = filedialog.askopenfilenames(title="Выбери файлы")
        if paths:
            self.files = [Path(p) for p in paths]
        return [p.name for p in self.files]

    def clear_files(self):
        self.files = []
        return []

    def start(self, task, *args):
        if task == "repo":
            model = args[0] if args else self.client.model
            root = filedialog.askdirectory(title="Папка проекта")
            if not root:
                return ""
            args = (Path(root), model)
            title = f"Анализ проекта {Path(root).name}"
        elif task == "obs":
            title = f"Поиск Obsidian: {str(args[0])[:30]}" if args else "Поиск Obsidian"
        elif task == "gsearch":
            title = f"Поиск: {str(args[0])[:30]}" if args else "Поиск"
        else:
            title = str(args[0])[:40] if args else task
        jid = uuid.uuid4().hex
        self.jobs[jid] = {"status": "running", "title": title, "created": time.time()}
        threading.Thread(
            target=self._work, args=(jid, task, *args), daemon=True
        ).start()
        return jid

    def poll(self, jid):
        return self.jobs.get(jid, {"status": "error", "error": "задача не найдена"})

    def tasks(self):
        return [
            {"id": k, **v}
            for k, v in sorted(
                self.jobs.items(), key=lambda kv: -kv[1].get("created", 0)
            )
        ]

    def skills(self):
        return plugins.list_skills()

    def gsearch(self, q, web=False):
        return global_search.search_all(q, history=self.history, web=web)

    def chats(self):
        d = DATA_DIR / "chats"
        d.mkdir(parents=True, exist_ok=True)
        return [p.name for p in sorted(d.glob("*.md"), reverse=True)]

    def new_chat(self):
        if self.history:
            from datetime import datetime

            save_transcript(
                self.history,
                "md",
                title=f"chat_{datetime.now():%Y%m%d_%H%M%S}",
                dest=DATA_DIR / "chats",
            )
        self.history = []
        return []

    def load_chat(self, name):
        p = DATA_DIR / "chats" / name
        pairs = (
            parse_transcript(p.read_text(encoding="utf-8", errors="replace"))
            if p.exists()
            else []
        )
        self.history = pairs
        return pairs

    def rename_chat(self, old, new):
        d = DATA_DIR / "chats"
        src = d / old
        if not src.exists() or not new.strip():
            return {"error": "нечего переименовывать"}
        safe = (
            "".join(c if c.isalnum() or c in " -_." else "_" for c in new.strip())
            or "chat"
        )
        dst = d / f"{safe}.md"
        if dst.exists() and dst != src:
            return {"error": "имя уже занято"}
        src.rename(dst)
        return {"name": dst.name}

    def delete_chat(self, name):
        p = DATA_DIR / "chats" / name
        if p.exists():
            p.unlink()
        return {"ok": True}

    def _work(self, jid, task, *args):
        try:
            if task == "ask":
                res = self._ask_work(
                    args[0],
                    args[1],
                    on_stream=lambda t: self.jobs[jid].update(partial=t),
                )
            elif task == "repo":
                res = self._repo_work(args[0], args[1])
            elif task == "obs":
                res = {
                    "items": [
                        {"name": p.stem, "text": t[:300]}
                        for p, t in search_notes(args[0])
                    ]
                }
            elif task == "gsearch":
                web = args[1] if len(args) > 1 else False
                res = {
                    "groups": global_search.search_all(
                        args[0], history=self.history, web=web
                    )
                }
            else:
                res = {"error": "неизвестная задача"}
            self.jobs[jid] = {"status": "done", "finished": time.time(), **res}
        except Exception as e:
            log.exception("фоновая задача")
            self.jobs[jid] = {
                "status": "error",
                "error": str(e),
                "finished": time.time(),
            }

    def _ask_work(self, prompt, opts, on_stream=None):
        parts, images = [], []
        for p in self.files:
            try:
                r = read_file(p)
                if r["text"]:
                    parts.append(f"--- Файл: {r['name']} ---\n{r['text']}")
                images += r["images"]
            except Exception as e:
                parts.append(f"--- Файл {p.name}: ошибка чтения ({e}) ---")
        if opts.get("obs"):
            try:
                parts += [
                    f"--- Заметка: {p.stem} ---\n{t[:MAX_CHARS]}"
                    for p, t in search_notes(prompt)
                ]
            except Exception as e:
                log.warning("Obsidian: %s", e)
        if opts.get("style"):
            parts += [
                f"--- Стиль: {x['name']} ---\n{x['text']}"
                for x in library_rag.style_excerpts(prompt)
            ]
        ctx = "\n\n".join(parts)[:8000]
        chosen = opts.get("model", self.client.model)
        if images:
            model = VISION_MODEL
        elif chosen == "auto":
            try:
                avail = self.client.list_models()
            except Exception:
                avail = []
            model = pick_model(prompt, self.files, avail) or self.client.model
        else:
            model = chosen
        self.client.model = model
        system = VISUAL_PROMPT if detect_visual(prompt) else ""
        if opts.get("verify"):
            res = verify_with_sources(self.client, prompt)
            self.last_answer = res["final"]
            self.history.append((prompt, res["final"]))
            self._log(model, prompt, res["final"])
            return {
                "text": res["final"],
                "sources": res["sources"],
                "info": f"Проверено по {len(res['sources'])} источникам",
            }
        if opts.get("agent"):
            text, steps = agent.run(self.client, prompt, context=ctx)
            self.last_answer = text
            self.history.append((prompt, text))
            self._log(model, prompt, text)
            return {
                "text": text,
                "steps": steps,
                "info": f"Агент · шагов: {len(steps)}",
            }
        if detect_image(prompt):
            try:
                path = gen_image(prompt, prompt[:30])
                data = base64.b64encode(path.read_bytes()).decode()
                self.last_answer = f"Изображение: {path}"
                return {
                    "text": self.last_answer,
                    "image": str(path),
                    "image_b64": data,
                    "info": "Изображение готово",
                }
            except Exception as e:
                return {"error": f"Генерация: {e}"}
        hist = [(q, a[:600]) for q, a in self.history[-3:]]
        saved = ""
        if detect_design(prompt) and wants_conversion(prompt):
            spec = parse_json_block(
                self.client.ask(SPEC_PROMPT + "\nЗапрос: " + prompt, history=hist)
            )
            if spec:
                path = save_svg(prompt[:30], spec)
                text = f"SVG-макет: {path} (импорт в Figma/Lunacy)"
                saved = str(path)
            else:
                text = "Модель не вернула JSON спеки"
        else:
            fmt = detect_format(prompt) if wants_conversion(prompt) else None
            if fmt == "zip":
                if not self.files:
                    return {"error": "Для архива прикрепи файлы"}
                path = save_zip(prompt[:30], self.files)
                text = f"Архив: {path}"
                saved = str(path)
            elif fmt == "svg":
                text = "Для SVG используй запрос «сделай макет ...»"
            elif fmt:
                title = self.files[0].stem if self.files else prompt[:30]
                if self.files:
                    full = []
                    for p in self.files:
                        try:
                            full.append(read_file(p, max_chars=10**9)["text"])
                        except Exception as e:
                            log.warning("Полное чтение %s не удалось: %s", p.name, e)
                    source = "\n\n".join(t for t in full if t)
                    if wants_processing(prompt):
                        text = self.client.ask(
                            prompt,
                            system=system,
                            context=source[:8000],
                            history=hist,
                            images=images or None,
                        )
                    elif source.strip():
                        text = source
                    else:
                        text = self.client.ask(
                            "Извлеки весь текст с изображений дословно.", images=images
                        )
                else:
                    text = self.client.ask(prompt, system=system, history=hist)
                path = EXPORTS[fmt](title, text)
                saved = str(path)
            else:
                if on_stream and not images and hasattr(self.client, "ask_stream"):
                    buf = []
                    for i, piece in enumerate(
                        self.client.ask_stream(
                            prompt, system=system, context=ctx, history=hist
                        )
                    ):
                        buf.append(piece)
                        if i % 8 == 0:
                            on_stream("".join(buf))
                    text = "".join(buf)
                    on_stream(text)
                else:
                    text = self.client.ask(
                        prompt,
                        system=system,
                        context=ctx,
                        history=hist,
                        images=images or None,
                    )
        self.last_answer = text
        self.history.append((prompt, text))
        self._log(model, prompt, text)
        return {
            "text": text,
            "info": f"Готово · {model}" + (f" · {saved}" if saved else ""),
        }

    def _log(self, model, prompt, text):
        try:
            db.save_chat(model, prompt, text)
        except Exception as e:
            log.warning("Журнал: %s", e)

    def _repo_work(self, root, model):
        self.client.model = model
        ctx = read_repo(root) + "\n\n" + git_summary(root)
        text = self.client.ask(ANALYZE_PROMPT, context=ctx[:12000])
        fixes = parse_fixes(text)
        if fixes:
            text += (
                "\n\n--- Правки применены (бэкапы в data/backups) ---\n"
                + apply_fixes(root, fixes)
            )
        self.history.append((f"Анализ {root.name}", text))
        return {"text": text, "info": f"Правок: {len(fixes or [])}"}

    def export(self, fmt):
        if not self.last_answer:
            return {"error": "Нет ответа"}
        try:
            if fmt == "ZIP":
                if not self.files:
                    return {"error": "Нет прикреплённых файлов для zip"}
                path = save_zip("export", self.files)
            else:
                title = self.history[-1][0][:30] if self.history else "Ответ"
                path = EXPORTS[fmt](title, self.last_answer)
            return {"path": str(path)}
        except Exception as e:
            return {"error": str(e)}

    def export_visual(self, kind, spec_json, fmt):
        try:
            spec = json.loads(spec_json) if isinstance(spec_json, str) else spec_json
            title = str(spec.get("title", kind))[:30] or kind
            if kind == "chart":
                path = (
                    chart_factory.save_chart_png(spec, title)
                    if fmt == "PNG"
                    else chart_factory.save_chart_svg(spec, title)
                )
            elif kind == "drawing":
                path = save_svg(title, spec)
            elif kind == "table":
                path = (
                    chart_factory.save_table_xlsx(spec, title)
                    if fmt == "XLSX"
                    else save_md(title, chart_factory.table_to_md(spec))
                )
            else:
                return {"error": "неподдерживаемый блок"}
            return {"path": str(path)}
        except Exception as e:
            return {"error": str(e)}

    def export_chat(self, fmt):
        if not self.history:
            return {"error": "История пуста"}
        try:
            return {"path": str(save_transcript(self.history, fmt))}
        except Exception as e:
            return {"error": str(e)}

    def import_chat(self):
        p = filedialog.askopenfilename(
            title="Файл чата", filetypes=[("Markdown/TXT", "*.md *.txt")]
        )
        if not p:
            return {"count": 0}
        pairs = parse_transcript(Path(p).read_text(encoding="utf-8", errors="replace"))
        self.history = pairs
        return {"count": len(pairs)}

    def obsidian_save(self, kind):
        if not self.last_answer:
            return {"error": "Нет ответа"}
        try:
            title = self.history[-1][0][:40] if self.history else "Заметка"
            path = save_note(title, self.last_answer, kind=KINDS.get(kind, "note"))
            return {"path": str(path)}
        except Exception as e:
            return {"error": str(e)}

    def obsidian_search(self, q):
        try:
            return [{"name": p.stem, "text": t[:300]} for p, t in search_notes(q)]
        except Exception as e:
            return {"error": str(e)}

    def search_web(self, q):
        return net_tools.search(q, 5)

    def hide(self):
        if self._window:
            self._window.hide()

    def quit(self):
        if self._window:
            self._window.destroy()


def _tray(api, window):
    try:
        import pystray
        from PIL import Image, ImageDraw
    except ImportError:
        log.warning("pystray/Pillow не установлены — трей выключен")
        return
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse(
        (6, 6, 58, 58), fill=(10, 26, 34, 255), outline=(25, 227, 194, 255), width=3
    )
    d.ellipse((22, 22, 42, 42), fill=(25, 227, 194, 255))
    icon = pystray.Icon(
        "KBHub",
        img,
        "KB Hub",
        menu=pystray.Menu(
            pystray.MenuItem("Открыть", lambda: window.show()),
            pystray.MenuItem("Выход", lambda: (icon.stop(), window.destroy())),
        ),
    )
    icon.run()


def run():
    api = Api()
    window = webview.create_window(
        "KB Hub",
        str(WEB_DIR / "index.html"),
        js_api=api,
        width=1280,
        height=840,
        min_size=(980, 640),
        background_color="#1d0a02",
    )
    api._window = window

    def on_closing():
        if api.settings.get("to_tray", True):
            threading.Timer(0.05, window.hide).start()
            return False
        return True

    window.events.closing += on_closing
    threading.Thread(target=_tray, args=(api, window), daemon=True).start()
    webview.start()
