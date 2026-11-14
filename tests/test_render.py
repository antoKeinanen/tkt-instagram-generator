"""End-to-end rendering tests (headless Chromium via Playwright)."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

import pytest

from storygen.config import TIMEZONE
from storygen.design import LAYOUTS, design_for_seed
from storygen.events import events_in_week, to_story_items
from storygen.models import Event, StoryItem, StoryMeta, StoryPage
from storygen.pipeline import generate_stories, rerender, save_story
from storygen.render import Renderer, png_size, render_html


@pytest.mark.parametrize("layout", list(LAYOUTS))
def test_each_layout_renders_valid_pngs(renderer: Renderer, events: list[Event], layout: str) -> None:
    items = to_story_items(events_in_week(events, 2026, 47))
    stories = generate_stories(renderer, design_for_seed(7, layout), items, year=2026, week=47)
    assert len(stories) >= 2  # nine events never fit on one page
    assert [i for s in stories for i in s.meta.page.items] == items
    for story in stories:
        assert png_size(story.png) == (1080, 1920)
        assert story.meta.validation.ok, story.meta.validation.problems
        assert story.meta.validation.min_font_px >= 28


@pytest.mark.parametrize("seed", range(6))
def test_long_titles_never_overflow(renderer: Renderer, events: list[Event], seed: int) -> None:
    # Week 48 in the fixture has a 250-character title and a title-less event.
    items = to_story_items(events_in_week(events, 2026, 48))
    for story in generate_stories(renderer, design_for_seed(seed), items, year=2026, week=48):
        assert story.meta.validation.ok, story.meta.validation.problems


def test_single_absurd_title_is_shortened(renderer: Renderer) -> None:
    title = " ".join(["Haalarimerkkiompelupaja"] * 40)
    item = StoryItem(starts=datetime(2026, 11, 18, 18, tzinfo=TIMEZONE), title=title)
    (story,) = generate_stories(renderer, design_for_seed(3, "centered"), [item], year=2026, week=47)
    assert story.meta.validation.ok
    assert story.meta.page.items[0].title.endswith("…")


def test_html_escapes_and_embeds_fonts() -> None:
    item = StoryItem(starts=datetime(2026, 11, 18, 18, tzinfo=TIMEZONE), title="<script>x</script> & TKO-äly")
    html = render_html(design_for_seed(1), StoryPage(year=2026, week=47, items=[item]))
    assert "<script>x</script>" not in html
    assert "&amp;" in html and "TKO-äly" in html
    assert "data:font/woff2;base64," in html
    # Fully self-contained: no external resources (SVG xmlns URIs are fine).
    assert not re.search(r"""(src|href)=["']https?:|url\(["']?https?:""", html)


def test_metadata_round_trip_reproduces_png(renderer: Renderer, events: list[Event], tmp_path: Path) -> None:
    items = to_story_items(events_in_week(events, 2026, 46))
    story = generate_stories(renderer, design_for_seed(42), items, year=2026, week=46)[0]
    png_path = save_story(story, tmp_path)
    meta = StoryMeta.model_validate_json(png_path.with_suffix(".json").read_text(encoding="utf-8"))
    assert meta.spec.seed == 42
    assert rerender(renderer, meta).png == story.png
