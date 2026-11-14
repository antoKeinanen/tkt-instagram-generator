"""Fetching, validating, filtering and preparing events."""

from __future__ import annotations

import json
import logging
import os
import re
import unicodedata
from datetime import date, datetime
from pathlib import Path

import httpx
from pydantic import ValidationError

from storygen.config import EVENTS_API_URL, TIMEZONE
from storygen.models import Event, Lang, StoryItem

log = logging.getLogger(__name__)

# Emoji and pictographs: no emoji font is bundled, so they'd render
# inconsistently between machines. Users can still type them back in the UI.
_EMOJI = re.compile("[\U0001f000-\U0001faff\U00002600-\U000027bf\U0001f1e6-\U0001f1ff\ufe0f\u200d]+")
_BILINGUAL_SEPARATOR = re.compile(r"\s+//\s+")
# Characters the bundled (Latin) fonts can draw: Latin-1, Latin Extended-A/B,
# general punctuation and currency symbols. Anything else would render as
# missing-glyph boxes or depend on system fonts.
_UNSUPPORTED = re.compile("[^\u0020-\u007e\u00a0-\u024f\u2010-\u2027\u2030-\u205e\u20a0-\u20bf\u2116\u2122]")


def clean_text(text: str) -> str:
    """Normalize to NFC and drop emoji, combining marks and unsupported glyphs."""
    text = unicodedata.normalize("NFC", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = _UNSUPPORTED.sub("", _EMOJI.sub("", text))
    return " ".join(text.split())


def fetch_events(url: str = EVENTS_API_URL, timeout: float = 15.0) -> list[Event]:
    """Download and validate all events from the API."""
    response = httpx.get(url, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return parse_events(response.json())


def default_events() -> list[Event]:
    """Events from $STORYGEN_EVENTS (a JSON file) if set, else from the API."""
    path = os.environ.get("STORYGEN_EVENTS")
    return load_events(Path(path)) if path else fetch_events()


def load_events(path: Path) -> list[Event]:
    """Load events from a JSON file with the same shape as the API response."""
    return parse_events(json.loads(path.read_text(encoding="utf-8")))


def parse_events(raw: object) -> list[Event]:
    """Validate records one by one, skipping (and logging) unusable ones."""
    if not isinstance(raw, list):
        raise ValueError(f"Expected a list of events, got {type(raw).__name__}")
    events: list[Event] = []
    for record in raw:
        try:
            events.append(Event.model_validate(record))
        except ValidationError as error:
            log.warning("Skipping invalid event %r: %s", record, error.errors()[0]["msg"])
    return events


def current_week(today: date | None = None) -> tuple[int, int]:
    """ISO (year, week) for today in Helsinki."""
    today = today or datetime.now(TIMEZONE).date()
    iso = today.isocalendar()
    return iso.year, iso.week


def events_in_week(events: list[Event], year: int, week: int) -> list[Event]:
    """Events starting in the given ISO week, sorted chronologically."""
    selected = [e for e in events if e.starts.isocalendar()[:2] == (year, week)]
    return sorted(selected, key=lambda e: (e.starts, e.name or ""))


def display_title(name: str | None, lang: Lang = "fi") -> str:
    """Pick the language half of a "Finnish // English" title and tidy it."""
    untitled = "Nimetön tapahtuma" if lang == "fi" else "Untitled event"
    if not name:
        return untitled
    parts = _BILINGUAL_SEPARATOR.split(name, maxsplit=1)
    title = parts[1] if lang == "en" and len(parts) == 2 else parts[0]
    return clean_text(title) or clean_text(name) or untitled


def to_story_items(events: list[Event], lang: Lang = "fi") -> list[StoryItem]:
    return [
        StoryItem(
            event_id=e.id,
            starts=e.starts,
            title=display_title(e.name, lang),
            location=clean_text(e.location) if e.location else None,
        )
        for e in events
    ]
