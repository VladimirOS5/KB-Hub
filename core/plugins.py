import importlib.util
import json
import logging

from core.paths import PLUGINS_DIR

log = logging.getLogger("kb_hub.plugins")
_reg: dict = {}


def load_plugins():
    _reg.clear()
    if not PLUGINS_DIR.exists():
        return _reg
    for p in sorted(PLUGINS_DIR.glob("*.py")):
        if p.name.startswith("_"):
            continue
        try:
            spec = importlib.util.spec_from_file_location(f"kbplugin_{p.stem}", p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            meta, fn = getattr(mod, "SKILL", None), getattr(mod, "run", None)
            if isinstance(meta, dict) and meta.get("name") and callable(fn):
                _reg[meta["name"]] = {"meta": meta, "fn": fn}
        except Exception:
            log.exception("Плагин %s не загружен", p.name)
    return _reg


def has(name):
    return name in _reg


def call(name, args):
    return str(_reg[name]["fn"](**(args or {})))


def list_skills():
    return [
        {
            "name": m["meta"]["name"],
            "description": m["meta"].get("description", ""),
            "args": m["meta"].get("args", {}),
        }
        for m in _reg.values()
    ]


def protocol_lines():
    return "\n".join(
        f'- {s["name"]} {json.dumps(s["args"], ensure_ascii=False)} -> {s["description"]}'
        for s in list_skills()
    )
