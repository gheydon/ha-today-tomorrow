"""The shapes passed between providers, the resolver and the card.

Everything here is serialised straight down the websocket, so the field names
are the card's contract as much as Python's. A provider returning items it
invented field names for would not reach the card: it goes in ``data``, which
is passed through untouched for a renderer that knows what to do with it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, tzinfo
from typing import Any


@dataclass(frozen=True, slots=True)
class Item:
    """One thing worth showing on one day.

    A provider says what to show, not how: ``label`` and ``detail`` are the
    text, ``state`` carries a yes/no answer for the providers that have one,
    and anything a renderer might want beyond that goes in ``data``.
    """

    label: str
    detail: str | None = None
    icon: str | None = None
    start: datetime | None = None
    end: datetime | None = None
    all_day: bool = False
    state: str | None = None
    # Set on a row that stands in for having found nothing, like "No
    # collection". It is still worth drawing, but it is not a reason to keep a
    # section that ``hide_when_empty`` would otherwise drop, and a renderer can
    # use it to mute the row.
    placeholder: bool = False
    # Which renderer draws this, where it is not the section's own. The card
    # picks a renderer by the section's type, which is right until a section
    # holds items from several providers: inside a group the bins would be
    # drawn by whatever draws a group, which is nothing in particular. The
    # group sets this to each child's type so its items still draw as
    # themselves.
    renderer: str | None = None
    data: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        """Return the item in the form the card receives it."""
        return {
            "label": self.label,
            "detail": self.detail,
            "icon": self.icon,
            "start": self.start.isoformat() if self.start else None,
            "end": self.end.isoformat() if self.end else None,
            "all_day": self.all_day,
            "state": self.state,
            "placeholder": self.placeholder,
            "renderer": self.renderer,
            "data": self.data,
        }


@dataclass(frozen=True, slots=True)
class Day:
    """What one provider found for one local day."""

    day: date
    items: list[Item]
    # Where this day sits in the card's window: 0 is today.
    offset: int = 0

    def as_dict(self) -> dict[str, Any]:
        """Return the day in the form the card receives it."""
        return {
            "date": self.day.isoformat(),
            # Carried rather than left to the card to infer from position: a
            # section can be showing a subset of the window, and counting the
            # days it was sent would label tomorrow as today.
            "offset": self.offset,
            "items": [item.as_dict() for item in self.items],
        }


@dataclass(frozen=True, slots=True)
class Section:
    """One configured provider and what it found, grouped by day.

    ``error`` is per section on purpose. A card with four providers on it
    should lose the one that is misconfigured, not all of them, and the person
    reading it needs to know which one went wrong.
    """

    key: str
    type: str
    title: str
    icon: str | None
    days: list[Day]
    error: str | None = None
    # Presentation the card applies, carried per section so a plugin can
    # override the card. None leaves the card's own setting in charge.
    show_empty: bool | None = None
    show_day_labels: bool | None = None
    show_title: bool | None = None
    show_icons: bool | None = None
    # Set when a section_template rendered: the section is this text rather
    # than a grid of days, and the days still travel for anyone who wants them.
    text: str | None = None
    layout: str | None = None
    variant: str | None = None
    color: str | None = None

    def as_dict(self) -> dict[str, Any]:
        """Return the section in the form the card receives it."""
        return {
            "key": self.key,
            "type": self.type,
            "title": self.title,
            "icon": self.icon,
            "days": [day.as_dict() for day in self.days],
            "error": self.error,
            # None means "whatever the card decided"; the card owns the default.
            "show_empty": self.show_empty,
            "show_day_labels": self.show_day_labels,
            "show_title": self.show_title,
            "show_icons": self.show_icons,
            "text": self.text,
            "layout": self.layout,
            "variant": self.variant,
            "color": self.color,
        }


@dataclass(frozen=True, slots=True)
class Window:
    """The run of local days a card is asking about.

    Days, not a span of hours. "Today" means the calendar day where Home
    Assistant is, so the bounds have to be built from local midnights: a fixed
    24 hour span would drift by an hour twice a year and put an evening event
    on the wrong day.
    """

    dates: tuple[date, ...]
    tz: tzinfo
    # How far the first day is from today, in days. Zero for the ordinary
    # card; -1 for one looking at yesterday. Carried on the window because
    # "is this today" is a question about the window rather than about the
    # day, and without it the first day of the window is the only answer
    # anything downstream could give.
    anchor: int = 0
    # The days this section will actually draw, when that is fewer than the
    # card fetched. A section's own `days` is applied after it has resolved,
    # so without this a provider cannot tell a day it is filling in from one
    # that is about to be thrown away. None means all of them.
    #
    # Kept apart from `dates` rather than replacing it. The offsets in the
    # payload and the "is this today" arithmetic are both counted from the
    # card's first day, and a window narrowed to what one section shows would
    # renumber them and call tomorrow today.
    shown: tuple[date, ...] | None = None

    @property
    def displayed(self) -> tuple[date, ...]:
        """Return the days that will be drawn, which may be fewer than fetched."""
        return self.shown if self.shown is not None else self.dates

    def distance(self, day: date) -> int:
        """Return how far a day is from today, in days."""
        return (day - self.dates[0]).days + self.anchor

    @property
    def start(self) -> datetime:
        """Return the first moment the window covers."""
        return self.midnight(self.dates[0])

    @property
    def end(self) -> datetime:
        """Return the first moment after the window, exclusive."""
        return self.midnight(self.dates[-1] + timedelta(days=1))

    def midnight(self, day: date) -> datetime:
        """Return local midnight at the start of a day."""
        return datetime.combine(day, datetime.min.time(), tzinfo=self.tz)

    def bounds(self, day: date) -> tuple[datetime, datetime]:
        """Return the half-open span of one local day."""
        return self.midnight(day), self.midnight(day + timedelta(days=1))

    def day_of(self, moment: datetime) -> date:
        """Return which of the window's days a moment falls on."""
        return moment.astimezone(self.tz).date()
