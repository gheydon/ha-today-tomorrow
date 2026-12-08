"""Multi-day events: which day of how many, and counting from the right place."""

from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo

import pytest
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from custom_components.today_tomorrow.models import Window
from custom_components.today_tomorrow.provider import ProviderError
from custom_components.today_tomorrow.providers.calendar import CalendarProvider, _parse

MELBOURNE = ZoneInfo("Australia/Melbourne")
DAYS = (date(2026, 12, 4), date(2026, 12, 5))


@pytest.fixture(autouse=True)
def _local_timezone():
    original = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(MELBOURNE)
    yield
    dt_util.set_default_time_zone(original)


def window(*days: date) -> Window:
    return Window(dates=days or DAYS, tz=MELBOURNE)


def listing(hass, events):
    """Stand in for the calendar entity and its get_events action."""
    hass.states.async_set("calendar.family", "on")

    async def _handle(call: ServiceCall) -> dict:
        return {call.data[ATTR_ENTITY_ID]: {"events": events}}

    hass.services.async_register(
        "calendar", "get_events", _handle, supports_response=SupportsResponse.ONLY
    )
    return CalendarProvider(hass)


def test_a_one_day_event_spans_one_day() -> None:
    event = _parse(
        {"summary": "School concert", "start": "2026-12-04", "end": "2026-12-05"}, window()
    )
    assert (event.first, event.last) == (DAYS[0], DAYS[0])


def test_an_all_day_events_last_day_is_the_day_before_its_end() -> None:
    """The end is exclusive, which is the usual way to be off by one here."""
    event = _parse({"summary": "Camping", "start": "2026-12-04", "end": "2026-12-08"}, window())
    assert (event.first, event.last) == (date(2026, 12, 4), date(2026, 12, 7))


def test_the_span_is_not_clipped_to_the_window() -> None:
    """A trip that started last week is on its fifth day, not its first."""
    event = _parse({"summary": "Camping", "start": "2026-11-30", "end": "2026-12-08"}, window())
    assert event.first == date(2026, 11, 30)
    # Only the window's days are where it gets drawn.
    assert event.days == DAYS


async def test_a_multi_day_event_says_which_day_it_is_on(hass) -> None:
    provider = listing(hass, [{"summary": "Camping", "start": "2026-12-04", "end": "2026-12-08"}])
    found = await provider.async_resolve({"entity": "calendar.family"}, window())
    assert found[DAYS[0]][0].detail == "Day 1 of 4"
    assert found[DAYS[1]][0].detail == "Day 2 of 4"


async def test_a_single_day_event_is_not_called_day_1_of_1(hass) -> None:
    """Saying so would be noise on every ordinary event on the card."""
    provider = listing(hass, [{"summary": "Concert", "start": "2026-12-04", "end": "2026-12-05"}])
    found = await provider.async_resolve({"entity": "calendar.family"}, window())
    assert found[DAYS[0]][0].detail is None


async def test_the_day_count_continues_from_before_the_window(hass) -> None:
    """The point of carrying the real first day rather than the window's."""
    provider = listing(hass, [{"summary": "Camping", "start": "2026-11-30", "end": "2026-12-08"}])
    found = await provider.async_resolve({"entity": "calendar.family"}, window())
    assert found[DAYS[0]][0].detail == "Day 5 of 8"


async def test_a_location_is_kept_alongside_the_span(hass) -> None:
    """A multi-day event is the one most likely to have a place attached."""
    provider = listing(
        hass,
        [
            {
                "summary": "Camping",
                "start": "2026-12-04",
                "end": "2026-12-06",
                "location": "Wilsons Prom",
            }
        ],
    )
    found = await provider.async_resolve({"entity": "calendar.family"}, window())
    assert found[DAYS[0]][0].detail == "Wilsons Prom · Day 1 of 2"


async def test_the_span_can_be_turned_off(hass) -> None:
    provider = listing(hass, [{"summary": "Camping", "start": "2026-12-04", "end": "2026-12-08"}])
    found = await provider.async_resolve(
        {"entity": "calendar.family", "show_span": False}, window()
    )
    assert found[DAYS[0]][0].detail is None


async def test_every_event_carries_its_span_for_a_template(hass) -> None:
    """Even with the detail turned off, so wording it stays possible."""
    provider = listing(hass, [{"summary": "Camping", "start": "2026-12-04", "end": "2026-12-08"}])
    found = await provider.async_resolve(
        {"entity": "calendar.family", "show_span": False}, window()
    )
    data = found[DAYS[1]][0].data
    assert data["day_number"] == 2
    assert data["day_count"] == 4
    assert data["multi_day"] is True
    assert data["first_day"] == "2026-12-04"
    assert data["last_day"] == "2026-12-07"


async def test_a_timed_event_crossing_midnight_is_two_days(hass) -> None:
    """A night shift is day 1 then day 2, not one row on the day it started."""
    provider = listing(
        hass,
        [
            {
                "summary": "Night shift",
                "start": "2026-12-04T22:00:00+11:00",
                "end": "2026-12-05T06:00:00+11:00",
            }
        ],
    )
    found = await provider.async_resolve({"entity": "calendar.family"}, window())
    assert found[DAYS[0]][0].detail == "Day 1 of 2"
    assert found[DAYS[1]][0].detail == "Day 2 of 2"


async def test_an_event_ending_at_midnight_is_still_one_day(hass) -> None:
    """The end is exclusive, so it must not claim the next day."""
    provider = listing(
        hass,
        [
            {
                "summary": "Party",
                "start": "2026-12-04T21:00:00+11:00",
                "end": "2026-12-05T00:00:00+11:00",
            }
        ],
    )
    found = await provider.async_resolve({"entity": "calendar.family"}, window())
    assert DAYS[1] not in found
    assert found[DAYS[0]][0].detail is None


def haunted(hass):
    """A calendar whose state is there and whose entity is not.

    What Home Assistant does when an action asking for a response matches no
    entity, which is not the same as the entity being gone: the state machine
    still has it.
    """
    hass.states.async_set("calendar.family", "on")

    async def _handle(call: ServiceCall) -> dict:
        raise HomeAssistantError(
            "Service call requested response data but did not match any entities"
        )

    hass.services.async_register(
        "calendar", "get_events", _handle, supports_response=SupportsResponse.ONLY
    )
    return CalendarProvider(hass)


async def test_an_unavailable_calendar_says_so(hass) -> None:
    """What a calendar looks like while its integration is still retrying.

    The state is restored from the registry, so it is there to be found; the
    entity behind it is not there to be asked, and the action skips it.
    """
    provider = haunted(hass)
    hass.states.async_set("calendar.family", "unavailable", {"restored": True})
    with pytest.raises(ProviderError, match="calendar.family is unavailable"):
        await provider.async_resolve({"entity": "calendar.family"}, window())


async def test_an_unavailable_calendar_is_not_called_at_all(hass) -> None:
    """Asking an entity that cannot answer is a round trip for a worse message."""
    asked = []

    async def _handle(call: ServiceCall) -> dict:
        asked.append(call.data[ATTR_ENTITY_ID])
        return {call.data[ATTR_ENTITY_ID]: {"events": []}}

    hass.states.async_set("calendar.family", "unavailable", {"restored": True})
    hass.services.async_register(
        "calendar", "get_events", _handle, supports_response=SupportsResponse.ONLY
    )
    with pytest.raises(ProviderError):
        await CalendarProvider(hass).async_resolve({"entity": "calendar.family"}, window())
    assert asked == []


async def test_a_calendar_with_no_entity_behind_it_is_named(hass) -> None:
    """The action's own complaint names nothing, so the card must."""
    provider = haunted(hass)
    with pytest.raises(ProviderError, match="calendar.family could not be asked"):
        await provider.async_resolve({"entity": "calendar.family"}, window())


async def test_the_reason_the_action_gave_is_kept(hass) -> None:
    """Named, but not reworded into a guess: what went wrong is still there."""
    provider = haunted(hass)
    with pytest.raises(ProviderError, match="did not match any entities"):
        await provider.async_resolve({"entity": "calendar.family"}, window())
