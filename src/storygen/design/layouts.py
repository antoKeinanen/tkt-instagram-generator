"""Layout registry.

A layout is a Jinja template plus the constraints the design generator needs:
which palettes/typography it works with, how many events fit comfortably and
how much decoration it tolerates. Add a layout by writing
`templates/<name>.html.j2` and registering it here.
"""

from __future__ import annotations

from dataclasses import dataclass

from storygen.design.themes import PALETTES, TYPOGRAPHY


@dataclass(frozen=True)
class Layout:
    name: str
    template: str
    capacity: int  # events per page before the planner splits
    typography: tuple[str, ...]
    palettes: tuple[str, ...] = tuple(PALETTES)
    decorations: tuple[str, ...] = ()
    decoration_count: tuple[int, int] = (0, 0)
    textures: tuple[str, ...] = ("none",)


LAYOUTS: dict[str, Layout] = {
    layout.name: layout
    for layout in [
        Layout(
            name="centered",
            template="centered.html.j2",
            capacity=5,
            typography=("grotesk", "bricolage", "archivo", "fraunces"),
            decorations=("blob", "rings", "sparkle", "squiggle", "starburst", "dots", "arc"),
            decoration_count=(2, 4),
            textures=("none", "grain", "dots"),
        ),
        Layout(
            name="minimalist",
            template="minimalist.html.j2",
            capacity=6,
            typography=("grotesk", "instrument", "dm-serif", "bricolage"),
            decorations=("circle", "arc", "sparkle", "rings"),
            decoration_count=(0, 1),
            textures=("none", "grid"),
        ),
        Layout(
            name="editorial",
            template="editorial.html.j2",
            capacity=6,
            typography=("dm-serif", "fraunces", "instrument", "archivo"),
            palettes=("paper", "midnight", "lilac", "forest", "mint", "ocean", "sunny"),
            decorations=("starburst", "sparkle", "circle", "squiggle"),
            decoration_count=(1, 2),
            textures=("none", "grain"),
        ),
    ]
}

for _layout in LAYOUTS.values():
    assert set(_layout.typography) <= set(TYPOGRAPHY), _layout.name
    assert set(_layout.palettes) <= set(PALETTES), _layout.name
