from core.ai_client import OllamaClient

c = OllamaClient()
print("Модели:", c.list_models())
print("Ответ:", c.ask("Ответь одним словом: столица Франции?"))
