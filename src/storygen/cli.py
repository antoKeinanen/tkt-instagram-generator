"""Command-line interface: `uv run storygen --help`."""

from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path
from typing import Annotated, Optional

import typer

from storygen.config import PACKAGE_DIR
from storygen.design import LAYOUTS, History, pick_designs
from storygen.events import current_week, default_events, events_in_week, load_events, to_story_items
from storygen.models import Event, Lang, StoryMeta
from storygen.pipeline import generate_stories, rerender, save_story
from storygen.render import Renderer

app = typer.Typer(
    no_args_is_help=True, add_completion=False, help="Generate Instagram Stories from TKO-äly events."
)

WeekOpt = Annotated[Optional[int], typer.Option("--week", "-w", help="ISO week (default: current).")]  # noqa: UP045
YearOpt = Annotated[Optional[int], typer.Option("--year", "-y", help="ISO year (default: current).")]  # noqa: UP045
SourceOpt = Annotated[
    Optional[Path],  # noqa: UP045
    typer.Option(
        "--events", "-e", help="Read events from a JSON file instead of the API (or set STORYGEN_EVENTS)."
    ),
]


def _load(source: Path | None) -> list[Event]:
    return load_events(source) if source else default_events()


def _resolve_week(year: int | None, week: int | None) -> tuple[int, int]:
    current_year, current = current_week()
    return year or current_year, week or current


@app.command()
def events(week: WeekOpt = None, year: YearOpt = None, source: SourceOpt = None) -> None:
    """List the events of a week."""
    year, week = _resolve_week(year, week)
    selected = events_in_week(_load(source), year, week)
    typer.echo(f"{year}-W{week:02d}: {len(selected)} events")
    for e in selected:
        typer.echo(f"  {e.starts:%a %d.%m. %H:%M}  {e.name or '?'}  @ {e.location or '-'}")


@app.command()
def generate(
    week: WeekOpt = None,
    year: YearOpt = None,
    variants: Annotated[int, typer.Option("--variants", "-n", min=1, max=50)] = 1,
    layout: Annotated[
        Optional[str],  # noqa: UP045
        typer.Option("--layout", "-l", help=f"One of: {', '.join(LAYOUTS)}. Default: random."),
    ] = None,
    seed: Annotated[
        Optional[int],  # noqa: UP045
        typer.Option("--seed", "-s", help="Base seed; variants use seed, seed+1, ..."),
    ] = None,
    lang: Annotated[str, typer.Option(help="fi or en")] = "fi",
    out: Annotated[Path, typer.Option("--out", "-o")] = Path("out"),
    source: SourceOpt = None,
) -> None:
    """Generate story PNGs (plus JSON metadata) for a week."""
    if layout and layout not in LAYOUTS:
        raise typer.BadParameter(f"Unknown layout {layout!r}; choose from {', '.join(LAYOUTS)}")
    if lang not in ("fi", "en"):
        raise typer.BadParameter("lang must be fi or en")
    language: Lang = "fi" if lang == "fi" else "en"
    year, week = _resolve_week(year, week)
    selected = events_in_week(_load(source), year, week)
    if not selected:
        typer.echo(f"No events in {year}-W{week:02d}.")
        raise typer.Exit(1)
    items = to_story_items(selected, language)
    history = History()
    designs = pick_designs(variants, layout=layout, seed=seed, history=history)
    out_dir = out / f"{year}-W{week:02d}"
    typer.echo(f"{len(selected)} events in {year}-W{week:02d}; rendering {len(designs)} variant(s)")
    with Renderer() as renderer:
        for spec in designs:
            stories = generate_stories(renderer, spec, items, year=year, week=week, lang=language)
            for story in stories:
                path = save_story(story, out_dir)
                status = "ok" if story.meta.validation.ok else "WARN"
                typer.echo(f"  [{status}] {path}  ({spec.layout}/{spec.palette}/{spec.typography})")
    history.save()


@app.command("rerender")
def rerender_cmd(
    metadata: Annotated[list[Path], typer.Argument(help="JSON sidecar files written by generate.")],
    out: Annotated[Optional[Path], typer.Option("--out", "-o")] = None,  # noqa: UP045
) -> None:
    """Re-render stories exactly from their stored metadata."""
    with Renderer() as renderer:
        for path in metadata:
            meta = StoryMeta.model_validate_json(path.read_text(encoding="utf-8"))
            story = rerender(renderer, meta)
            typer.echo(f"  {save_story(story, out or path.parent)}")


@app.command()
def ui(port: Annotated[int, typer.Option()] = 8501) -> None:
    """Open the Streamlit preview UI."""
    app_path = PACKAGE_DIR / "app.py"
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", str(app_path), "--server.port", str(port)],
        check=False,
    )


def main() -> None:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    app()
