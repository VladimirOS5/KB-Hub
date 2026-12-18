from datetime import datetime

SKILL = {"name": "now_time", "description": "текущие дата и время", "args": {}}


def run():
    return datetime.now().strftime("%d.%m.%Y %H:%M")
