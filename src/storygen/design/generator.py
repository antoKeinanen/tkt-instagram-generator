"""Seeded design generation and recent-combination avoidance.

`design_for_seed(seed)` is a pure function: the same seed (and layout
override) always yields the same `DesignSpec` for a given DESIGN_VERSION.
"""

from __future__ import annotations

import json
import random
import secrets
from pathlib import Path

from storygen.config import (
    HEIGHT,
    HISTORY_FILE,
    HISTORY_SIZE,
    SAFE_BOTTOM,
    SAFE_SIDE,
    SAFE_TOP,
    WIDTH,
)
from storygen.design.layouts import LAYOUTS, Layout
from storygen.models import DecorationPlacement, DesignSpec

HEADING_VARIANTS = 4  # number of heading texts per language (see render.py)

Combo = tuple[str, str, str]


def _place_decorations(rng: random.Random, layout: Layout) -> list[DecorationPlacement]:
    """Scatter decorations around the edges, mostly outside the text area.

    Each decoration gets its own anchor zone (corners first, then side
    edges) so they don't pile on top of each other.
    """
    low, high = layout.decoration_count
    count = rng.randint(low, high) if layout.decorations else 0
    zones = ["top-left", "top-right", "bottom-left", "bottom-right"]
    rng.shuffle(zones)
    zones += ["left", "right"]

    def between(low: float, high: float) -> int:
        return rng.randint(int(low), int(max(low, high)))

    placements: list[DecorationPlacement] = []
    for zone in zones[:count]:
        corner = zone not in ("left", "right")
        size = rng.randint(240, 560) if corner else rng.randint(160, 300)
        # Corners may overlap the safe area horizontally but barely vertically;
        # side decorations stay in the side margin.
        if zone.startswith("top"):
            y = between(-size * 0.6, SAFE_TOP + 20 - size)
        elif zone.startswith("bottom"):
            y = between(HEIGHT - SAFE_BOTTOM - 20, HEIGHT - size * 0.4)
        else:
            y = between(HEIGHT * 0.35, HEIGHT * 0.6)
        if zone.endswith("left"):
            x = between(-size * 0.5, -size * 0.1) if corner else between(-size * 0.8, SAFE_SIDE - 10 - size)
        else:
            x = (
                between(WIDTH - size * 0.9, WIDTH - size * 0.5)
                if corner
                else between(WIDTH - SAFE_SIDE + 10, WIDTH - size * 0.2)
            )
        placements.append(
            DecorationPlacement(
                name=rng.choice(layout.decorations),
                x=x,
                y=y,
                size=size,
                rotation=rng.randrange(0, 360, 15),
                opacity=round(rng.uniform(0.55, 1.0), 2),
                color=rng.choice(["accent", "accent", "accent2", "muted"]),
            )
        )
    return placements


def design_for_seed(seed: int, layout: str | None = None) -> DesignSpec:
    """Derive a complete, reproducible design from a seed."""
    rng = random.Random(seed)
    chosen = LAYOUTS[layout] if layout else LAYOUTS[rng.choice(sorted(LAYOUTS))]
    if layout:
        rng.random()  # keep the remaining draws aligned with the unforced case
    return DesignSpec(
        seed=seed,
        layout=chosen.name,
        palette=rng.choice(chosen.palettes),
        typography=rng.choice(chosen.typography),
        heading=rng.randrange(HEADING_VARIANTS),
        texture=rng.choice(chosen.textures),
        decorations=_place_decorations(rng, chosen),
    )


class History:
    """Recently used (layout, palette, typography) combos, persisted as JSON."""

    def __init__(self, path: Path = HISTORY_FILE, size: int = HISTORY_SIZE) -> None:
        self.path = path
        self.size = size
        self.recent: list[Combo] = []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.recent = [tuple(c) for c in data.get("recent", [])]
        except (OSError, ValueError, AttributeError):
            pass

    def add(self, combo: Combo) -> None:
        if combo in self.recent:
            self.recent.remove(combo)
        self.recent = [*self.recent, combo][-self.size :]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"recent": self.recent}, indent=2), encoding="utf-8")


def pick_designs(
    count: int,
    *,
    layout: str | None = None,
    seed: int | None = None,
    history: History | None = None,
    max_attempts: int = 200,
) -> list[DesignSpec]:
    """Choose `count` designs.

    With an explicit `seed`, seeds `seed, seed+1, ...` are used as-is so a
    command can be reproduced exactly. Otherwise fresh random seeds are drawn,
    skipping combinations used recently or already chosen in this batch.
    """
    if seed is not None:
        return [design_for_seed(seed + i, layout) for i in range(count)]

    avoid: set[Combo] = set(history.recent) if history else set()
    designs: list[DesignSpec] = []
    fallback: list[DesignSpec] = []
    for _ in range(max_attempts):
        if len(designs) == count:
            break
        spec = design_for_seed(secrets.randbelow(2**31), layout)
        if spec.combo in avoid:
            fallback.append(spec)
            continue
        avoid.add(spec.combo)
        designs.append(spec)
    designs += fallback[: count - len(designs)]  # space exhausted: allow repeats
    if history:
        for spec in designs:
            history.add(spec.combo)
    return designs
