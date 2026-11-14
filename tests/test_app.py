"""Smoke test for the Streamlit UI using Streamlit's headless AppTest."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).parents[1] / "src" / "storygen" / "app.py"
FIXTURE = Path(__file__).parent / "fixtures" / "events.json"


def test_generate_and_regenerate(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("STORYGEN_EVENTS", str(FIXTURE))
    monkeypatch.chdir(tmp_path)  # keep history file out of the repo
    at = AppTest.from_file(str(APP), default_timeout=120)
    at.run()
    at.sidebar.number_input[0].set_value(2026)
    at.sidebar.number_input[1].set_value(47)
    at.sidebar.text_input[0].set_value("5")
    at.sidebar.slider[0].set_value(2).run()
    assert not at.exception
    assert at.title[0].value == "Stories for 2026-W47"

    generate = next(b for b in at.button if b.label == "Generate variants")
    generate.click().run()
    assert not at.exception
    variants = at.session_state["variants"]
    assert [s[0].meta.spec.seed for s in variants] == [5, 6]
    assert all(s.meta.validation.ok for v in variants for s in v)

    regen = next(b for b in at.button if b.label == "Regenerate")
    regen.click().run()
    assert not at.exception
    assert at.session_state["variants"][0][0].meta.spec.seed != 5
