SKILL = {
    "name": "text_stats",
    "description": "статистика текста: слова, символы, строки",
    "args": {"text": "str"},
}


def run(text=""):
    return f"слов: {len(text.split())}, символов: {len(text)}, строк: {text.count(chr(10)) + 1}"
