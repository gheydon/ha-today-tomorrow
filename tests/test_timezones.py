"""Events a calendar stated in a timezone other than Home Assistant's.

The comparison has to be against the local offset *at the event's own moment*.
Where the clocks change, half the year's events are an hour off the other
half's, so comparing against today would call every winter event foreign all
summer — 182 of them on the instance this was written against.
"""

from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo

import pytest
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import ServiceCall, SupportsResponse
from homeassistant.util import dt as dt_util

from custom_components.today_tomorrow.models import Window
from custom_components.today_tomorrow.providers.calendar import CalendarProvider, _parse

MELBOURNE = ZoneInfo("Australia/Melbourne")
SUMMER = (date(2026, 12, 20), date(2026, 12, 21))
WINTER = (date(2026, 7, 20), date(2026, 7, 21))


@pytest.fixture(autouse=True)
def _local_timezone():
    original = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(MELBOURNE)
    yield
    dt_util.set_default_time_zone(original)


def window(*days: date) -> Window:
    return Window(dates=days or SUMMER, tz=MELBOURNE)


def stated(start: str, end: str, *, days: tuple[date, ...] = SUMMER) -> str | None:
    """Return what the provider made of one event's offsets."""
    event = _parse({"summary": "Something", "start": start, "end": end}, window(*days))
    assert event is not None
    return event.other_timezone


def test_an_event_from_another_zone_is_marked() -> None:
    """Queensland in December: +10:00 where Melbourne is +11:00."""
    assert stated("2026-12-20T09:00:00+10:00", "2026-12-20T10:00:00+10:00") == "+10:00"


def test_a_local_summer_event_is_not_marked() -> None:
    assert stated("2026-12-20T09:00:00+11:00", "2026-12-20T10:00:00+11:00") is None


def test_a_local_winter_event_is_not_marked() -> None:
    """The same +10:00 that is foreign in December is local in July.

    This is the one the naive comparison gets wrong, and the reason the offset
    is compared at the event's own moment rather than at today.
    """
    assert stated("2026-07-20T09:00:00+10:00", "2026-07-20T10:00:00+10:00", days=WINTER) is None


def test_the_same_offset_is_read_both_ways_across_the_year() -> None:
    """+10:00 is foreign in summer and local in winter; +11:00 the reverse."""
    assert stated("2026-12-20T09:00:00+10:00", "2026-12-20T10:00:00+10:00") == "+10:00"
    assert stated("2026-07-20T09:00:00+11:00", "2026-07-20T10:00:00+11:00", days=WINTER) == "+11:00"


def test_utc_is_not_treated_as_a_zone() -> None:
    """Withings and others serialise in UTC as storage, not as a location.

    Counting it would mark every one of those workouts as being somewhere
    else, when the instant is an ordinary local one.
    """
    assert stated("2026-12-20T01:59:00+00:00", "2026-12-20T02:30:00+00:00") is None
    assert stated("2026-12-20T01:59:00Z", "2026-12-20T02:30:00Z") is None


def test_an_event_that_ends_somewhere_else_is_marked() -> None:
    """A flight booked in the zone it lands in starts local and ends away."""
    assert stated("2026-12-20T09:00:00+11:00", "2026-12-20T11:00:00+10:00") == "+10:00"


def test_an_all_day_event_has_no_zone() -> None:
    event = _parse({"summary": "Camping", "start": "2026-12-20", "end": "2026-12-22"}, window())
    assert event is not None
    assert event.other_timezone is None


def test_a_half_hour_zone_is_written_in_full() -> None:
    """India is +05:30, so the minutes cannot be dropped."""
    assert stated("2026-12-20T09:00:00+05:30", "2026-12-20T10:00:00+05:30") == "+05:30"


def test_a_negative_offset_keeps_its_sign() -> None:
    assert stated("2026-12-20T09:00:00-05:00", "2026-12-20T10:00:00-05:00") == "-05:00"


async def test_the_card_is_told_which_offset_it_was(hass) -> None:
    """The whole point: it has to survive as far as the item."""
    hass.states.async_set("calendar.family", "on")

    async def _handle(call: ServiceCall) -> dict:
        return {
            call.data[ATTR_ENTITY_ID]: {
                "events": [
                    {
                        "summary": "Brisbane standup",
                        "start": "2026-12-20T09:00:00+10:00",
                        "end": "2026-12-20T10:00:00+10:00",
                    },
                    {
                        "summary": "Mrs Doubtfire",
                        "start": "2026-12-20T19:30:00+11:00",
                        "end": "2026-12-20T21:45:00+11:00",
                    },
                ]
            }
        }

    hass.services.async_register(
        "calendar", "get_events", _handle, supports_response=SupportsResponse.ONLY
    )
    provider = CalendarProvider(hass)
    found = await provider.async_resolve({"entity": "calendar.family"}, window())
    away, local = found[SUMMER[0]]
    assert away.data["other_timezone"] == "+10:00"
    # Absent rather than false: the card reads its presence as the answer.
    assert "other_timezone" not in local.data


def test_the_local_time_is_still_what_gets_shown() -> None:
    """Marking it must not change where the event sits or when it reads as."""
    event = _parse(
        {
            "summary": "Brisbane standup",
            "start": "2026-12-20T09:00:00+10:00",
            "end": "2026-12-20T10:00:00+10:00",
        },
        window(),
    )
    assert event is not None
    # 09:00 in Brisbane is 10:00 in Melbourne, and that is what the card draws.
    assert event.start.hour == 10
    assert event.start.utcoffset().total_seconds() == 11 * 3600
