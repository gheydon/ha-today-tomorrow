"""Bin lids, and the bin-night wording built on top of them."""

from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo

import pytest
from homeassistant.util import dt as dt_util

from custom_components.today_tomorrow import restyle
from custom_components.today_tomorrow.models import Day, Item, Window
from custom_components.today_tomorrow.providers import calendar as waste_calendar
from custom_components.today_tomorrow.providers import waste
from custom_components.today_tomorrow.providers.waste import WasteProvider, lid_for

MELBOURNE = ZoneInfo("Australia/Melbourne")
DAYS = (date(2026, 12, 4), date(2026, 12, 5))


@pytest.fixture(autouse=True)
def _local_timezone():
    """Run with Melbourne as the local timezone, as the instance would."""
    original = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(MELBOURNE)
    yield
    dt_util.set_default_time_zone(original)


def window(*days: date) -> Window:
    """Return a window over the given days, in Melbourne."""
    return Window(dates=days or DAYS, tz=MELBOURNE)


BIN_NIGHT = """
{%- macro bins(items) -%}
  {%- for i in items -%}
    {{- i.label | lower }}{{ ' (' ~ i.data.lid ~ ' lid) bin' if i.data.lid }}
    {%- if not loop.last %}{{ ' and ' if loop.revindex0 == 1 else ', ' }}{% endif -%}
  {%- endfor -%}
{%- endmacro -%}
{%- set out = today | selectattr('state', 'eq', 'on') | list -%}
{%- set next = tomorrow | selectattr('state', 'eq', 'on') | list -%}
{%- set due = out if out else next -%}
{%- if due -%}
Bin night – {{ due | map(attribute='label') | map('capitalize') | join(', ') }}
Put out the {{ bins(due) }}. Collection is {{ 'today' if out else 'tomorrow' }}.
{%- endif -%}
"""


def collection(offset: int, streams: list[str]) -> Day:
    """Return a day of bins shaped the way the waste provider shapes them."""
    return Day(
        day=DAYS[offset],
        offset=offset,
        items=[
            Item(label=s, state="on", all_day=True, data={"stream": s, "lid": lid_for(s, {})})
            for s in streams
        ]
        or [Item(label="No collection", state="off", placeholder=True, all_day=True)],
    )


def test_lids_follow_the_standard_colours() -> None:
    """AS 4123.7, which is why these are known rather than configured."""
    assert lid_for("General Waste", {}) == "red"
    assert lid_for("Recycling", {}) == "yellow"
    assert lid_for("Food and Garden Waste", {}) == "green"
    assert lid_for("Glass", {}) == "purple"


def test_a_stream_with_no_lid_says_so() -> None:
    """Hard waste is a pile on the nature strip, not a bin."""
    assert lid_for("Hard Waste", {}) is None
    assert lid_for("Something nobody has heard of", {}) is None


def test_a_lid_can_be_overridden_by_substring() -> None:
    """Councils name the streams; the override follows their wording."""
    assert lid_for("Yellow lid recycling", {"yellow lid": "yellow"}) == "yellow"
    assert lid_for("General Waste", {"general": ""}) is None


async def test_bin_night_reads_like_the_notification(hass) -> None:
    """The wording the alert on the phone uses, rebuilt from the card's data."""
    text = restyle.render_section(
        hass,
        {"section_template": BIN_NIGHT},
        [collection(0, []), collection(1, ["General Waste", "Recycling", "Glass"])],
    )
    assert text.splitlines() == [
        "Bin night – General waste, Recycling, Glass",
        "Put out the general waste (red lid) bin, recycling (yellow lid) bin "
        "and glass (purple lid) bin. Collection is tomorrow.",
    ]


async def test_bin_night_says_today_when_the_bins_are_today(hass) -> None:
    """Today beats tomorrow: it is the sooner of the two."""
    text = restyle.render_section(
        hass,
        {"section_template": BIN_NIGHT},
        [collection(0, ["Glass"]), collection(1, ["Recycling"])],
    )
    assert text.endswith("Put out the glass (purple lid) bin. Collection is today.")


async def test_bin_night_joins_two_bins_without_a_comma(hass) -> None:
    """ "A and B", not "A, and B" — the phone does not use an Oxford comma."""
    text = restyle.render_section(
        hass,
        {"section_template": BIN_NIGHT},
        [collection(0, []), collection(1, ["General Waste", "Food and Garden Waste"])],
    )
    assert "the general waste (red lid) bin and food and garden waste (green lid) bin" in text


async def test_bin_night_is_blank_when_no_bins_go_out(hass) -> None:
    """Blank is what hide_when_empty acts on, so the card drops the section.

    The placeholder row the provider adds is not a collection, so it must not
    keep the section alive.
    """
    text = restyle.render_section(
        hass, {"section_template": BIN_NIGHT}, [collection(0, []), collection(1, [])]
    )
    assert text.strip() == ""


async def test_bin_night_does_not_call_hard_waste_a_bin(hass) -> None:
    """A stream with no lid is not wheeled out, so it is not called a bin."""
    text = restyle.render_section(
        hass,
        {"section_template": BIN_NIGHT},
        [collection(0, []), collection(1, ["Green Waste", "Hard Waste"])],
    )
    assert text.endswith(
        "Put out the green waste (green lid) bin and hard waste. Collection is tomorrow."
    )


async def test_the_waste_provider_puts_the_lid_on_the_item(hass, monkeypatch) -> None:
    """End to end: the lid reaches the template through the provider's data.

    The wording tests build items by hand, so this is the one that would catch
    the lid never being attached in the first place.
    """
    day = date(2026, 12, 5)

    async def _two(hass_, entity_id, win):
        return [
            waste_calendar.Event(
                summary=summary,
                start=None,
                end=None,
                all_day=True,
                location=None,
                description=None,
                days=(day,),
                first=day,
                last=day,
            )
            for summary in ("General Waste", "Hard Waste")
        ]

    monkeypatch.setattr(waste, "async_fetch_events", _two)
    found = await WasteProvider(hass).async_resolve(
        {"entity": "calendar.bins", "icons": {}, "lids": {}, "empty_label": ""},
        window(day),
    )
    assert [(i.label, i.data["lid"]) for i in found[day]] == [
        ("General Waste", "red"),
        ("Hard Waste", None),
    ]

    text = restyle.render_section(
        hass, {"section_template": BIN_NIGHT}, [Day(day=day, offset=0, items=found[day])]
    )
    assert text.splitlines() == [
        "Bin night – General waste, Hard waste",
        "Put out the general waste (red lid) bin and hard waste. Collection is today.",
    ]
