"""Streamlit preview UI: `uv run storygen ui` (or `streamlit run src/storygen/app.py`)."""

from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime
from typing import Any

import streamlit as st

from storygen.config import TIMEZONE
from storygen.design import LAYOUTS, History, pick_designs
from storygen.events import current_week, default_events, events_in_week, parse_events, to_story_items
from storygen.models import DesignSpec, Event, Lang, StoryItem
from storygen.pipeline import Story, generate_stories
from storygen.render import Renderer

st.set_page_config(page_title="Story generator", layout="wide")


@st.cache_data(ttl=600, show_spinner="Fetching events…")
def _api_events() -> list[dict[str, Any]]:
    return [e.model_dump(mode="json") for e in default_events()]


def _load_events(upload: Any) -> list[Event]:
    if upload is not None:
        return parse_events(json.load(upload))
    return [Event.model_validate(e) for e in _api_events()]


def _render(
    specs: list[DesignSpec], items: list[StoryItem], year: int, week: int, lang: Lang
) -> list[list[Story]]:
    with st.spinner(f"Rendering {len(specs)} variant(s)…"), Renderer() as renderer:
        return [generate_stories(renderer, s, items, year=year, week=week, lang=lang) for s in specs]


def _zip(variants: list[list[Story]]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for stories in variants:
            for story in stories:
                archive.writestr(story.filename, story.png)
                archive.writestr(
                    story.filename.replace(".png", ".json"), story.meta.model_dump_json(indent=2)
                )
    return buffer.getvalue()


# --- Sidebar: what to generate -------------------------------------------------
with st.sidebar:
    st.header("Week")
    this_year, this_week = current_week()
    year = int(st.number_input("ISO year", 2000, 2100, this_year))
    week = int(st.number_input("ISO week", 1, 53, this_week))
    lang: Lang = "fi" if st.radio("Language", ["fi", "en"], horizontal=True) == "fi" else "en"
    upload = st.file_uploader("Events JSON (optional, defaults to the API)", type="json")

    st.header("Design")
    layouts = st.multiselect("Layouts", list(LAYOUTS), default=list(LAYOUTS))
    variant_count = int(st.slider("Variants", 1, 8, 3))
    seed_text = st.text_input("Base seed (optional)", help="Same seed + same text = same images.")

try:
    all_events = _load_events(upload)
except Exception as error:
    st.error(f"Could not load events: {error}")
    st.stop()

week_events = events_in_week(all_events, year, week)
st.title(f"Stories for {year}-W{week:02d}")
if not week_events:
    st.info("No events this week.")
    st.stop()

# --- Event selection and text editing -----------------------------------------
st.subheader("Events")
st.caption("Untick events to leave them out; edit titles and locations as they should appear.")
rows = [
    {
        "include": True,
        "when": f"{i.starts:%a %d.%m. %H:%M}",
        "title": i.title,
        "location": i.location or "",
    }
    for i in to_story_items(week_events, lang)
]
edited = st.data_editor(
    rows,
    key=f"editor-{year}-{week}-{lang}-{len(rows)}",
    width="stretch",
    hide_index=True,
    disabled=["when"],
    column_config={
        "include": st.column_config.CheckboxColumn("✓", width="small"),
        "title": st.column_config.TextColumn("Title", width="large", required=True),
    },
)
items = [
    StoryItem(
        event_id=e.id,
        starts=e.starts,
        title=str(row["title"]).strip() or (e.name or "?"),
        location=str(row["location"] or "").strip() or None,
    )
    for e, row in zip(week_events, edited, strict=True)
    if row["include"]
]

# --- Generation -----------------------------------------------------------------
if st.button("Generate variants", type="primary", disabled=not items or not layouts):
    history = History()
    base_seed = int(seed_text) if seed_text.strip().lstrip("-").isdigit() else None
    specs = [
        pick_designs(
            1,
            layout=layouts[n % len(layouts)] if len(layouts) < len(LAYOUTS) else None,
            seed=None if base_seed is None else base_seed + n,
            history=history,
        )[0]
        for n in range(variant_count)
    ]
    history.save()
    st.session_state.variants = _render(specs, items, year, week, lang)

variants: list[list[Story]] = st.session_state.get("variants", [])
if variants:
    st.divider()
    head, download_all = st.columns([4, 1])
    head.subheader(f"{len(variants)} variant(s)")
    download_all.download_button(
        "Download all (.zip)",
        _zip(variants),
        file_name=f"stories-{year}-W{week:02d}-{datetime.now(TIMEZONE):%H%M%S}.zip",
        mime="application/zip",
    )
    for index, stories in enumerate(variants):
        spec = stories[0].meta.spec
        with st.container(border=True):
            info, regen = st.columns([4, 1])
            problems = [p for s in stories for p in s.meta.validation.problems]
            info.markdown(
                f"**{spec.layout}** · {spec.palette} · {spec.typography} · seed `{spec.seed}`"
                + (" · ⚠️ " + "; ".join(problems) if problems else "")
            )
            if regen.button("Regenerate", key=f"regen-{index}-{spec.seed}"):
                history = History()
                new_spec = pick_designs(1, layout=spec.layout, history=history)[0]
                history.save()
                variants[index] = _render([new_spec], items, year, week, lang)[0]
                st.rerun()
            columns = st.columns(max(len(stories), 3))
            for column, story in zip(columns, stories, strict=False):
                column.image(story.png, width="stretch")
                column.download_button(
                    f"PNG {story.meta.page.page}/{story.meta.page.page_count}",
                    story.png,
                    file_name=story.filename,
                    mime="image/png",
                    key=f"dl-{story.filename}",
                )
