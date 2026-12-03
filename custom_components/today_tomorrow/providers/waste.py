"""Which bins go out, and when.

The waste collection schedule integration publishes a calendar whose event
summaries are the collection streams — "General Waste", "Recycling", "Green
Waste". That is almost the finished thing: all this adds is an icon per stream
and the stream name on the item, so a renderer can colour a bin without
parsing the label.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from typing import Any

import voluptuous as vol
from homeassistant.components.calendar import DOMAIN as CALENDAR_DOMAIN
from homeassistant.helpers import config_validation as cv

from ..models import Item, Window
from ..provider import Found, Provider
from .calendar import CONF_ENTITY, async_fetch_events

CONF_ICONS = "icons"
CONF_EMPTY_LABEL = "empty_label"

DEFAULT_EMPTY_LABEL = "No collection"

# Matched against a lowercased summary, first hit wins, so the longer phrases
# come before the words they contain. Councils name their streams differently
# and nobody should have to configure this to get a sensible icon.
DEFAULT_ICONS: tuple[tuple[str, str], ...] = (
    ("hard waste", "mdi:sofa"),
    ("hard rubbish", "mdi:sofa"),
    ("green waste", "mdi:leaf"),
    ("food and garden", "mdi:leaf"),
    ("garden", "mdi:leaf"),
    ("organic", "mdi:leaf"),
    ("fogo", "mdi:leaf"),
    ("glass", "mdi:bottle-wine"),
    ("recycl", "mdi:recycle"),
    ("general", "mdi:trash-can"),
    ("landfill", "mdi:trash-can"),
    ("rubbish", "mdi:trash-can"),
    ("waste", "mdi:trash-can"),
)

FALLBACK_ICON = "mdi:trash-can-outline"

WASTE_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_ENTITY): cv.entity_domain(CALENDAR_DOMAIN),
        vol.Optional(CONF_ICONS, default=dict): vol.Schema({cv.string: cv.icon}),
        vol.Optional(CONF_EMPTY_LABEL, default=DEFAULT_EMPTY_LABEL): cv.string,
    }
)


def icon_for(summary: str, overrides: Mapping[str, str]) -> str:
    """Return the icon for a collection stream.

    Overrides are checked first and as substrings too, so a council calling it
    "Yellow lid" can be mapped without having to match the whole summary.
    """
    lowered = summary.casefold()
    for needle, icon in overrides.items():
        if needle.casefold() in lowered:
            return icon
    for needle, icon in DEFAULT_ICONS:
        if needle in lowered:
            return icon
    return FALLBACK_ICON


class WasteProvider(Provider):
    """Show the bins due on each day."""

    type = "waste"
    default_title = "Bins"
    default_icon = "mdi:trash-can"

    config_schema = WASTE_SCHEMA

    # `icons` is a free-form map of substring to icon, which no selector says
    # well, so it is left to YAML rather than described badly.
    options = (
        {
            "name": CONF_ENTITY,
            "required": True,
            "selector": {"entity": {"domain": CALENDAR_DOMAIN}},
        },
        {"name": CONF_EMPTY_LABEL, "selector": {"text": {}}},
    )

    async def async_resolve(self, config: Mapping[str, Any], window: Window) -> Found:
        """Return the collections on each day.

        A day with no collection gets an explicit item rather than being left
        out. The whole point of looking is to find out whether the bins go out,
        and silence does not answer that — on a two day card, at least. Over a
        week it turns into six rows of nothing, so an empty ``empty_label``
        turns the filler off.
        """
        events = await async_fetch_events(self.hass, config[CONF_ENTITY], window)
        overrides: Mapping[str, str] = config.get(CONF_ICONS) or {}
        empty_label = config.get(CONF_EMPTY_LABEL, DEFAULT_EMPTY_LABEL)

        found: dict[date, list[Item]] = {day: [] for day in window.dates}
        for event in events:
            for day in event.days:
                found[day].append(
                    Item(
                        label=event.summary,
                        icon=icon_for(event.summary, overrides),
                        all_day=True,
                        state="on",
                        data={"stream": event.summary},
                    )
                )

        if empty_label:
            for items in found.values():
                if not items:
                    items.append(
                        Item(
                            label=empty_label,
                            icon=FALLBACK_ICON,
                            all_day=True,
                            state="off",
                            placeholder=True,
                        )
                    )
        return found

    def tracked_entities(self, config: Mapping[str, Any]) -> set[str]:
        """Refresh when the collection calendar changes."""
        return {config[CONF_ENTITY]}
