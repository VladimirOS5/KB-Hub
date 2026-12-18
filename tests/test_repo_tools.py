from pathlib import Path

from core.orchestrator import parse_fixes, parse_transcript
from core.tools.file_factory import save_transcript
from core.tools.repo_tools import apply_fixes, list_code_files, read_repo

root = Path("data/tmp/repo")
(root / "pkg").mkdir(parents=True, exist_ok=True)
(root / "pkg" / "bug.py").write_text(
    "def add(a, b)\n    return a + b\n", encoding="utf-8"
)
print("Файлы:", [str(p.relative_to(root)) for p in list_code_files(root)])
print("Контекст:", read_repo(root)[:100])
print(
    "Diff:\n",
    apply_fixes(
        root,
        [{"file": "pkg/bug.py", "new_content": "def add(a, b):\n    return a + b\n"}],
    ),
)
print("Исправлено:", (root / "pkg" / "bug.py").read_text(encoding="utf-8").strip())
p = save_transcript([("Что такое RAG?", "RAG — поиск + генерация.")], "md")
print("Транскрипт:", p)
print("Парс:", parse_transcript(p.read_text(encoding="utf-8")))
print(
    "parse_fixes:", parse_fixes('текст [{"file": "a.py", "new_content": "x=1"}] конец')
)
