from __future__ import annotations

from datetime import datetime, timedelta

from storygen.config import TIMEZONE
from storygen.models import StoryItem
from storygen.pipeline import _shorten, plan_pages


def _items(n: int, title: str = "Event") -> list[StoryItem]:
    start = datetime(2026, 11, 16, 12, tzinfo=TIMEZONE)
    return [StoryItem(starts=start + timedelta(hours=i), title=f"{title} {i}") for i in range(n)]


def test_empty() -> None:
    assert plan_pages([], 5) == []


def test_single_page_when_under_capacity() -> None:
    assert len(plan_pages(_items(4), 5)) == 1


def test_pages_are_balanced_and_ordered() -> None:
    items = _items(7)
    pages = plan_pages(items, 5)
    assert [len(p) for p in pages] == [4, 3]
    assert [i for p in pages for i in p] == items


def test_long_titles_take_more_room() -> None:
    pages = plan_pages(_items(5, "A very long event title that goes on and on and on and on"), 5)
    assert len(pages) == 2


def test_shorten() -> None:
    assert _shorten("one two three four").endswith("…")
    assert len(_shorten("one two three four")) < len("one two three four")
    assert _shorten("Supercalifragilistic").endswith("…")
