from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from storygen.events import load_events
from storygen.models import Event
from storygen.render import Renderer

FIXTURE = Path(__file__).parent / "fixtures" / "events.json"


@pytest.fixture(scope="session")
def events() -> list[Event]:
    return load_events(FIXTURE)


@pytest.fixture(scope="session")
def renderer() -> Iterator[Renderer]:
    with Renderer() as r:
        yield r
