import base64
import json
from pathlib import Path

import pymupdf
from docx import Document
from openpyxl import load_workbook
from pptx import Presentation

from core.tools.zip_reader import extract_texts

TEXT_EXT = {
    ".txt",
    ".md",
    ".json",
    ".csv",
    ".py",
    ".js",
    ".html",
    ".css",
    ".sql",
    ".yml",
    ".yaml",
    ".xml",
    ".log",
    ".ini",
    ".cfg",
    ".toml",
}
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
MAX_CHARS = 4000
SCAN_THRESHOLD = 40
MAX_SCAN_PAGES = 3


def read_file(path, max_chars=MAX_CHARS) -> dict:
    p = Path(path)
    ext = p.suffix.lower()
    out = {"name": p.name, "text": "", "images": []}
    if ext in IMG_EXT:
        out["images"].append(base64.b64encode(p.read_bytes()).decode())
    elif ext == ".pdf":
        with pymupdf.open(p) as doc:
            texts, scans = [], []
            for page in doc:
                t = page.get_text().strip()
                if len(t) >= SCAN_THRESHOLD:
                    texts.append(t)
                elif len(scans) < MAX_SCAN_PAGES:
                    pix = page.get_pixmap(dpi=150)
                    scans.append(base64.b64encode(pix.tobytes("png")).decode())
            out["text"] = "\n".join(texts)[:max_chars]
            out["images"] = scans
    elif ext == ".docx":
        out["text"] = "\n".join(x.text for x in Document(p).paragraphs)[:max_chars]
    elif ext == ".xlsx":
        wb = load_workbook(p, read_only=True, data_only=True)
        rows = [
            " | ".join("" if c is None else str(c) for c in row)
            for ws in wb.worksheets
            for row in ws.iter_rows(values_only=True)
        ]
        out["text"] = "\n".join(rows)[:max_chars]
    elif ext == ".pptx":
        prs = Presentation(p)
        out["text"] = "\n".join(
            sh.text for sl in prs.slides for sh in sl.shapes if sh.has_text_frame
        )[:max_chars]
    elif ext == ".zip":
        out["text"] = "\n\n".join(
            f"--- {n} ---\n{t}" for n, t in extract_texts(p).items()
        )[:max_chars]
    elif ext in TEXT_EXT:
        raw = p.read_text(encoding="utf-8", errors="replace")
        if ext == ".json":
            try:
                raw = json.dumps(json.loads(raw), ensure_ascii=False, indent=2)
            except Exception:
                pass
        out["text"] = raw[:max_chars]
    else:
        raise ValueError(f"Неподдерживаемый формат: {ext}")
    return out
