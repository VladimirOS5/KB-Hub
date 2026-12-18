from core.tools.file_factory import save_md, save_docx, save_xlsx, save_pptx, save_pdf

content = (
    "# Заголовок\n- пункт 1\n- пункт 2\nОбычный текст.\n\n"
    "| Колонка | Значение |\n|---|---|\n| RAM | 8 ГБ |\n| Модель | qwen2.5:3b |"
)
for fn in (save_md, save_docx, save_xlsx, save_pptx, save_pdf):
    p = fn("Тест экспорта", content)
    print(fn.__name__, "->", p, p.exists())
