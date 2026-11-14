"""Static configuration: canvas size, safe areas, paths and branding."""

from __future__ import annotations

from pathlib import Path
from zoneinfo import ZoneInfo

PACKAGE_DIR = Path(__file__).parent
TEMPLATES_DIR = PACKAGE_DIR / "templates"
FONTS_DIR = PACKAGE_DIR / "assets" / "fonts"
DECORATIONS_DIR = PACKAGE_DIR / "assets" / "decorations"

TIMEZONE = ZoneInfo("Europe/Helsinki")
EVENTS_API_URL = "https://event-api.tko-aly.fi/api/events/list"

# Instagram Story canvas.
WIDTH = 1080
HEIGHT = 1920

# Areas Instagram covers with its own UI (progress bar and profile row at the
# top, reply box at the bottom). Text never goes here; decorations may.
SAFE_TOP = 250
SAFE_BOTTOM = 300
SAFE_SIDE = 80

# Smallest font size (CSS px on the 1080 px canvas) any text may shrink to.
MIN_FONT_PX = 28

# Bump when templates change in a way that makes old seeds render differently.
DESIGN_VERSION = 1

BRAND_NAME = "TKO-äly ry"
BRAND_HANDLE = "@tkoaly"
BRAND_URL = "tko-aly.fi"

HISTORY_FILE = Path(".storygen") / "history.json"
HISTORY_SIZE = 12
