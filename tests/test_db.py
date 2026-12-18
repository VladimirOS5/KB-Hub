from core import db

db.init_db()
rid = db.add_resource(
    "Ollama", "link", "AI", "https://ollama.com", "Локальный запуск моделей", "ai"
)
print("Добавлен id:", rid)
print("Все:", db.get_all_resources())
print("Поиск 'ollama':", db.search_resources("ollama"))
db.delete_resource(rid)
print("После удаления:", db.get_all_resources())
db.log_action("test_db", "CRUD проверен")
print("OK")
