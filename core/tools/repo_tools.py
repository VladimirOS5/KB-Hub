import difflib
import logging
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from core.paths import DATA_DIR

log = logging.getLogger("kb_hub.repo")

CODE_EXT = {
    ".py",
    ".js",
    ".ts",
    ".jsx",
    ".tsx",
    ".html",
    ".css",
    ".sql",
    ".json",
    ".md",
    ".yml",
    ".yaml",
    ".toml",
    ".ini",
    ".cfg",
}
SKIP_DIRS = {
    ".git",
    "venv",
    ".venv",
    "node_modules",
    "__pycache__",
    "data",
    ".idea",
    ".vscode",
    "dist",
    "build",
}
MAX_CHARS = 12000
BACKUP_DIR = DATA_DIR / "backups"


def list_code_files(root) -> list[Path]:
    root = Path(root)
    return [
        p
        for p in sorted(root.rglob("*"))
        if p.is_file()
        and p.suffix.lower() in CODE_EXT
        and not any(part in SKIP_DIRS for part in p.parts)
    ]


def read_repo(root, max_chars=MAX_CHARS) -> str:
    root = Path(root)
    files = list_code_files(root)
    parts = [
        "--- Дерево файлов ---\n" + "\n".join(str(p.relative_to(root)) for p in files)
    ]
    total = len(parts[0])
    for p in files:
        try:
            t = p.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            log.warning("Файл %s не читается: %s", p.name, e)
        else:
            block = f"--- Файл: {p.relative_to(root)} ---\n{t}"
            if total + len(block) > max_chars:
                break
            parts.append(block)
            total += len(block)
    return "\n\n".join(parts)


def git_summary(root) -> str:
    try:
        st = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        ).stdout
        df = subprocess.run(
            ["git", "diff"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        ).stdout
        return f"--- git status ---\n{st}\n--- git diff ---\n{df[:4000]}"
    except (OSError, subprocess.SubprocessError) as e:
        log.warning("git недоступен: %s", e)
        return ""


def apply_fixes(root, fixes) -> str:
    root = Path(root).resolve()
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    diffs = []
    for f in fixes:
        rel, new = f.get("file", ""), f.get("new_content")
        if not rel or not isinstance(new, str):
            continue
        p = (root / rel).resolve()
        if not p.is_relative_to(root) or p.suffix.lower() not in CODE_EXT:
            continue
        old = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
        if old == new:
            continue
        if p.exists():
            shutil.copy2(p, BACKUP_DIR / f"{stamp}_{p.name}")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(new, encoding="utf-8")
        diffs.append(
            "".join(
                difflib.unified_diff(
                    old.splitlines(True),
                    new.splitlines(True),
                    fromfile=f"a/{rel}",
                    tofile=f"b/{rel}",
                )
            )
        )
    return "\n".join(diffs) or "(изменений нет)"
