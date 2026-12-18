import re
import zipfile
from datetime import date
from pathlib import Path

from docx import Document
from fpdf import FPDF
from fpdf.enums import XPos, YPos
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from pptx import Presentation
from pptx.util import Pt

from core.paths import DATA_DIR

EXPORT_DIR = DATA_DIR / "export"
_FONTS = [
    Path(r"C:\Windows\Fonts") / n
    for n in ("arial.ttf", "segoeui.ttf", "calibri.ttf", "times.ttf")
]


def _safe_name(title: str) -> str:
    name = "".join(c if c.isalnum() or c in " -_." else "_" for c in title).strip()
    return name or "export"


def _out(title: str, ext: str) -> Path:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    return EXPORT_DIR / f"{_safe_name(title)}.{ext}"


def save_md(title: str, content: str) -> Path:
    path = _out(title, "md")
    path.write_text(content, encoding="utf-8")
    return path


def save_docx(title: str, content: str) -> Path:
    doc = Document()
    doc.add_heading(title, level=1)
    for line in content.splitlines():
        if line.startswith("# "):
            doc.add_heading(line[2:].strip(), level=2)
        elif line.startswith("- "):
            doc.add_paragraph(line[2:].strip(), style="List Bullet")
        elif line.strip():
            doc.add_paragraph(line)
    path = _out(title, "docx")
    doc.save(path)
    return path


def _table_rows(content: str) -> list[list[str]]:
    rows = []
    for line in content.splitlines():
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if cells and all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                continue
            rows.append(cells)
    return rows


def save_xlsx(title: str, content: str) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = _safe_name(title)[:31]
    rows = _table_rows(content)
    has_header = bool(rows)
    if not rows:
        rows = [[line] for line in content.splitlines() if line.strip()] or [
            ["(пусто)"]
        ]
    for r, row in enumerate(rows, start=1):
        for c, val in enumerate(row, start=1):
            cell = ws.cell(row=r, column=c, value=val)
            if r == 1 and has_header:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill(patternType="solid", fgColor="1F6FEB")
    for c in range(1, max(len(r) for r in rows) + 1):
        width = max((len(str(r[c - 1])) for r in rows if len(r) >= c), default=8)
        ws.column_dimensions[get_column_letter(c)].width = min(max(width + 2, 10), 60)
    ws.freeze_panes = "A2"
    path = _out(title, "xlsx")
    wb.save(path)
    return path


def _sections(content: str) -> list[dict]:
    sections, current = [], None
    for line in content.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("#"):
            current = {"title": s.lstrip("#").strip(), "lines": []}
            sections.append(current)
        else:
            if current is None:
                current = {"title": "Обзор", "lines": []}
                sections.append(current)
            current["lines"].append(s[2:].strip() if s.startswith("- ") else s)
    return sections


def save_pptx(title: str, content: str) -> Path:
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = title
    slide.placeholders[1].text = f"KB Hub · {date.today():%d.%m.%Y}"
    for sec in _sections(content) or [{"title": title, "lines": content.splitlines()}]:
        for i in range(0, max(len(sec["lines"]), 1), 6):
            chunk = sec["lines"][i : i + 6] or ["(пусто)"]
            s = prs.slides.add_slide(prs.slide_layouts[1])
            s.shapes.title.text = (
                sec["title"] if i == 0 else f"{sec['title']} (продолжение)"
            )
            body = s.placeholders[1].text_frame
            body.clear()
            for j, line in enumerate(chunk):
                p = body.paragraphs[0] if j == 0 else body.add_paragraph()
                p.text = line
                p.font.size = Pt(20)
    path = _out(title, "pptx")
    prs.save(path)
    return path


def save_pdf(title: str, content: str) -> Path:
    font = next((p for p in _FONTS if p.exists()), None)
    if font is None:
        raise RuntimeError("Не найден TTF-шрифт с кириллицей в C:\\Windows\\Fonts")
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.add_font("KB", "", str(font))
    pdf.add_font("KB", "B", str(font))
    pdf.set_font("KB", "B", 16)
    pdf.multi_cell(0, 10, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("KB", "", 11)
    for line in content.splitlines():
        s = line.strip()
        if not s:
            pdf.ln(3)
        elif s.startswith("#"):
            pdf.set_font("KB", "B", 13)
            pdf.multi_cell(
                0, 7, s.lstrip("#").strip(), new_x=XPos.LMARGIN, new_y=YPos.NEXT
            )
            pdf.set_font("KB", "", 11)
        else:
            pdf.multi_cell(
                0,
                6,
                "• " + s[2:] if s.startswith("- ") else s,
                new_x=XPos.LMARGIN,
                new_y=YPos.NEXT,
            )
    path = _out(title, "pdf")
    pdf.output(str(path))
    return path


def save_transcript(history, fmt="md", title="chat_export", dest=None) -> Path:
    lines = []
    for i, (q, a) in enumerate(history, 1):
        if fmt == "md":
            lines.append(f"## Вопрос {i}\n{q}\n\n## Ответ {i}\n{a}\n")
        else:
            lines.append(f"ВОПРОС {i}:\n{q}\n\nОТВЕТ {i}:\n{a}\n")
    body = "\n".join(lines)
    if fmt == "md":
        body = "# Чат KB Hub\n\n" + body
    if dest is None:
        path = _out(title, fmt)
    else:
        dest = Path(dest)
        dest.mkdir(parents=True, exist_ok=True)
        path = dest / f"{_safe_name(title)}.{fmt}"
    path.write_text(body, encoding="utf-8")
    return path


def save_zip(title: str, paths) -> Path:
    path = _out(title, "zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for p in paths:
            z.write(p, Path(p).name)
    return path
