"""A control for moving the card off today.

Every other provider answers "what is on this day". This one answers "which
day", which makes it the odd one out: it reads nothing, and what it returns is
not information so much as a handle. The card's window starts at an offset
from today, and this is how that offset gets changed without editing the card.

It is still an ordinary provider, which is the point. It sits in the plugins
list in whatever order you want it, it can go inside a group alongside the
weather, and the control itself is a renderer registered under this type — so
the look of it is replaceable the same way every other provider's is.

Only one item, on the first day of the window. A control per day would be
three ways to do the same thing on a three-day card, and the question it
answers — where the card is pointing — has one answer however many days are
on show.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.helpers import config_validation as cv

from ..const import (
    CONF_SHOW_DAY_LABELS,
    CONF_SHOW_EMPTY,
    CONF_SHOW_TITLE,
    MAX_ANCHOR,
)
from ..models import Item, Window
from ..provider import Found, Provider

CONF_MIN = "min"
CONF_MAX = "max"
CONF_STEP = "step"
CONF_SHOW_LABEL = "show_label"
CONF_SHOW_TODAY = "show_today"
CONF_TODAY_LABEL = "today_label"

_OFFSET = vol.All(vol.Coerce(int), vol.Range(min=-MAX_ANCHOR, max=MAX_ANCHOR))

DATE_SCHEMA = vol.Schema(
    {
        # How far the control will go, in days from today. The defaults are
        # the furthest the card will go at all, so the arrows only ever stop
        # where someone asked them to.
        vol.Optional(CONF_MIN, default=-MAX_ANCHOR): _OFFSET,
        vol.Optional(CONF_MAX, default=MAX_ANCHOR): _OFFSET,
        # A press moves this many days. One by default, because stepping a day
        # at a time is what the arrows look like they do; set it to the card's
        # own day count to page through instead of sliding.
        vol.Optional(CONF_STEP, default=1): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=MAX_ANCHOR)
        ),
        vol.Optional(CONF_SHOW_LABEL, default=True): cv.boolean,
        # Off by default. The day name already comes back to today when it is
        # shown, and a second way to do the same thing is clutter on a control
        # this small — but that way has to be discovered, so anyone who would
        # rather say it out loud can.
        vol.Optional(CONF_SHOW_TODAY, default=False): cv.boolean,
        # What that button says. "Today" twice over — once as the day name and
        # once on the button beside it — is the most likely thing to want
        # changed, and a card worded in another language wants it too.
        vol.Optional(CONF_TODAY_LABEL, default="Today"): cv.string,
    }
)


class DateProvider(Provider):
    """Move the card's window backwards and forwards a day at a time."""

    type = "date"
    default_title = "Date"
    # Only ever seen if someone turns the heading back on, which the defaults
    # below switch off.
    default_icon = "mdi:calendar"

    config_schema = DATE_SCHEMA

    options = (
        {"name": CONF_MIN, "selector": {"number": {"min": -MAX_ANCHOR, "max": 0, "mode": "box"}}},
        {"name": CONF_MAX, "selector": {"number": {"min": 0, "max": MAX_ANCHOR, "mode": "box"}}},
        {"name": CONF_STEP, "selector": {"number": {"min": 1, "max": 7, "mode": "box"}}},
        {"name": CONF_SHOW_LABEL, "selector": {"boolean": {}}},
        {"name": CONF_SHOW_TODAY, "selector": {"boolean": {}}},
        {"name": CONF_TODAY_LABEL, "selector": {"text": {}}},
    )

    # A control, not a list. A day name beside it would be labelling the
    # arrows, a heading above it would be a row of furniture for two buttons,
    # and the days with no item on them are the rest of the window rather than
    # anything missing — so they are not drawn as empty either. All three stay
    # overridable per section, for anyone who wants it to read as a section.
    defaults = {
        CONF_SHOW_DAY_LABELS: False,
        CONF_SHOW_TITLE: False,
        CONF_SHOW_EMPTY: False,
    }

    async def async_resolve(self, config: Mapping[str, Any], window: Window) -> Found:
        """Return the one item the control is drawn from.

        The label is the plain ISO date rather than anything readable. How a
        date reads belongs to the browser, which knows the locale and the
        clock the person set — and a template that wants to word it itself has
        something unambiguous to start from.
        """
        day = window.dates[0]
        return {
            day: [
                Item(
                    label=day.isoformat(),
                    all_day=True,
                    data={
                        "date": day.isoformat(),
                        # Carried to the renderer so it can stop at the end of
                        # the range rather than offering a press that does
                        # nothing. The card enforces its own outer limit
                        # regardless; these are what this control was asked for.
                        "min": config[CONF_MIN],
                        "max": config[CONF_MAX],
                        "step": config[CONF_STEP],
                        "show_label": config[CONF_SHOW_LABEL],
                        "show_today": config[CONF_SHOW_TODAY],
                        "today_label": config[CONF_TODAY_LABEL],
                    },
                )
            ]
        }
