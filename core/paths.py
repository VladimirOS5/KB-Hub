import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)
BASE_DIR = (
    Path(sys.executable).resolve().parent
    if FROZEN
    else Path(__file__).resolve().parent.parent
)
DATA_DIR = BASE_DIR / "data"
PLUGINS_DIR = BASE_DIR / "plugins"
WEB_DIR = Path(sys._MEIPASS) / "ui" / "web" if FROZEN else BASE_DIR / "ui" / "web"
