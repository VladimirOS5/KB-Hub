from pathlib import Path

from docx import Document

from core.tools.file_reader import read_file

tmp = Path("data/tmp")
tmp.mkdir(parents=True, exist_ok=True)
(tmp / "a.txt").write_text("Привет из txt", encoding="utf-8")
(tmp / "a.json").write_text('{"b": 1}', encoding="utf-8")
d = Document()
d.add_paragraph("Привет из docx")
d.save(tmp / "a.docx")
for n in ("a.txt", "a.json", "a.docx"):
    r = read_file(tmp / n)
    print(n, "->", r["text"][:40], "| картинок:", len(r["images"]))
