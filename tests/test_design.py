from __future__ import annotations

from pathlib import Path

import pytest

from storygen.config import HEIGHT, WIDTH
from storygen.design import LAYOUTS, PALETTES, TYPOGRAPHY, History, design_for_seed, pick_designs
from storygen.design.themes import contrast_ratio


def test_same_seed_same_design() -> None:
    assert design_for_seed(1234) == design_for_seed(1234)
    assert design_for_seed(1234, "editorial") == design_for_seed(1234, "editorial")


def test_seeds_vary() -> None:
    combos = {design_for_seed(s).combo for s in range(50)}
    assert len(combos) > 20
    assert {design_for_seed(s).layout for s in range(50)} == set(LAYOUTS)


@pytest.mark.parametrize("layout", list(LAYOUTS))
def test_layout_override_respects_compatibility(layout: str) -> None:
    for seed in range(40):
        spec = design_for_seed(seed, layout)
        rules = LAYOUTS[layout]
        assert spec.layout == layout
        assert spec.palette in rules.palettes
        assert spec.typography in rules.typography
        assert rules.decoration_count[0] <= len(spec.decorations) <= rules.decoration_count[1]
        for d in spec.decorations:
            assert d.name in rules.decorations
            # Every decoration is at least partly visible.
            assert d.x < WIDTH and d.x + d.size > 0 and d.y < HEIGHT and d.y + d.size > 0


@pytest.mark.parametrize("palette", list(PALETTES.values()), ids=lambda p: p.name)
def test_palette_contrast(palette) -> None:  # type: ignore[no-untyped-def]
    assert contrast_ratio(palette.text, palette.bg) >= 6
    assert contrast_ratio(palette.muted, palette.bg) >= 4.5
    assert contrast_ratio(palette.on_accent, palette.accent) >= 4.5
    assert contrast_ratio(palette.highlight, palette.bg) >= 3


def test_typography_fonts_exist() -> None:
    from storygen.config import FONTS_DIR

    for typography in TYPOGRAPHY.values():
        for face in typography.faces:
            assert (FONTS_DIR / face.file).is_file(), face.file


def test_explicit_seed_is_reproducible() -> None:
    a = pick_designs(3, seed=100)
    assert [d.seed for d in a] == [100, 101, 102]
    assert a == pick_designs(3, seed=100)


def test_avoids_recent_combinations(tmp_path: Path) -> None:
    history = History(tmp_path / "history.json")
    first = pick_designs(5, history=history)
    second = pick_designs(5, history=history)
    assert len({d.combo for d in first}) == 5
    assert not {d.combo for d in first} & {d.combo for d in second}
    history.save()
    assert History(tmp_path / "history.json").recent == history.recent
