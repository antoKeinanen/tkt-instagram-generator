<img src="assets/icon.svg" width="64" height="64" alt="">

# tkt-post-generator

Generates Instagram Stories (1080 × 1920 PNG) from the week's upcoming
[TKO-äly events](https://event-api.tko-aly.fi/api/events/list). Pick a week
and you get several on-brand design variants. Any design can be reproduced
from its seed.

## Quick start

```bash
uv sync
uv run playwright install chromium   # once, if Chromium isn't installed yet

uv run storygen events --week 47                 # list a week's events
uv run storygen generate --week 47 --variants 5  # write PNGs + JSON to out/2026-W47/
uv run storygen ui                               # Streamlit preview at http://localhost:8501
```

### CLI options

| Command | Useful options |
| --- | --- |
| `generate` | `--week/-w`, `--year/-y` (default: current ISO week in Helsinki), `--variants/-n`, `--layout/-l centered\|minimalist\|editorial`, `--seed/-s` (variants use seed, seed+1, …), `--lang fi\|en`, `--out/-o`, `--events/-e file.json` |
| `events` | `--week`, `--year`, `--events` |
| `rerender` | `out/…/*.json`: re-render PNGs exactly from saved metadata |
| `ui` | `--port` |

To work offline, set `STORYGEN_EVENTS=tests/fixtures/events.json` (or pass
`--events`). The CLI and the UI then read events from that file instead of
the API.

### Preview UI

Choose the year, week and language in the sidebar. Untick events to leave
them out, and edit titles or locations inline. Then generate N variants (from
all layouts or only some). Each variant can be regenerated with a new seed,
and you can download single PNGs or a zip of everything with its metadata.

## How it works

```text
events.py   fetch (HTTPX) → validate (Pydantic) → filter ISO week → sort → display text
design/     seed → DesignSpec (layout + palette + typography + decorations + texture)
pipeline.py plan balanced pages → trial render → re-plan / shorten until everything fits
render.py   Jinja2 HTML → Playwright screenshot → layout validation (JS in the page)
cli.py / app.py   Typer CLI and Streamlit UI on top of the same pipeline
```

- **Events.** Each record is validated on its own; ones without a usable
  `starts` are logged and skipped. A missing name becomes "Nimetön
  tapahtuma", a missing location is left out. Naive timestamps are read as
  `Europe/Helsinki` time. For `"Suomeksi // In English"` titles, the half
  matching `--lang` is shown. Emoji, combining marks and glyphs the bundled
  fonts can't draw are stripped, so rendering doesn't depend on system fonts.
- **Determinism.** `design_for_seed(seed)` is a pure function. Every PNG gets
  a `.json` sidecar holding the full `DesignSpec`, the exact display text and
  the validation result. `storygen rerender` reproduces the image
  byte-for-byte. Without `--seed`, random seeds are drawn, skipping
  layout/palette/font combinations used recently (stored in
  `.storygen/history.json`).
- **Fitting and validation.** Text sits inside an Instagram-safe area (250 px
  top, 300 px bottom, 80 px sides). A small script (`templates/fit.js`) scales
  the event text to fill the space. Each text style has a floor, and nothing
  is ever under 28 px. After rendering, `templates/validate.js` checks font
  sizes, the safe area and overflow. If a page fails, the week is re-planned
  with fewer events per page, and as a last resort an over-long title is
  shortened with "…".
- **Self-contained output.** Fonts (OFL, `assets/fonts/`) are embedded as data
  URIs and the SVG decorations are inlined, so renders need no network
  access.

## Extending

- **New palette:** add a `Palette` to `design/themes.py`. `tests/test_design.py`
  checks its contrast.
- **New font pairing:** drop the WOFF2 file into `assets/fonts/` and add a
  `Typography`.
- **New decoration:** add an SVG with `viewBox="0 0 100 100"` that uses
  `currentColor` to `assets/decorations/`, then list it in a layout.
- **New layout:** write `templates/<name>.html.j2` extending `base.html.j2`.
  Put the event list in an element with `data-fit-box`, size event text with
  `calc(var(--s) * …)`, and mark text elements with `data-text`. Then register
  it in `design/layouts.py` with its capacity and compatible
  palettes/fonts/decorations.

Changing a template changes how existing seeds render. Bump
`DESIGN_VERSION` in `config.py` when that matters.

## Development

```bash
uv run pytest        # unit + headless rendering + Streamlit AppTest (~20 s)
uv run ruff check . && uv run ruff format --check .
uv run mypy          # strict
```

`tests/fixtures/events.json` contains real events from weeks 46–47 plus
edge cases: a 250-character title, a missing name, missing or invalid start
times, timezone offsets, emoji and Finnish characters.
