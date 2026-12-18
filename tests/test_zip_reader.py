import zipfile
from pathlib import Path
from core.tools.zip_reader import list_archive, read_text, extract_texts

tmp = Path("data/tmp")
tmp.mkdir(parents=True, exist_ok=True)
zp = tmp / "test.zip"
with zipfile.ZipFile(zp, "w") as z:
    z.writestr("notes/readme.md", "# Привет\nТекст из архива.")
    z.writestr("code/main.py", "print('hello')")
    z.writestr("image.png", b"\x89PNG...")

print("Состав:", list_archive(zp))
print("read_text:", read_text(zp, "notes/readme.md"))
print("Извлечено:", list(extract_texts(zp).keys()))
