"""Whether each day is a working day — or a school day, or both.

The workday integration's binary sensor cannot answer this. It is built with a
fixed ``days_offset`` and only ever reports on the one day that offset picks,
so asking it about tomorrow means a second config entry with an offset of one.
Its calendar entity has no such limit: it holds an event on every working day,
which makes any date answerable from the one entity.

Several calendars can be read at once, because "is it a workday" and "is it a
school day" are the same question asked of different calendars, and the answer
belongs on one line rather than in two sections of one row each.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any

import voluptuous as vol
from homeassistant.components.calendar import DOMAIN as CALENDAR_DOMAIN
from homeassistant.helpers import config_validation as cv

from ..models import Item, Window
from ..provider import Found, Provider
from .calendar import CONF_ENTITY, async_fetch_events

CONF_ENTITIES = "entities"
CONF_WORKING = "working_label"
CONF_OFF = "off_label"
CONF_ON_ICON = "working_icon"
CONF_OFF_ICON = "off_icon"
CONF_SHOW_OFF = "show_off"

DEFAULT_WORKING = "Workday"
DEFAULT_OFF = "Not a workday"
DEFAULT_ON_ICON = "mdi:briefcase"
DEFAULT_OFF_ICON = "mdi:briefcase-off"

# One calendar and what to call its two answers. Everything but the entity
# falls back to the plugin's own setting, so two calendars that differ only in
# name need one line each.
ENTRY_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_ENTITY): cv.entity_domain(CALENDAR_DOMAIN),
        vol.Optional(CONF_WORKING): cv.string,
        vol.Optional(CONF_OFF): cv.string,
        vol.Optional(CONF_ON_ICON): cv.icon,
        vol.Optional(CONF_OFF_ICON): cv.icon,
        vol.Optional(CONF_SHOW_OFF): cv.boolean,
    }
)

WORKDAY_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Exclusive(CONF_ENTITY, "source"): cv.entity_domain(CALENDAR_DOMAIN),
            vol.Exclusive(CONF_ENTITIES, "source"): vol.All(
                cv.ensure_list,
                vol.Length(min=1),
                [vol.Any(cv.entity_domain(CALENDAR_DOMAIN), ENTRY_SCHEMA)],
            ),
            vol.Optional(CONF_WORKING, default=DEFAULT_WORKING): cv.string,
            vol.Optional(CONF_OFF, default=DEFAULT_OFF): cv.string,
            vol.Optional(CONF_ON_ICON, default=DEFAULT_ON_ICON): cv.icon,
            vol.Optional(CONF_OFF_ICON, default=DEFAULT_OFF_ICON): cv.icon,
            vol.Optional(CONF_SHOW_OFF, default=True): cv.boolean,
        }
    ),
    # Exclusive() allows neither as well as one, and neither is not a usable
    # configuration. Said here so the message names both ways in.
    vol.Schema(
        vol.Any(
            {vol.Required(CONF_ENTITY): object, str: object},
            {vol.Required(CONF_ENTITIES): object, str: object},
            msg="a workday plugin needs 'entity', or 'entities' for several calendars",
        )
    ),
)


def entries(config: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Return the calendars to read, each with its own wording settled.

    One shape to resolve against, whether the card said ``entity``, a list of
    entity ids, or a list of mappings.
    """
    raw: Sequence[Any] = config.get(CONF_ENTITIES) or [config[CONF_ENTITY]]
    resolved: list[dict[str, Any]] = []
    for entry in raw:
        entry = {CONF_ENTITY: entry} if isinstance(entry, str) else dict(entry)
        for key, default in (
            (CONF_WORKING, DEFAULT_WORKING),
            (CONF_OFF, DEFAULT_OFF),
            (CONF_ON_ICON, DEFAULT_ON_ICON),
            (CONF_OFF_ICON, DEFAULT_OFF_ICON),
            (CONF_SHOW_OFF, True),
        ):
            # Absent, not falsy: show_off is a boolean, and False is an answer
            # rather than a gap to fill from the plugin above.
            if entry.get(key) is None:
                value = config.get(key)
                entry[key] = default if value is None else value
        resolved.append(entry)
    return resolved


class WorkdayProvider(Provider):
    """Say yes or no for each day, rather than listing events."""

    type = "workday"
    default_title = "Workday"
    default_icon = DEFAULT_ON_ICON

    config_schema = WORKDAY_SCHEMA

    # The form offers the single-calendar spelling. `entities`, a list of
    # mappings, is left to YAML: a form that could build it would be a worse
    # way to write it than the YAML is.
    options = (
        {
            "name": CONF_ENTITY,
            "required": True,
            "selector": {"entity": {"domain": CALENDAR_DOMAIN}},
        },
        {"name": CONF_WORKING, "selector": {"text": {}}},
        {"name": CONF_OFF, "selector": {"text": {}}},
        {"name": CONF_ON_ICON, "selector": {"icon": {}}},
        {"name": CONF_OFF_ICON, "selector": {"icon": {}}},
        {"name": CONF_SHOW_OFF, "selector": {"boolean": {}}},
    )

    async def async_resolve(self, config: Mapping[str, Any], window: Window) -> Found:
        """Return one yes-or-no item per calendar per day.

        Every day gets an item from every calendar by default, including the
        days that are not working days: a blank row would read as "nothing
        known" when the answer is in fact no, and knowing it is a day off is
        the useful half of the question. ``show_off: false`` turns that off
        per calendar, for the ones that are only worth mentioning when they
        say yes.
        """
        found: dict[date, list[Item]] = {day: [] for day in window.dates}

        for entry in entries(config):
            events = await async_fetch_events(self.hass, entry[CONF_ENTITY], window)
            working: set[date] = {day for event in events for day in event.days}
            for day in window.dates:
                on = day in working
                if not on and not entry[CONF_SHOW_OFF]:
                    # Asked for only the days this calendar says yes to. Worth
                    # having for a calendar read alongside others, where "no
                    # school" on every non-term day is noise rather than news.
                    continue
                found[day].append(
                    Item(
                        label=entry[CONF_WORKING] if on else entry[CONF_OFF],
                        icon=entry[CONF_ON_ICON] if on else entry[CONF_OFF_ICON],
                        state="on" if on else "off",
                        all_day=True,
                        data={"entity_id": entry[CONF_ENTITY]},
                    )
                )
        return found

    def tracked_entities(self, config: Mapping[str, Any]) -> set[str]:
        """Refresh when any of the calendars changes."""
        return {entry[CONF_ENTITY] for entry in entries(config)}
