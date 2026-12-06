"""Moving the card off today, and the control that does it."""

from __future__ import annotations

from datetime import date, timedelta
from zoneinfo import ZoneInfo

import pytest
import voluptuous as vol
from homeassistant.util import dt as dt_util

from custom_components.today_tomorrow.const import MAX_ANCHOR
from custom_components.today_tomorrow.models import Item, Window
from custom_components.today_tomorrow.provider import Provider, ProviderRegistry
from custom_components.today_tomorrow.providers.date import DateProvider
from custom_components.today_tomorrow.providers.group import GroupProvider
from custom_components.today_tomorrow.resolver import (
    OFFSET_SCHEMA,
    async_resolve,
    window_for,
)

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


def today() -> date:
    """Return the local date the instance would call today."""
    return dt_util.now(MELBOURNE).date()


class _Says(Provider):
    """A provider that returns the label it was configured with."""

    type = "says"
    default_title = "Says"
    default_icon = None
    config_schema = None

    async def async_resolve(self, config, win):
        return {day: [Item(label=config["label"])] for day in win.dates}


@pytest.fixture
def registry(hass, monkeypatch):
    """A registry holding the stub, the date control and the group."""
    built = ProviderRegistry()
    built.register(_Says(hass))
    built.register(DateProvider(hass))
    built.register(GroupProvider(hass))

    class _Runtime:
        registry = built

    monkeypatch.setattr(
        "custom_components.today_tomorrow.runtime.runtime_for", lambda _hass: _Runtime()
    )
    return built


# --- the window ------------------------------------------------------------


def test_a_window_still_starts_today_by_default() -> None:
    """Every card that never heard of an offset keeps the behaviour it had."""
    assert window_for(None, 2).dates == (today(), today() + timedelta(days=1))


def test_an_offset_moves_where_the_window_starts() -> None:
    """Yesterday, today and tomorrow is a three day window starting at -1."""
    assert window_for(None, 3, -1).dates == (
        today() - timedelta(days=1),
        today(),
        today() + timedelta(days=1),
    )


def test_an_offset_keeps_the_window_the_length_it_asked_for() -> None:
    """Stepping slides the window along; it does not stretch it."""
    assert window_for(None, 2, 5).dates == (
        today() + timedelta(days=5),
        today() + timedelta(days=6),
    )


def test_the_offset_is_capped_in_both_directions() -> None:
    """A stuck arrow should stop rather than walk into the next century."""
    assert OFFSET_SCHEMA(-MAX_ANCHOR) == -MAX_ANCHOR
    assert OFFSET_SCHEMA(MAX_ANCHOR) == MAX_ANCHOR
    with pytest.raises(vol.Invalid):
        OFFSET_SCHEMA(MAX_ANCHOR + 1)
    with pytest.raises(vol.Invalid):
        OFFSET_SCHEMA(-MAX_ANCHOR - 1)


# --- the control -----------------------------------------------------------


async def test_the_control_is_one_item_on_the_first_day(hass) -> None:
    """Where the card is pointing has one answer, however many days show."""
    found = await DateProvider(hass).async_resolve(DateProvider.config_schema({}), window(*DAYS))
    assert list(found) == [DAYS[0]]
    assert [item.label for item in found[DAYS[0]]] == ["2026-12-04"]


async def test_the_control_carries_the_limits_it_was_given(hass) -> None:
    """The renderer stops at the end of the range rather than guessing."""
    options = DateProvider.config_schema({"min": -1, "max": 1, "step": 2})
    found = await DateProvider(hass).async_resolve(options, window(*DAYS))
    data = found[DAYS[0]][0].data
    assert (data["min"], data["max"], data["step"]) == (-1, 1, 2)
    assert data["show_label"] is True


async def test_the_today_button_is_off_until_it_is_asked_for(hass) -> None:
    """The day name already comes back; a second way to is opt-in."""
    found = await DateProvider(hass).async_resolve(DateProvider.config_schema({}), window(*DAYS))
    assert found[DAYS[0]][0].data["show_today"] is False


async def test_the_today_button_reaches_the_renderer_when_asked_for(hass) -> None:
    """Whether to draw it is the renderer's to know, not the card's."""
    options = DateProvider.config_schema({"show_today": True})
    found = await DateProvider(hass).async_resolve(options, window(*DAYS))
    assert found[DAYS[0]][0].data["show_today"] is True


async def test_the_today_button_says_today_unless_told_otherwise(hass) -> None:
    """The common case needs no configuring."""
    found = await DateProvider(hass).async_resolve(DateProvider.config_schema({}), window(*DAYS))
    assert found[DAYS[0]][0].data["today_label"] == "Today"


async def test_the_today_button_can_be_reworded(hass) -> None:
    """Said twice on one line, or said in another language."""
    options = DateProvider.config_schema({"show_today": True, "today_label": "Heute"})
    found = await DateProvider(hass).async_resolve(options, window(*DAYS))
    assert found[DAYS[0]][0].data["today_label"] == "Heute"


def test_the_limits_default_to_as_far_as_the_card_will_go() -> None:
    """Unconfigured arrows stop only where the card itself stops."""
    options = DateProvider.config_schema({})
    assert (options["min"], options["max"]) == (-MAX_ANCHOR, MAX_ANCHOR)
    assert options["step"] == 1


async def test_the_control_asks_for_none_of_the_usual_furniture(hass, registry) -> None:
    """A day name beside two arrows would be labelling the arrows."""
    sections = await async_resolve(hass, registry, [{"type": "date"}], window(*DAYS))
    assert sections[0].show_day_labels is False
    assert sections[0].show_title is False
    assert sections[0].show_empty is False


async def test_a_section_can_ask_for_the_furniture_back(hass, registry) -> None:
    """A provider's preference is a default, not a decision."""
    sections = await async_resolve(
        hass, registry, [{"type": "date", "show_title": True}], window(*DAYS)
    )
    assert sections[0].show_title is True
    # The ones it did not mention are still the provider's.
    assert sections[0].show_day_labels is False


async def test_a_provider_without_a_preference_still_defers_to_the_card(hass, registry) -> None:
    """None means "whatever the card decided", which must survive this."""
    sections = await async_resolve(hass, registry, [{"type": "says", "label": "Hi"}], window(*DAYS))
    assert sections[0].show_title is None
    assert sections[0].show_day_labels is None


# --- inside a group --------------------------------------------------------


async def test_a_group_says_which_renderer_each_item_wants(hass, registry) -> None:
    """Otherwise a bin merged onto a group line draws as a bin no longer."""
    found = await GroupProvider(hass).async_resolve(
        {"plugins": [{"type": "date"}, {"type": "says", "label": "Sunny"}]},
        window(*DAYS),
    )
    assert [item.renderer for item in found[DAYS[0]]] == ["date", "says"]
    # Only the first day has the control on it; the rest is the other child.
    assert [item.renderer for item in found[DAYS[1]]] == ["says"]


async def test_a_group_leaves_a_renderer_a_child_already_chose(hass, registry) -> None:
    """The child knew something the group does not."""

    class _Fancy(Provider):
        type = "fancy"
        default_title = "Fancy"
        config_schema = None

        async def async_resolve(self, config, win):
            return {win.dates[0]: [Item(label="Hi", renderer="something-else")]}

    registry.register(_Fancy(hass))
    found = await GroupProvider(hass).async_resolve({"plugins": [{"type": "fancy"}]}, window(*DAYS))
    assert found[DAYS[0]][0].renderer == "something-else"


async def test_an_item_outside_a_group_names_no_renderer(hass, registry) -> None:
    """The section's own type is right whenever a section holds one provider."""
    sections = await async_resolve(hass, registry, [{"type": "date"}], window(*DAYS))
    assert sections[0].days[0].items[0].renderer is None
    assert sections[0].as_dict()["days"][0]["items"][0]["renderer"] is None


# --- what a template is told -----------------------------------------------


async def test_a_template_is_told_the_truth_about_today(hass) -> None:
    """`is_today` claims today, so it must not mean "the first row shown"."""
    from custom_components.today_tomorrow import restyle

    # A card looking at yesterday and tomorrow: the middle day is today.
    moved = Window(dates=(DAYS[0], DAYS[1]), tz=MELBOURNE, anchor=-1)
    found = await _said("Here", moved, hass)
    rendered = restyle.apply(
        hass, {"item_template": "{{ 'now' if is_today else distance }}"}, found, moved
    )
    assert [item.label for item in rendered[DAYS[0]]] == ["-1"]
    assert [item.label for item in rendered[DAYS[1]]] == ["now"]


async def test_an_unmoved_card_tells_a_template_what_it_always_did(hass) -> None:
    """Every card that never heard of an anchor reads exactly as before."""
    from custom_components.today_tomorrow import restyle

    here = window(*DAYS)
    found = await _said("Here", here, hass)
    rendered = restyle.apply(
        hass, {"item_template": "{{ 'now' if is_today else offset }}"}, found, here
    )
    assert [item.label for item in rendered[DAYS[0]]] == ["now"]
    assert [item.label for item in rendered[DAYS[1]]] == ["1"]


def test_a_section_template_numbers_days_by_their_own_offset(hass) -> None:
    """A section showing only tomorrow must not call it today."""
    from custom_components.today_tomorrow import restyle
    from custom_components.today_tomorrow.models import Day

    text = restyle.render_section(
        hass,
        {"section_template": "{% for d in days %}{{ d.offset }}:{{ d.is_today }} {% endfor %}"},
        [Day(day=DAYS[1], offset=1, items=[])],
    )
    assert text.strip() == "1:False"


def test_a_section_template_knows_the_card_has_been_moved(hass) -> None:
    """The anchor reaches the whole-section template as well as the items."""
    from custom_components.today_tomorrow import restyle
    from custom_components.today_tomorrow.models import Day

    text = restyle.render_section(
        hass,
        {"section_template": "{% for d in days %}{{ d.distance }}:{{ d.is_today }}{% endfor %}"},
        [Day(day=DAYS[1], offset=1, items=[])],
        anchor=-1,
    )
    assert text.strip() == "0:True"


async def _said(label: str, win: Window, hass) -> dict:
    """Return what the stub provider finds over a window."""
    return await _Says(hass).async_resolve({"label": label}, win)
