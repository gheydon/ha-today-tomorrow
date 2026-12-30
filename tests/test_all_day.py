"""What marks an all-day event, and what must not be mistaken for one.

The card draws its badge from ``data["all_day"]`` rather than from the item's
own ``all_day`` flag, because that flag means "no time to draw" and every
provider without a clock sets it. These pin the difference, since the badge
is wrong the moment the two are confused.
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
DAYS = (date(2026, 12, 4),)


@pytest.fixture(autouse=True)
def _local_timezone():
    original = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(MELBOURNE)
    yield
    dt_util.set_default_time_zone(original)


def window() -> Window:
    return Window(dates=DAYS, tz=MELBOURNE)


def listing(hass, events):
    hass.states.async_set("calendar.family", "on")

    async def _handle(call: ServiceCall) -> dict:
        return {call.data[ATTR_ENTITY_ID]: {"events": events}}

    hass.services.async_register(
        "calendar", "get_events", _handle, supports_response=SupportsResponse.ONLY
    )
    return CalendarProvider(hass)


async def test_an_all_day_event_says_so_in_its_data(hass) -> None:
    provider = listing(
        hass, [{"summary": "Kiras birthday", "start": "2026-12-04", "end": "2026-12-05"}]
    )
    found = await provider.async_resolve({"entity": "calendar.family"}, window())
    item = found[DAYS[0]][0]
    assert item.all_day is True
    assert item.data["all_day"] is True


async def test_a_timed_event_says_so_too_rather_than_leaving_it_out(hass) -> None:
    """False, not absent: the badge tests for true, and so can a template."""
    provider = listing(
        hass,
        [
            {
                "summary": "Physio",
                "start": "2026-12-04T16:00:00+11:00",
                "end": "2026-12-04T16:30:00+11:00",
            }
        ],
    )
    found = await provider.async_resolve({"entity": "calendar.family"}, window())
    item = found[DAYS[0]][0]
    assert item.all_day is False
    assert item.data["all_day"] is False


async def test_the_counter_a_limit_leaves_is_not_an_all_day_event(hass) -> None:
    """It sets the item flag to avoid drawing a time, and must not be badged."""
    provider = listing(
        hass,
        [
            {
                "summary": f"Thing {n}",
                "start": f"2026-12-04T0{n}:00:00+11:00",
                "end": f"2026-12-04T0{n}:30:00+11:00",
            }
            for n in range(1, 5)
        ],
    )
    found = await provider.async_resolve({"entity": "calendar.family", "limit": 2}, window())
    counter = found[DAYS[0]][-1]
    assert counter.label == "+2 more"
    # The flag is set, so no time is drawn...
    assert counter.all_day is True
    # ...but there is nothing in data to badge it with.
    assert "all_day" not in counter.data
