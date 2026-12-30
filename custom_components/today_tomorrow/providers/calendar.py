"""Reading a calendar entity, and the shape the subtypes build on.

Calendars are the useful primitive here rather than one source among several:
the workday integration publishes one, and so does the waste collection
schedule. Both of those are this provider with different labels, so the
fetching and the day arithmetic live here and are shared.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, tzinfo
from typing import Any

import voluptuous as vol
from homeassistant.components.calendar import DOMAIN as CALENDAR_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from ..models import Item, Window
from ..provider import Found, Provider, ProviderError

_LOGGER = logging.getLogger(__name__)

CONF_ENTITY = "entity"
CONF_LIMIT = "limit"
CONF_ALL_DAY = "all_day"
CONF_TIMED = "timed"
CONF_SHOW_SPAN = "show_span"
CONF_TOMORROW_BEFORE = "tomorrow_before"

SERVICE_GET_EVENTS = "get_events"

CALENDAR_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_ENTITY): cv.entity_domain(CALENDAR_DOMAIN),
        vol.Optional(CONF_LIMIT): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional(CONF_ALL_DAY, default=True): cv.boolean,
        vol.Optional(CONF_TIMED, default=True): cv.boolean,
        vol.Optional(CONF_SHOW_SPAN, default=True): cv.boolean,
        vol.Optional(CONF_TOMORROW_BEFORE): cv.time,
    }
)


@dataclass(frozen=True, slots=True)
class Event:
    """One calendar event, with its span already understood."""

    summary: str
    start: datetime | None
    end: datetime | None
    all_day: bool
    location: str | None
    description: str | None
    # The days of the window it falls on. Clipped to the window, so it answers
    # "where does this go" and not "how long is it".
    days: tuple[date, ...]
    # Its real first and last day, which the window may not contain. A trip
    # that started last week is on its fifth day today, and counting the days
    # that happen to be on the card would call it the first.
    first: date
    last: date
    # The offset the calendar stated, when that is not the one Home Assistant
    # would have used at the time. None for anything local, for an all-day
    # event, and for a platform that gave no usable zone.
    other_timezone: str | None = None


async def async_fetch_events(hass: HomeAssistant, entity_id: str, window: Window) -> list[Event]:
    """Return the events a calendar has in the window, oldest first.

    Asks through the ``calendar.get_events`` action rather than touching the
    entity: the action is the supported way in, it works for every calendar
    platform, and it is what resolves recurrence. The response is keyed by
    entity id because the action accepts several at once.
    """
    state = hass.states.get(entity_id)
    if state is None:
        # Worth checking up front: the action's own complaint about matching no
        # entities does not name the entity, and a renamed calendar is the most
        # common way a working card stops working.
        raise ProviderError(
            f"{entity_id} does not exist. It may have been renamed, "
            "or its integration may have failed to load."
        )

    if state.state == STATE_UNAVAILABLE:
        # The second most common way, and the one that reads as a bug in the
        # card: an action skips an unavailable entity rather than asking it, and
        # an action wanting a response that matched nothing fails outright. The
        # usual cause is an integration still retrying its setup, which leaves
        # the entity restored from the registry — there to be found, not there
        # to answer.
        raise ProviderError(
            f"{entity_id} is unavailable, so it has nothing to answer with. "
            "Check whether the integration behind it has finished starting."
        )

    try:
        response = await hass.services.async_call(
            CALENDAR_DOMAIN,
            SERVICE_GET_EVENTS,
            {
                ATTR_ENTITY_ID: entity_id,
                "start_date_time": window.start.isoformat(),
                "end_date_time": window.end.isoformat(),
            },
            blocking=True,
            return_response=True,
        )
    except HomeAssistantError as err:
        # A state can outlive the entity behind it. The check above asks the
        # state machine, but the action matches entities, so a calendar whose
        # integration is unloaded or part-way through a reload still looks
        # present and answers nothing. The action's own complaint names no
        # entity at all, which on a card holding several calendars says
        # nothing about which one to go and look at.
        raise ProviderError(f"{entity_id} could not be asked for its events: {err}") from err

    raw = (response or {}).get(entity_id, {}).get("events", [])
    events = [parsed for event in raw if (parsed := _parse(event, window)) is not None]
    events.sort(
        key=lambda event: (event.days[0], event.all_day is False, event.start or window.start)
    )
    return events


def _parse(event: Mapping[str, Any], window: Window) -> Event | None:
    """Return one event from the action's response, or None if unusable."""
    summary = (event.get("summary") or "").strip()
    start_raw = event.get("start")
    end_raw = event.get("end")
    if not start_raw or not end_raw:
        return None

    # An all-day event is given as plain dates, and its end is the day after
    # the last one it covers. A timed event is given with an offset.
    start_date = dt_util.parse_date(start_raw)
    end_date = dt_util.parse_date(end_raw)
    if start_date is not None and end_date is not None:
        last_date = end_date - timedelta(days=1)
        days = _span(start_date, last_date, window)
        if not days:
            return None
        return Event(
            summary=summary or "Busy",
            start=window.midnight(start_date),
            end=window.midnight(end_date),
            all_day=True,
            location=(event.get("location") or None),
            description=(event.get("description") or None),
            days=days,
            first=start_date,
            last=last_date,
        )

    start = dt_util.parse_datetime(start_raw)
    end = dt_util.parse_datetime(end_raw)
    if start is None or end is None:
        _LOGGER.debug("Skipping a calendar event with unreadable times: %s", event)
        return None

    # Read before the conversion below, which is what loses the zone. Either
    # end is enough: a flight booked in the zone it lands in starts local and
    # ends somewhere else, and that is worth saying as much as the reverse.
    other_timezone = _stated_offset(start, window) or _stated_offset(end, window)

    start = dt_util.as_local(start)
    end = dt_util.as_local(end)
    # The end is exclusive, so an event finishing exactly at midnight belongs
    # to the day before it and must not claim the next one.
    last = end - timedelta(microseconds=1)
    first_day = window.day_of(start)
    last_day = window.day_of(max(start, last))
    days = _span(first_day, last_day, window)
    if not days:
        return None
    return Event(
        summary=summary or "Busy",
        start=start,
        end=end,
        all_day=False,
        location=(event.get("location") or None),
        description=(event.get("description") or None),
        days=days,
        first=first_day,
        last=last_day,
        other_timezone=other_timezone,
    )


def _offset_text(delta: timedelta) -> str:
    """Return an offset written the way a calendar states it, like +10:00."""
    total = int(delta.total_seconds())
    sign = "-" if total < 0 else "+"
    hours, rest = divmod(abs(total), 3600)
    return f"{sign}{hours:02d}:{rest // 60:02d}"


def _stated_offset(moment: datetime, window: Window) -> str | None:
    """Return the offset a calendar gave, when it is not the local one.

    Compared against Home Assistant's offset *at that moment* rather than at
    today. Half a year's events sit an hour off the other half's wherever the
    clocks change, so comparing against now would call every winter event
    foreign all summer.

    UTC is not treated as a zone. Several integrations serialise in UTC as a
    storage convention rather than because the event belongs there, so
    counting it would mark ordinary local events as being somewhere else.
    """
    stated = moment.utcoffset()
    if stated is None or stated == timedelta(0):
        return None
    if stated == moment.astimezone(window.tz).utcoffset():
        return None
    return _offset_text(stated)


def _span(first: date, last: date, window: Window) -> tuple[date, ...]:
    """Return the window's days that an event covering first..last falls on.

    An event is shown on every day it touches, not only the day it starts.
    Something running from tonight into tomorrow afternoon is relevant to both
    days, and a request for only tomorrow should still see it.
    """
    return tuple(day for day in window.dates if first <= day <= last)


def _starts_early_on(event: Event, day: date, cutoff: time, zone: tzinfo) -> bool:
    """Whether an event is an early start on a given day.

    All-day events are never carried. Without a start time there is nothing
    for a cutoff to compare against, so every one of them would qualify and a
    birthday would arrive a day early for as long as the option was on.

    The comparison is against the event's own first day, so a trip already
    under way is not carried back: it is not starting early, it started.

    Read in the window's timezone rather than off the datetime as it arrives.
    The card's days are cut at midnight there, so "before nine" has to mean
    nine o'clock on the same clock that decided which day this is.
    """
    if event.all_day or event.start is None:
        return False
    return event.first == day and event.start.astimezone(zone).time() < cutoff


def _looking_ahead(window: Window) -> Window:
    """Return the window with the day after it added on the end.

    For fetching and reading only — the extra day is never drawn. It is there
    because the span arithmetic clips to the window, so an event that starts
    the day after the card would be discarded before anything could ask what
    time it began.
    """
    return Window(
        dates=(*window.dates, window.dates[-1] + timedelta(days=1)),
        tz=window.tz,
        anchor=window.anchor,
    )


def capped(items: list[Item], limit: int) -> list[Item]:
    """Return at most ``limit`` events, plus a row for anything left out.

    The counter is not itself an event, so a limit of three can produce four
    rows. That is deliberate: a day reading "Book club" when four things are on
    is a lie, and a card that quietly drops the school concert is worse than
    one that is a row taller than was asked for.
    """
    if len(items) <= limit:
        return items
    hidden = len(items) - limit
    return [
        *items[:limit],
        Item(
            label=f"+{hidden} more",
            icon="mdi:dots-horizontal",
            all_day=True,
            data={"hidden": hidden},
        ),
    ]


class CalendarProvider(Provider):
    """Show the events a calendar entity has on each day."""

    type = "calendar"
    default_title = "Calendar"
    default_icon = "mdi:calendar"
    config_schema = CALENDAR_SCHEMA

    options = (
        {
            "name": CONF_ENTITY,
            "required": True,
            "selector": {"entity": {"domain": CALENDAR_DOMAIN}},
        },
        {"name": CONF_LIMIT, "selector": {"number": {"min": 1, "max": 20, "mode": "box"}}},
        {"name": CONF_ALL_DAY, "selector": {"boolean": {}}},
        {"name": CONF_TIMED, "selector": {"boolean": {}}},
        {"name": CONF_SHOW_SPAN, "selector": {"boolean": {}}},
        {"name": CONF_TOMORROW_BEFORE, "selector": {"time": {}}},
    )

    async def async_resolve(self, config: Mapping[str, Any], window: Window) -> Found:
        """Return each day's events, and the next morning's if asked for."""
        cutoff: time | None = config.get(CONF_TOMORROW_BEFORE)
        # The day after the last one this section draws, which is not always
        # the last one the card fetched: a section can be set to show fewer
        # days than the card around it, and the days it drops are cut after
        # this runs. Aiming at the card's last day instead would carry onto a
        # row nobody sees, and leave the morning it was meant to rescue on a
        # day that is about to be thrown away.
        shown = window.displayed
        ahead = shown[-1] + timedelta(days=1) if cutoff is not None and shown else None
        events = await async_fetch_events(
            self.hass,
            config[CONF_ENTITY],
            # Stretching it is only needed when the section runs to the end of
            # the card. A shorter section is looking at a day already fetched.
            window if ahead is None or ahead in window.dates else _looking_ahead(window),
        )

        found: dict[date, list[Item]] = {}
        carried: list[Item] = []
        for event in events:
            if event.all_day and not config.get(CONF_ALL_DAY, True):
                continue
            if not event.all_day and not config.get(CONF_TIMED, True):
                continue
            for day in event.days:
                # The day after the card is in the window that was fetched but
                # is not one of the card's own, so it gets no row of its own.
                if day in window.dates:
                    found.setdefault(day, []).append(self._item(event, day, config))
            if ahead is not None and _starts_early_on(event, ahead, cutoff, window.tz):
                # Numbered against its own first day rather than the day it is
                # shown on: an event starting tomorrow is on its own first day,
                # and counting from the card's last day would call it day nought.
                carried.append(self._item(event, event.first, config, carried=True))

        # After the day's own events rather than in among them. They belong to
        # a different day, and sorting them by time would put a 7am flight
        # above this afternoon's appointments.
        if carried:
            found.setdefault(shown[-1], []).extend(carried)

        if (limit := config.get(CONF_LIMIT)) is not None:
            return {day: capped(items, limit) for day, items in found.items()}
        return found

    def _item(
        self,
        event: Event,
        day: date,
        config: Mapping[str, Any],
        *,
        carried: bool = False,
    ) -> Item:
        """Return the item for one event, on one of the days it covers.

        The times are passed through as they are rather than formatted. How a
        time reads is the browser's business: it knows the person's locale and
        whether they want a 24 hour clock, and Python here does not.
        """
        total = (event.last - event.first).days + 1
        number = (day - event.first).days + 1

        data: dict[str, Any] = {
            "all_day": event.all_day,
            # Always present, so a template can say "day 2 of 4" its own way
            # without having to work out the arithmetic from two timestamps.
            "day_number": number,
            "day_count": total,
            "first_day": event.first.isoformat(),
            "last_day": event.last.isoformat(),
            "multi_day": total > 1,
            # Which calendar it came from, so a dialog can name its source the
            # way Home Assistant's own event dialog does. The section title
            # will not do: one section can hold several calendars, and a card
            # is free to title it something else entirely.
            "entity": config[CONF_ENTITY],
        }
        if event.description:
            data["description"] = event.description
        if event.location:
            # Separately from `detail` as well as in it. There the place is
            # joined to the span with a dot, and splitting that string back
            # apart to give the place a line of its own would be guesswork.
            data["location"] = event.location
        if carried:
            # Which day this belongs to, because the time alone would not say.
            # A row reading 7:20 am on today's card is an hour already gone.
            data["tomorrow"] = True
        if event.other_timezone:
            # The time on the card has been converted into local time, so the
            # row says which offset it was actually booked in.
            data["other_timezone"] = event.other_timezone

        # Appended rather than replacing the location: a multi-day event is
        # the one most likely to have somewhere attached to it, and losing the
        # place to say which day it is would be a poor trade.
        detail = event.location
        if total > 1 and config.get(CONF_SHOW_SPAN, True):
            span = f"Day {number} of {total}"
            detail = f"{detail} · {span}" if detail else span

        return Item(
            label=event.summary,
            detail=detail,
            icon=self.default_icon,
            start=event.start,
            end=event.end,
            all_day=event.all_day,
            data=data,
        )

    def tracked_entities(self, config: Mapping[str, Any]) -> set[str]:
        """Refresh when the calendar's own state moves between events."""
        return {config[CONF_ENTITY]}
