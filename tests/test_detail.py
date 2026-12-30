"""What the event dialog is given to put on screen.

The row has space for a clock and a label. Everything else an event knows —
where it is, which calendar it came from, how long it really runs — reaches
the dialog through ``data``, so these pin the keys it reads.
"""

from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo

import pytest
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import ServiceCall, SupportsResponse
from homeassistant.util import dt as dt_util

from custom_components.today_tomorrow.models import Window
from custom_components.today_tomorrow.providers.calendar import CalendarProvider

MELBOURNE = ZoneInfo("Australia/Melbourne")
TODAY = date(2026, 12, 30)


@pytest.fixture(autouse=True)
def _local_timezone():
    original = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(MELBOURNE)
    yield
    dt_util.set_default_time_zone(original)


def resolve(hass, events, config=None):
    hass.states.async_set("calendar.family", "on")

    async def _handle(call: ServiceCall) -> dict:
        return {call.data[ATTR_ENTITY_ID]: {"events": events}}

    hass.services.async_register(
        "calendar", "get_events", _handle, supports_response=SupportsResponse.ONLY
    )
    provider = CalendarProvider(hass)
    return provider.async_resolve(
        {"entity": "calendar.family", **(config or {})},
        Window(dates=(TODAY,), tz=MELBOURNE),
    )


async def test_the_place_is_given_a_key_of_its_own(hass) -> None:
    """`detail` joins the place to the span with a dot; the dialog wants it apart."""
    found = await resolve(
        hass,
        [
            {
                "summary": "Physio",
                "location": "12/1100 Pascoe Vale Road",
                "start": "2026-12-30T16:00:00+11:00",
                "end": "2026-12-30T16:30:00+11:00",
            }
        ],
    )
    (item,) = found[TODAY]
    assert item.data["location"] == "12/1100 Pascoe Vale Road"


async def test_an_event_with_no_place_says_nothing(hass) -> None:
    """Absent rather than empty, so the dialog can skip the line."""
    found = await resolve(
        hass,
        [
            {
                "summary": "Physio",
                "start": "2026-12-30T16:00:00+11:00",
                "end": "2026-12-30T16:30:00+11:00",
            }
        ],
    )
    (item,) = found[TODAY]
    assert "location" not in item.data


async def test_the_calendar_it_came_from_is_named(hass) -> None:
    """One section can hold several calendars, so the row has to say which."""
    found = await resolve(
        hass,
        [
            {
                "summary": "Physio",
                "start": "2026-12-30T16:00:00+11:00",
                "end": "2026-12-30T16:30:00+11:00",
            }
        ],
    )
    (item,) = found[TODAY]
    assert item.data["entity"] == "calendar.family"


async def test_a_multi_day_event_carries_its_real_first_and_last_day(hass) -> None:
    """The dialog writes the span out in full, which the clock alone cannot.

    Mira's stay, from the live calendar that turned this up: twenty days of
    it, drawn on a card that only knows about today.
    """
    found = await resolve(
        hass,
        [
            {
                "summary": "Mira's stay",
                "start": "2026-12-29T08:00:00+11:00",
                "end": "2027-01-17T18:00:00+11:00",
            }
        ],
    )
    (item,) = found[TODAY]
    assert item.data["multi_day"] is True
    assert item.data["day_number"] == 2
    assert item.data["day_count"] == 20
    assert item.data["first_day"] == "2026-12-29"
    assert item.data["last_day"] == "2027-01-17"
    # Its own times, not the day it is drawn on: the dialog pairs them with
    # the dates above, and the row no longer draws them at all.
    assert item.start.astimezone(MELBOURNE).isoformat() == "2026-12-29T08:00:00+11:00"
    assert item.end.astimezone(MELBOURNE).isoformat() == "2027-01-17T18:00:00+11:00"
