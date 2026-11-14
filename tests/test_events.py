from __future__ import annotations

from datetime import date

from storygen.events import current_week, display_title, events_in_week, parse_events, to_story_items
from storygen.models import Event


def test_invalid_records_are_skipped(events: list[Event]) -> None:
    ids = {e.id for e in events}
    assert 90005 not in ids  # missing starts
    assert 90006 not in ids  # unparseable starts
    assert 90004 in ids  # missing name is fine


def test_parse_rejects_non_list() -> None:
    import pytest

    with pytest.raises(ValueError):
        parse_events({"events": []})


def test_timestamps_are_helsinki_time() -> None:
    naive, utc, offset = parse_events(
        [
            {"name": "a", "starts": "2026-11-28T18:00:00"},
            {"name": "b", "starts": "2026-11-28T18:00:00Z"},
            {"name": "c", "starts": "2026-11-25T19:30:00+02:00"},
        ]
    )
    assert naive.starts.hour == 18 and str(naive.starts.tzinfo) == "Europe/Helsinki"
    assert utc.starts.hour == 20  # UTC+2 in winter
    assert offset.starts.hour == 19


def test_blank_fields_become_none() -> None:
    (event,) = parse_events([{"name": "  x  ", "location": "   ", "starts": "2026-01-01T10:00:00"}])
    assert event.name == "x"
    assert event.location is None


def test_events_in_week_filters_and_sorts(events: list[Event]) -> None:
    week = events_in_week(events, 2026, 47)
    assert len(week) == 9
    assert all(e.starts.isocalendar()[:2] == (2026, 47) for e in week)
    assert [e.starts for e in week] == sorted(e.starts for e in week)


def test_current_week() -> None:
    assert current_week(date(2026, 11, 16)) == (2026, 47)
    assert current_week(date(2027, 1, 1)) == (2026, 53)


def test_display_title_language_and_cleanup() -> None:
    name = "Jolulukorttipaja 🎄 // Christmas card workshop 🎄"
    assert display_title(name, "fi") == "Jolulukorttipaja"
    assert display_title(name, "en") == "Christmas card workshop"
    assert display_title("Öljynvaihtoilta", "en") == "Öljynvaihtoilta"
    assert display_title(None, "fi") == "Nimetön tapahtuma"
    assert display_title("a̸͐P̸͂U̴͐あ!", "fi") == "aPU!"


def test_story_items_keep_finnish_characters(events: list[Event]) -> None:
    items = to_story_items(events_in_week(events, 2026, 48))
    assert any("Ääkkösenkuja" in (i.location or "") for i in items)
