from pathlib import Path
from core.tools.obsidian_writer import save_note

vault = Path("data/tmp/vault")
vault.mkdir(parents=True, exist_ok=True)
p1 = save_note(
    "Ollama",
    "Локальный запуск моделей.",
    kind="link",
    url="https://ollama.com",
    vault=vault,
)
p2 = save_note(
    "Методичка по QA", "Конспект книги.", kind="book", source="JetBrains", vault=vault
)
p3 = save_note("Идея", "Текст идеи.", vault=vault)
for p in (p1, p2, p3):
    print(p, p.exists())
print("---\n" + p1.read_text(encoding="utf-8"))
