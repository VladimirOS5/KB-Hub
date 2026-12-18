import zipfile
from pathlib import Path

MAX_FILES = 200
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 МБ на файл
MAX_TOTAL_SIZE = 50 * 1024 * 1024  # 50 МБ суммарно
TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".py",
    ".json",
    ".csv",
    ".html",
    ".css",
    ".js",
    ".sql",
    ".yml",
    ".yaml",
    ".xml",
    ".log",
    ".ini",
    ".cfg",
    ".toml",
}


def _unsafe(name: str) -> bool:
    return ".." in name or name.startswith(("/", "\\"))


def list_archive(zip_path) -> list[dict]:
    with zipfile.ZipFile(zip_path) as z:
        return [
            {"name": i.filename, "size": i.file_size}
            for i in z.infolist()
            if not i.is_dir()
        ][:MAX_FILES]


def read_text(zip_path, name: str) -> str:
    if _unsafe(name):
        raise ValueError("Небезопасный путь")
    with zipfile.ZipFile(zip_path) as z:
        info = z.getinfo(name)
        if info.file_size > MAX_FILE_SIZE:
            raise ValueError("Файл слишком большой")
        return z.read(info).decode("utf-8", errors="replace")


def extract_texts(zip_path) -> dict[str, str]:
    result, total = {}, 0
    with zipfile.ZipFile(zip_path) as z:
        for i in [x for x in z.infolist() if not x.is_dir()][:MAX_FILES]:
            if (
                _unsafe(i.filename)
                or Path(i.filename).suffix.lower() not in TEXT_EXTENSIONS
            ):
                continue
            if i.file_size > MAX_FILE_SIZE or total + i.file_size > MAX_TOTAL_SIZE:
                continue
            result[i.filename] = z.read(i).decode("utf-8", errors="replace")
            total += i.file_size
    return result
