"""HTML rendering (Jinja2), PNG screenshots (Playwright) and layout validation."""

from __future__ import annotations

import base64
import re
import struct
from dataclasses import dataclass
from datetime import date, timedelta
from functools import cache
from itertools import groupby
from types import TracebackType
from typing import Any, Self

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup, escape
from playwright.sync_api import Browser, Page, Playwright, sync_playwright

from storygen import config
from storygen.design.layouts import LAYOUTS
from storygen.design.themes import PALETTES, TYPOGRAPHY, Typography
from storygen.models import DesignSpec, Lang, StoryItem, StoryPage, Validation

TEXT: dict[Lang, dict[str, Any]] = {
    "fi": {
        "weekdays": ["ma", "ti", "ke", "to", "pe", "la", "su"],
        "weekdays_long": [
            "maanantai",
            "tiistai",
            "keskiviikko",
            "torstai",
            "perjantai",
            "lauantai",
            "sunnuntai",
        ],
        "headings": ["Tällä viikolla", "Viikon tapahtumat", "Tulossa", "Mitä tällä viikolla?"],
        "week": "Viikko",
        "week_short": "Vko",
        "time_prefix": "klo ",
        "time_sep": ".",
    },
    "en": {
        "weekdays": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "weekdays_long": [
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
        ],
        "headings": ["This week", "Events this week", "Coming up", "What's on this week?"],
        "week": "Week",
        "week_short": "Wk",
        "time_prefix": "",
        "time_sep": ":",
    },
}

FIT_JS = (config.TEMPLATES_DIR / "fit.js").read_text(encoding="utf-8")
VALIDATE_JS = (config.TEMPLATES_DIR / "validate.js").read_text(encoding="utf-8")


_HYPHENATED = re.compile(r"(?<![\w-])(\w{1,12}(?:-\w{1,12})+)(?![\w-])")


def keep_hyphenated(text: str) -> Markup:
    """Escape text and stop short hyphenated words ("TKO-äly") breaking at the hyphen."""
    return Markup(_HYPHENATED.sub(r'<span class="nowrap">\1</span>', str(escape(text))))


@cache
def _env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(config.TEMPLATES_DIR),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["nobreak"] = keep_hyphenated
    return env


@cache
def _font_data(file: str) -> str:
    return base64.b64encode((config.FONTS_DIR / file).read_bytes()).decode("ascii")


def font_css(typography: Typography) -> str:
    """@font-face rules with the used fonts embedded as data URIs."""
    rules = []
    seen: set[str] = set()
    for face in typography.faces:
        if face.file in seen:
            continue
        seen.add(face.file)
        rules.append(
            f"@font-face{{font-family:'{face.family}';font-weight:{face.weight};"
            f"font-style:normal;font-display:block;"
            f"src:url(data:font/woff2;base64,{_font_data(face.file)}) format('woff2');}}"
        )
    return "\n".join(rules)


@cache
def _decoration_svg(name: str) -> str:
    return (config.DECORATIONS_DIR / f"{name}.svg").read_text(encoding="utf-8")


def _unique_ids(svg: str, suffix: str) -> str:
    """Make SVG ids unique so several inlined copies don't clash."""
    return re.sub(r'(id="|url\(#)([\w-]+)', rf"\1\2-{suffix}", svg)


def _time(item: StoryItem, lang: Lang) -> str:
    sep = TEXT[lang]["time_sep"]
    return f"{item.starts.hour:02d}{sep}{item.starts.minute:02d}"


def _item_context(item: StoryItem, lang: Lang) -> dict[str, Any]:
    weekday = item.starts.weekday()
    return {
        "title": item.title,
        "location": item.location,
        "weekday": TEXT[lang]["weekdays"][weekday],
        "weekday_long": TEXT[lang]["weekdays_long"][weekday],
        "date": f"{item.starts.day}.{item.starts.month}.",
        "day": item.starts.day,
        "time": _time(item, lang),
        "time_label": TEXT[lang]["time_prefix"] + _time(item, lang),
    }


def week_range_label(year: int, week: int) -> str:
    start = date.fromisocalendar(year, week, 1)
    end = start + timedelta(days=6)
    if start.month == end.month:
        return f"{start.day}.–{end.day}.{end.month}."
    return f"{start.day}.{start.month}.–{end.day}.{end.month}."


def render_html(spec: DesignSpec, page: StoryPage, page_label: str | None = None) -> str:
    """Render one story page to a self-contained HTML document."""
    layout = LAYOUTS[spec.layout]
    palette = PALETTES[spec.palette]
    typography = TYPOGRAPHY[spec.typography]
    text = TEXT[page.lang]
    items = [_item_context(i, page.lang) for i in page.items]
    days = [
        {"weekday": g[0]["weekday"], "weekday_long": g[0]["weekday_long"], "date": g[0]["date"], "items": g}
        for _, grp in groupby(items, key=lambda i: i["date"])
        if (g := list(grp))
    ]
    decorations = [
        {**d.model_dump(), "svg": _unique_ids(_decoration_svg(d.name), str(n))}
        for n, d in enumerate(spec.decorations)
    ]
    return (
        _env()
        .get_template(layout.template)
        .render(
            cfg=config,
            spec=spec,
            palette=palette,
            typo=typography,
            font_css=font_css(typography),
            fit_js=FIT_JS,
            lang=page.lang,
            t=text,
            heading=text["headings"][spec.heading % len(text["headings"])],
            year=page.year,
            week=page.week,
            week_range=week_range_label(page.year, page.week),
            items=items,
            days=days,
            decorations=decorations,
            page=page,
            page_label=page_label or (f"{page.page}/{page.page_count}" if page.page_count > 1 else ""),
            max_scale=1.3,
        )
    )


def png_size(data: bytes) -> tuple[int, int]:
    """Read width and height from a PNG header."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Not a PNG")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


@dataclass
class Rendered:
    png: bytes
    html: str
    validation: Validation

    @property
    def ok(self) -> bool:
        return self.validation.ok


class Renderer:
    """A reusable headless browser. Use as a context manager."""

    def __init__(self) -> None:
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._page: Page | None = None

    def __enter__(self) -> Self:
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch()
        self._page = self._browser.new_page(
            viewport={"width": config.WIDTH, "height": config.HEIGHT}, device_scale_factor=1
        )
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._browser:
            self._browser.close()
        if self._playwright:
            self._playwright.stop()

    def render(self, spec: DesignSpec, page: StoryPage, page_label: str | None = None) -> Rendered:
        if self._page is None:
            raise RuntimeError("Renderer must be used as a context manager")
        html = render_html(spec, page, page_label)
        self._page.set_content(html, wait_until="load")
        self._page.wait_for_function("window.__storygen !== undefined", timeout=10_000)
        safe = {
            "left": config.SAFE_SIDE,
            "top": config.SAFE_TOP,
            "right": config.WIDTH - config.SAFE_SIDE,
            "bottom": config.HEIGHT - config.SAFE_BOTTOM,
        }
        validation = Validation.model_validate(self._page.evaluate(VALIDATE_JS, [safe, config.MIN_FONT_PX]))
        png = self._page.screenshot(type="png")
        if png_size(png) != (config.WIDTH, config.HEIGHT):
            validation.ok = False
            validation.problems.append(f"PNG is {png_size(png)}, expected 1080x1920")
        return Rendered(png=png, html=html, validation=validation)
