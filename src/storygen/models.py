"""Typed data models shared across the pipeline."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from storygen.config import DESIGN_VERSION, TIMEZONE

Lang = Literal["fi", "en"]


class Event(BaseModel):
    """An event as returned by the TKO-äly event API.

    Only `starts` is required for an event to be usable; everything else is
    optional so that partial records don't break a whole fetch.
    """

    model_config = ConfigDict(extra="ignore")

    id: int | None = None
    name: str | None = None
    starts: datetime
    location: str | None = None

    @field_validator("starts")
    @classmethod
    def _to_helsinki(cls, value: datetime) -> datetime:
        # The API returns naive local timestamps; treat them as Helsinki time.
        if value.tzinfo is None:
            return value.replace(tzinfo=TIMEZONE)
        return value.astimezone(TIMEZONE)

    @field_validator("name", "location")
    @classmethod
    def _blank_to_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = " ".join(value.split())
        return value or None


class StoryItem(BaseModel):
    """One event as it appears on a story: display text the user may edit."""

    event_id: int | None = None
    starts: datetime
    title: str
    location: str | None = None


class DecorationPlacement(BaseModel):
    """An SVG decoration placed on the canvas (coordinates in px)."""

    name: str
    x: int
    y: int
    size: int
    rotation: int = 0
    opacity: float = 1.0
    color: Literal["accent", "accent2", "muted"] = "accent"


class DesignSpec(BaseModel):
    """Everything needed to reproduce a design, derived from a seed."""

    seed: int
    layout: str
    palette: str
    typography: str
    decorations: list[DecorationPlacement] = Field(default_factory=list)
    heading: int = 0
    texture: Literal["none", "grain", "grid", "dots"] = "none"
    design_version: int = DESIGN_VERSION

    @property
    def combo(self) -> tuple[str, str, str]:
        """The visually dominant choices, used to avoid recent repeats."""
        return (self.layout, self.palette, self.typography)


class StoryPage(BaseModel):
    """A single 1080×1920 story: a slice of the week's events."""

    year: int
    week: int
    lang: Lang = "fi"
    items: list[StoryItem]
    page: int = 1
    page_count: int = 1


class Validation(BaseModel):
    """Result of the post-render layout checks."""

    ok: bool
    problems: list[str] = Field(default_factory=list)
    scale: float = 1.0  # text scale the fitter settled on
    min_font_px: float = 0.0  # smallest rendered font size


class StoryMeta(BaseModel):
    """Sidecar metadata written next to every PNG for reproducibility."""

    spec: DesignSpec
    page: StoryPage
    created_at: datetime
    validation: Validation
