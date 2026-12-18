import json
import re

from core.tools import net_tools

FORMAT_WORDS = {
    "docx": ("docx", "word", "ворд", "докс"),
    "xlsx": ("xlsx", "excel", "эксель", "таблиц"),
    "pptx": ("pptx", "powerpoint", "презентац", "слайд"),
    "pdf": ("pdf", "пдф"),
    "md": ("markdown", "маркдаун", "в md", ".md"),
    "zip": ("zip", "зип", "архив"),
    "svg": ("svg", "свг"),
}
ACTION_WORDS = (
    "сдела",
    "созда",
    "конвертир",
    "преврат",
    "перевед",
    "преобраз",
    "сохран",
    "оформ",
    "нужно",
    "хочу",
    "нарису",
    "сгенерируй",
)
PROCESS_WORDS = (
    "перескажи",
    "суммар",
    "конспект",
    "сократи",
    "перепиши",
    "проанализируй",
    "выжимк",
    "расширь",
)
DESIGN_WORDS = ("figma", "фигма", "lunacy", "лунаси", "макет", "svg", "свг")
IMAGE_WORDS = ("картинк", "изображен", "фото", "нарисуй", "сгенерируй картинк")

SPEC_PROMPT = (
    'Опиши макет как JSON: {"width":800,"height":600,"bg":"#FFFFFF","items":['
    '{"type":"rect","x":0,"y":0,"w":100,"h":40,"r":8,"fill":"#1F6FEB"},'
    '{"type":"text","x":10,"y":30,"size":16,"fill":"#111111","text":"..."},'
    '{"type":"circle","cx":50,"cy":50,"r":25,"fill":"#3FB950"}]}. '
    "Ответь ТОЛЬКО JSON, без пояснений."
)
ANALYZE_PROMPT = (
    "Ты senior-ревьюер кода. Изучи проект из контекста. "
    "1) Кратко перечисли ошибки и риски. "
    "2) Затем одним блоком верни JSON-массив правок: "
    '[{"file":"относительный/путь.py","new_content":"полный исправленный текст файла"}]. '
    "Если правок нет — []. Не выдумывай файлы, которых нет в дереве."
)


def detect_format(text: str):
    low = text.lower()
    for fmt, words in FORMAT_WORDS.items():
        if any(w in low for w in words):
            return fmt
    return None


def wants_conversion(text: str) -> bool:
    return any(w in text.lower() for w in ACTION_WORDS)


def wants_processing(text: str) -> bool:
    return any(w in text.lower() for w in PROCESS_WORDS)


def detect_design(text: str) -> bool:
    return any(w in text.lower() for w in DESIGN_WORDS)


def detect_image(text: str) -> bool:
    low = text.lower()
    return any(w in low for w in IMAGE_WORDS) and not detect_design(text)


def parse_json_block(text: str):
    s, e = text.find("{"), text.rfind("}")
    if s == -1 or e <= s:
        return None
    try:
        obj = json.loads(text[s : e + 1])
        return obj if isinstance(obj, dict) else None
    except Exception:
        return None


def parse_fixes(text: str):
    s, e = text.find("["), text.rfind("]")
    if s == -1 or e <= s:
        return None
    try:
        arr = json.loads(text[s : e + 1])
    except Exception:
        return None
    if not isinstance(arr, list):
        return None
    ok = [
        f
        for f in arr
        if isinstance(f, dict)
        and f.get("file")
        and isinstance(f.get("new_content"), str)
    ]
    return ok or None


def parse_transcript(text: str) -> list[tuple[str, str]]:
    pairs = re.findall(
        r"## Вопрос \d+\n(.*?)\n\n## Ответ \d+\n(.*?)(?=\n## Вопрос |\Z)",
        text,
        re.DOTALL,
    )
    if not pairs:
        pairs = re.findall(
            r"ВОПРОС \d+:\n(.*?)\n\nОТВЕТ \d+:\n(.*?)(?=\nВОПРОС |\Z)", text, re.DOTALL
        )
    return [(q.strip(), a.strip()) for q, a in pairs]


def verify_with_sources(client, prompt: str) -> dict:
    sources = net_tools.search(prompt, 3)
    cards = []
    for s in sources:
        text = net_tools.fetch_text(s["url"])
        if not text:
            continue
        answer = client.ask(
            f"Вопрос: {prompt}\nОтветь кратко строго по источнику.",
            context=f"--- {s['title']} ---\n{text}",
        )
        cards.append(
            {
                "title": s["title"],
                "url": s["url"],
                "snippet": text[:220],
                "answer": answer,
            }
        )
    if not cards:
        return {"sources": [], "final": client.ask(prompt)}
    joined = "\n\n".join(
        f"[{i+1}] {c['title']}: {c['answer']}" for i, c in enumerate(cards)
    )
    final = client.ask(
        f"Вопрос: {prompt}\nСравни ответы источников ниже: отметь согласия и противоречия, "
        f"дай итоговый проверенный ответ со ссылками [n].\n{joined}"
    )
    return {"sources": cards, "final": final}


VISUAL_WORDS = (
    "график",
    "диаграмм",
    "кругов",
    "гистограмм",
    "таблиц",
    "нарисуй",
    "схем",
    "chart",
    "drawing",
)
VISUAL_PROMPT = (
    "Если нужны визуальные блоки, добавляй их fenced-блоками строго такого формата:\n"
    '```chart\n{"type":"bar|line|pie|scatter","title":"...","labels":[...],'
    '"series":[{"name":"...","values":[...]}]}\n```\n'
    '```table\n{"title":"...","header":[...],"rows":[[...],[...]]}\n```\n'
    '```drawing\n{"width":640,"height":360,"bg":"#07141c","items":[{"type":"rect","x":0,"y":0,'
    '"w":100,"h":40,"fill":"#19e3c2"},{"type":"circle","cx":50,"cy":50,"r":20,"fill":"#ff9a3c"},'
    '{"type":"line","x1":0,"y1":0,"x2":100,"y2":100,"stroke":"#e8f6f2"},'
    '{"type":"text","x":10,"y":20,"size":14,"fill":"#e8f6f2","text":"..."}]}\n```\n'
    "Числа бери только реальные из контекста, не выдумывай."
)


def detect_visual(text: str) -> bool:
    return any(w in text.lower() for w in VISUAL_WORDS)
