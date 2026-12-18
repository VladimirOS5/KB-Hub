from core import agent


class Stub:
    model = "stub"

    def __init__(self):
        self.i = 0
        self.script = [
            '{"tool": "save_file", "args": {"fmt": "md", "title": "agent_test", "content": "# Привет\\nТекст"}}',
            '{"tool": "read_file", "args": {"path": "data/export/agent_test.md"}}',
            '{"final": "Готово: файл создан и проверен."}',
        ]

    def ask(self, prompt, system="", context="", history=None, images=None):
        r = self.script[self.i]
        self.i += 1
        return r


text, log = agent.run(Stub(), "создай md и проверь его")
print(text)
print("\n".join(log))
