import os
from pathlib import Path

os.environ["OBSIDIAN_VAULT"] = str(Path("data/tmp/vault"))

from core.tools.obsidian_reader import list_notes, search_notes

print("Заметки:", [p.name for p in list_notes()])
print("Поиск 'ollama':", [p.name for p, _ in search_notes("ollama")])
