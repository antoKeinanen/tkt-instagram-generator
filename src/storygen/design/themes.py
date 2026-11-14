"""Color palettes and typography pairings.

Add a palette or a font pairing by appending to the dicts below; layouts pick
from them by name. `tests/test_design.py` checks palette contrast.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Palette:
    name: str
    bg: str
    surface: str
    text: str
    muted: str
    accent: str
    accent2: str
    on_accent: str
    dark: bool
    highlight: str = ""  # accent-colored text on bg; defaults to accent

    def __post_init__(self) -> None:
        if not self.highlight:
            object.__setattr__(self, "highlight", self.accent)


@dataclass(frozen=True)
class FontFace:
    family: str
    file: str  # file name in assets/fonts
    weight: int


@dataclass(frozen=True)
class Typography:
    name: str
    display: FontFace
    body: FontFace
    body_bold: FontFace
    label: FontFace
    display_upper: bool = False
    display_tracking: str = "-0.02em"
    display_scale: float = 1.0  # some faces read larger/smaller at equal px

    @property
    def faces(self) -> tuple[FontFace, ...]:
        return (self.display, self.body, self.body_bold, self.label)


PALETTES: dict[str, Palette] = {
    p.name: p
    for p in [
        Palette(
            "midnight", "#11131a", "#1d2030", "#f5f3ee", "#a7abbb", "#ffcf33", "#ff6b4a", "#11131a", True
        ),
        Palette("paper", "#f4efe6", "#fffaf2", "#1b1b1b", "#5f5a52", "#c8461f", "#2a6f97", "#ffffff", False),
        Palette("forest", "#0f2a22", "#173a2f", "#f1f5ef", "#a9c4b7", "#c8f560", "#ffb38a", "#0f2a22", True),
        Palette("lilac", "#ece6ff", "#f8f5ff", "#22163f", "#584c78", "#6c3cf0", "#ff7a59", "#ffffff", False),
        Palette("ocean", "#0b1d3a", "#13305a", "#eef4ff", "#a3b8da", "#5ee0ff", "#ffd166", "#0b1d3a", True),
        Palette("sunny", "#ffd23f", "#ffe07a", "#161616", "#4a3f12", "#161616", "#d7263d", "#ffd23f", False),
        Palette(
            "tomato",
            "#ff6a45",
            "#ff8463",
            "#1f0a04",
            "#4a1a0c",
            "#fff3d6",
            "#1f0a04",
            "#1f0a04",
            False,
            highlight="#1f0a04",
        ),
        Palette("mint", "#dff5ea", "#f2fbf6", "#0e2a20", "#3f5c50", "#127a52", "#ff5d73", "#ffffff", False),
    ]
}

_INTER = FontFace("Inter", "inter-400.woff2", 400)
_INTER_SEMI = FontFace("Inter", "inter-600.woff2", 600)
_MONO = FontFace("JetBrains Mono", "jetbrains-mono-500.woff2", 500)

TYPOGRAPHY: dict[str, Typography] = {
    t.name: t
    for t in [
        Typography(
            "grotesk",
            display=FontFace("Space Grotesk", "space-grotesk-700.woff2", 700),
            body=_INTER,
            body_bold=_INTER_SEMI,
            label=_MONO,
            display_tracking="-0.03em",
        ),
        Typography(
            "bricolage",
            display=FontFace("Bricolage Grotesque", "bricolage-grotesque-800.woff2", 800),
            body=_INTER,
            body_bold=_INTER_SEMI,
            label=_MONO,
            display_tracking="-0.035em",
        ),
        Typography(
            "archivo",
            display=FontFace("Archivo Black", "archivo-black-400.woff2", 400),
            body=_INTER,
            body_bold=_INTER_SEMI,
            label=FontFace("Space Grotesk", "space-grotesk-500.woff2", 500),
            display_upper=True,
            display_tracking="-0.01em",
            display_scale=0.86,
        ),
        Typography(
            "dm-serif",
            display=FontFace("DM Serif Display", "dm-serif-display-400.woff2", 400),
            body=_INTER,
            body_bold=_INTER_SEMI,
            label=_MONO,
            display_tracking="-0.01em",
        ),
        Typography(
            "fraunces",
            display=FontFace("Fraunces", "fraunces-900.woff2", 900),
            body=_INTER,
            body_bold=_INTER_SEMI,
            label=_MONO,
            display_tracking="-0.025em",
        ),
        Typography(
            "instrument",
            display=FontFace("Instrument Serif", "instrument-serif-400.woff2", 400),
            body=_INTER,
            body_bold=_INTER_SEMI,
            label=FontFace("Inter", "inter-800.woff2", 800),
            display_tracking="-0.01em",
            display_scale=1.12,
        ),
    ]
}


def _luminance(hex_color: str) -> float:
    rgb = [int(hex_color.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(a: str, b: str) -> float:
    """WCAG 2 contrast ratio between two hex colors."""
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)
