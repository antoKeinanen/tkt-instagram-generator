"""Content planning and the generate-and-validate loop."""

from __future__ import annotations

import logging
import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from storygen.config import TIMEZONE
from storygen.design.layouts import LAYOUTS
from storygen.models import DesignSpec, Lang, StoryItem, StoryMeta, StoryPage
from storygen.render import Renderer

log = logging.getLogger(__name__)

_WIDEST_PAGE_LABEL = "8/8"  # stand-in while page count is unknown


@dataclass
class Story:
    """A rendered story page and the metadata to reproduce it."""

    meta: StoryMeta
    png: bytes

    @property
    def filename(self) -> str:
        page, spec = self.meta.page, self.meta.spec
        return f"{page.year}-W{page.week:02d}_{spec.layout}_{spec.seed}_p{page.page}.png"


def _weight(item: StoryItem) -> float:
    """Long titles take more room than short ones."""
    return 1.0 + 0.5 * (len(item.title) > 45) + 0.5 * (len(item.title) > 90)


def plan_pages(items: list[StoryItem], capacity: int) -> list[list[StoryItem]]:
    """Split items into evenly filled, chronological pages.

    Balanced rather than greedy: 7 events at capacity 5 become 4 + 3, not 5 + 2.
    """
    if not items:
        return []
    total = sum(_weight(i) for i in items)
    page_count = max(1, math.ceil(total / capacity))
    target = total / page_count
    pages: list[list[StoryItem]] = [[]]
    filled = 0.0
    for item in items:
        remaining_pages = page_count - len(pages)
        if pages[-1] and filled + _weight(item) > target + 0.5 and remaining_pages > 0:
            pages.append([])
            filled = 0.0
        pages[-1].append(item)
        filled += _weight(item)
    return pages


def _shorten(title: str) -> str:
    words = title.rstrip("…").split()
    if len(words) <= 1:
        return title[: max(1, int(len(title) * 0.75))].rstrip() + "…"
    return " ".join(words[: max(1, int(len(words) * 0.75))]).rstrip(",;:-–—/") + "…"


def _fit_alone(item: StoryItem, fits: Callable[[list[StoryItem]], bool]) -> StoryItem:
    """Shorten an event's title until it fits on a page by itself."""
    while not fits([item]):
        shorter = _shorten(item.title)
        if shorter == item.title or len(shorter) < 4:
            log.warning("Could not fit %r even after shortening", item.title)
            break
        log.info("Shortening title %r -> %r", item.title, shorter)
        item = item.model_copy(update={"title": shorter})
    return item


def generate_stories(
    renderer: Renderer,
    spec: DesignSpec,
    items: list[StoryItem],
    *,
    year: int,
    week: int,
    lang: Lang = "fi",
) -> list[Story]:
    """Render all pages for one design, re-planning until every page fits.

    1. Plan balanced pages at the layout's capacity.
    2. Trial-render each page; if any would overflow or shrink text below the
       minimum size, re-plan with one event less per page.
    3. At one event per page, shorten titles that still don't fit.
    4. Render the final pages with correct page numbers.
    """

    def fits(chunk: list[StoryItem]) -> bool:
        page = StoryPage(year=year, week=week, lang=lang, items=chunk)
        return renderer.render(spec, page, page_label=_WIDEST_PAGE_LABEL).ok

    capacity = LAYOUTS[spec.layout].capacity
    final = plan_pages(items, capacity)
    while capacity > 1 and not all(fits(chunk) for chunk in final):
        capacity -= 1
        final = plan_pages(items, capacity)
    if capacity == 1:
        final = [[_fit_alone(chunk[0], fits)] for chunk in final]

    stories: list[Story] = []
    created = datetime.now(TIMEZONE)
    for number, chunk in enumerate(final, start=1):
        page = StoryPage(year=year, week=week, lang=lang, items=chunk, page=number, page_count=len(final))
        result = renderer.render(spec, page)
        if not result.ok:
            log.warning("Page %d failed validation: %s", number, result.validation.problems)
        meta = StoryMeta(spec=spec, page=page, created_at=created, validation=result.validation)
        stories.append(Story(meta=meta, png=result.png))
    return stories


def rerender(renderer: Renderer, meta: StoryMeta) -> Story:
    """Render a story again exactly from its stored metadata."""
    result = renderer.render(meta.spec, meta.page)
    return Story(meta=meta.model_copy(update={"validation": result.validation}), png=result.png)


def save_story(story: Story, out_dir: Path) -> Path:
    """Write the PNG and its JSON sidecar; return the PNG path."""
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / story.filename
    png_path.write_bytes(story.png)
    png_path.with_suffix(".json").write_text(story.meta.model_dump_json(indent=2), encoding="utf-8")
    return png_path
