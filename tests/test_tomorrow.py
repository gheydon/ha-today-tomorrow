"""`tomorrow_before`: the next day's early starts, shown on the card's last day.

The point is a card holding only today not hiding a 7am flight. Everything
here turns on three questions: which events qualify, which day they land on,
and that the day after the card never gets a column of its own.
"""

from __future__ import annotations

from datetime import date, time
from zoneinfo import ZoneInfo

import pytest
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import ServiceCall, SupportsResponse
from homeassistant.util import dt as dt_util

from custom_components.today_tomorrow.models import Window
from custom_components.today_tomorrow.provider import ProviderRegistry
from custom_components.today_tomorrow.providers.calendar import CalendarProvider
from custom_components.today_tomorrow.resolver import async_resolve

MELBOURNE = ZoneInfo("Australia/Melbourne")
TODAY = date(2026, 12, 4)
TOMORROW = date(2026, 12, 5)


@pytest.fixture(autouse=True)
def _local_timezone():
    original = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(MELBOURNE)
    yield
    dt_util.set_default_time_zone(original)


def window(*days: date) -> Window:
    return Window(dates=days or (TODAY,), tz=MELBOURNE)


def listing(hass, events):
    """Stand in for the calendar, recording the window it was asked about."""
    hass.states.async_set("calendar.family", "on")
    asked: dict[str, str] = {}

    async def _handle(call: ServiceCall) -> dict:
        asked["start"] = call.data["start_date_time"]
        asked["end"] = call.data["end_date_time"]
        return {call.data[ATTR_ENTITY_ID]: {"events": events}}

    hass.services.async_register(
        "calendar", "get_events", _handle, supports_response=SupportsResponse.ONLY
    )
    return CalendarProvider(hass), asked


def timed(summary: str, day: date, start: str, end: str) -> dict:
    return {
        "summary": summary,
        "start": f"{day.isoformat()}T{start}:00+11:00",
        "end": f"{day.isoformat()}T{end}:00+11:00",
    }


async def test_an_early_start_tomorrow_is_shown_on_today(hass) -> None:
    provider, _ = listing(hass, [timed("Flight JQ 504", TOMORROW, "07:20", "08:55")])
    found = await provider.async_resolve(
        {"entity": "calendar.family", "tomorrow_before": time(9, 0)}, window()
    )
    assert list(found) == [TODAY]
    item = found[TODAY][0]
    assert item.label == "Flight JQ 504"
    assert item.data["tomorrow"] is True
    # The instant is untouched — tomorrow at 7:20 where the card is. Read in
    # the window's zone rather than as it serialises, since Home Assistant's
    # own zone is somewhere else under test and that is not what moved.
    assert item.start is not None
    assert item.start.astimezone(MELBOURNE).date() == TOMORROW
    assert item.start.astimezone(MELBOURNE).hour == 7


async def test_a_later_start_tomorrow_is_left_alone(hass) -> None:
    provider, _ = listing(hass, [timed("Physio", TOMORROW, "16:00", "16:30")])
    found = await provider.async_resolve(
        {"entity": "calendar.family", "tomorrow_before": time(9, 0)}, window()
    )
    assert found == {}


async def test_an_all_day_event_tomorrow_is_not_carried(hass) -> None:
    """It has no start time, so there is nothing for the cutoff to compare."""
    provider, _ = listing(
        hass, [{"summary": "Kiras birthday", "start": "2026-12-05", "end": "2026-12-06"}]
    )
    found = await provider.async_resolve(
        {"entity": "calendar.family", "tomorrow_before": time(9, 0)}, window()
    )
    assert found == {}


async def test_a_carried_event_is_numbered_from_its_own_first_day(hass) -> None:
    """Counting from the day it is shown on would make it day nought."""
    provider, _ = listing(
        hass,
        [
            {
                "summary": "Trip",
                "start": "2026-12-05T06:00:00+11:00",
                "end": "2026-12-07T18:00:00+11:00",
            }
        ],
    )
    found = await provider.async_resolve(
        {"entity": "calendar.family", "tomorrow_before": time(9, 0)}, window()
    )
    item = found[TODAY][0]
    assert item.data["day_number"] == 1
    assert item.data["day_count"] == 3
    assert item.detail == "Day 1 of 3"


async def test_carried_events_come_after_the_days_own(hass) -> None:
    """They belong to another day, so they do not sort in among these."""
    provider, _ = listing(
        hass,
        [
            timed("Physio", TODAY, "16:00", "16:30"),
            timed("Flight JQ 504", TOMORROW, "07:20", "08:55"),
        ],
    )
    found = await provider.async_resolve(
        {"entity": "calendar.family", "tomorrow_before": time(9, 0)}, window()
    )
    assert [item.label for item in found[TODAY]] == ["Physio", "Flight JQ 504"]


async def test_the_day_after_the_card_gets_no_column_of_its_own(hass) -> None:
    """It is fetched to be read, not to be drawn."""
    provider, _ = listing(
        hass,
        [
            timed("Flight JQ 504", TOMORROW, "07:20", "08:55"),
            timed("Physio", TOMORROW, "16:00", "16:30"),
        ],
    )
    found = await provider.async_resolve(
        {"entity": "calendar.family", "tomorrow_before": time(9, 0)}, window()
    )
    assert TOMORROW not in found


async def test_only_the_last_day_carries_on_a_longer_card(hass) -> None:
    """Tomorrow's own events are already there in full, so nothing doubles up."""
    day_after = date(2026, 12, 6)
    provider, _ = listing(
        hass,
        [
            timed("Flight JQ 504", TOMORROW, "07:20", "08:55"),
            timed("Early swim", day_after, "06:30", "07:30"),
        ],
    )
    found = await provider.async_resolve(
        {"entity": "calendar.family", "tomorrow_before": time(9, 0)},
        window(TODAY, TOMORROW),
    )
    # The flight is on its own day once, not carried back onto today as well.
    assert found.get(TODAY, []) == []
    assert [item.label for item in found[TOMORROW]] == ["Flight JQ 504", "Early swim"]
    assert "tomorrow" not in found[TOMORROW][0].data
    assert found[TOMORROW][1].data["tomorrow"] is True


async def test_the_extra_day_is_only_fetched_when_asked_for(hass) -> None:
    provider, asked = listing(hass, [])
    await provider.async_resolve({"entity": "calendar.family"}, window())
    plain = asked["end"]
    await provider.async_resolve(
        {"entity": "calendar.family", "tomorrow_before": time(9, 0)}, window()
    )
    assert asked["end"] > plain


async def test_turning_timed_events_off_turns_the_carrying_off_too(hass) -> None:
    provider, _ = listing(hass, [timed("Flight JQ 504", TOMORROW, "07:20", "08:55")])
    found = await provider.async_resolve(
        {"entity": "calendar.family", "tomorrow_before": time(9, 0), "timed": False},
        window(),
    )
    assert found == {}


async def test_a_section_shorter_than_the_card_carries_onto_its_own_last_day(hass) -> None:
    """The day after the *section*, not the day after the card.

    A card showing today and tomorrow for the bins, with a calendar section
    set to today only, is an ordinary arrangement. A section's `days` is
    applied after it has resolved, so aiming at the card's last day carried
    onto a row that was then cut, and left the morning it was meant to rescue
    on a day nobody sees.
    """
    registry = ProviderRegistry()
    provider, _ = listing(
        hass,
        [
            timed("Appointment with the doctor", TOMORROW, "09:00", "09:10"),
            timed("Physio", TODAY, "16:00", "16:30"),
        ],
    )
    registry.register(provider)

    sections = await async_resolve(
        hass,
        registry,
        [
            {
                "type": "calendar",
                "entity": "calendar.family",
                "days": 1,
                "tomorrow_before": time(11, 0),
            }
        ],
        window(TODAY, TOMORROW),
    )

    (section,) = sections
    (day,) = section.days
    assert day.day == TODAY
    assert [item.label for item in day.items] == ["Physio", "Appointment with the doctor"]
    assert day.items[1].data["tomorrow"] is True


async def test_a_section_the_full_length_of_the_card_is_unchanged(hass) -> None:
    """The ordinary case still looks one day past the end of the card."""
    registry = ProviderRegistry()
    provider, _ = listing(hass, [timed("Appointment with the doctor", TOMORROW, "09:00", "09:10")])
    registry.register(provider)

    sections = await async_resolve(
        hass,
        registry,
        [{"type": "calendar", "entity": "calendar.family", "tomorrow_before": time(11, 0)}],
        window(TODAY, TOMORROW),
    )

    (section,) = sections
    # Tomorrow's own day, drawn in its own right, so nothing is carried back.
    assert [item.label for item in section.days[0].items] == []
    assert [item.label for item in section.days[1].items] == ["Appointment with the doctor"]
    assert "tomorrow" not in section.days[1].items[0].data


def test_a_window_shows_every_day_it_fetched_by_default() -> None:
    """`shown` is what a section kept; unset means it kept all of them."""
    assert window(TODAY, TOMORROW).displayed == (TODAY, TOMORROW)
