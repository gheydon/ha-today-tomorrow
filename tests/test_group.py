"""Several providers merged onto one line."""

from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo

import pytest
from homeassistant.util import dt as dt_util

from custom_components.today_tomorrow.models import Item, Window
from custom_components.today_tomorrow.provider import Provider, ProviderError, ProviderRegistry
from custom_components.today_tomorrow.providers.group import GroupProvider
from custom_components.today_tomorrow.resolver import async_resolve

MELBOURNE = ZoneInfo("Australia/Melbourne")
DAYS = (date(2026, 12, 4), date(2026, 12, 5))


@pytest.fixture(autouse=True)
def _local_timezone():
    original = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(MELBOURNE)
    yield
    dt_util.set_default_time_zone(original)


def window() -> Window:
    return Window(dates=DAYS, tz=MELBOURNE)


class _Says(Provider):
    """A provider that returns the label it was configured with."""

    type = "says"
    default_title = "Says"
    default_icon = None
    config_schema = None

    async def async_resolve(self, config, win):
        if config.get("boom"):
            raise ProviderError("it went wrong")
        return {day: [Item(label=config["label"])] for day in win.dates}

    def tracked_entities(self, config):
        return {config["watch"]} if "watch" in config else set()


@pytest.fixture
def registry(hass, monkeypatch):
    """A registry holding the stub and the group, reachable via runtime_for."""
    built = ProviderRegistry()
    built.register(_Says(hass))
    built.register(GroupProvider(hass))

    class _Runtime:
        registry = built

    monkeypatch.setattr(
        "custom_components.today_tomorrow.runtime.runtime_for", lambda _hass: _Runtime()
    )
    return built


async def test_children_merge_onto_the_same_day_in_order(hass, registry) -> None:
    """The point of the thing: one line, in the order it was written."""
    found = await GroupProvider(hass).async_resolve(
        {
            "plugins": [
                {"type": "says", "label": "School day"},
                {"type": "says", "label": "Sunny"},
            ]
        },
        window(),
    )
    assert [i.label for i in found[DAYS[0]]] == ["School day", "Sunny"]
    assert [i.label for i in found[DAYS[1]]] == ["School day", "Sunny"]


async def test_each_child_is_worded_on_its_own(hass, registry) -> None:
    """So the weather can be shortened without touching the school day."""
    found = await GroupProvider(hass).async_resolve(
        {
            "plugins": [
                {"type": "says", "label": "School day"},
                {
                    "type": "says",
                    "label": "Sunny",
                    "item_template": "{{ item.label }} 13–26°",
                },
            ]
        },
        window(),
    )
    assert [i.label for i in found[DAYS[0]]] == ["School day", "Sunny 13–26°"]


async def test_a_failing_child_is_named(hass, registry) -> None:
    """ "It went wrong" on a line holding three plugins does not say which."""
    with pytest.raises(ProviderError, match=r"plugin 2 \(says\): it went wrong"):
        await GroupProvider(hass).async_resolve(
            {
                "plugins": [
                    {"type": "says", "label": "School day"},
                    {"type": "says", "label": "Weather", "boom": True},
                ]
            },
            window(),
        )


async def test_an_unknown_child_type_lists_what_there_is(hass, registry) -> None:
    with pytest.raises(ProviderError, match="plugin 1 \\(nope\\): no such provider"):
        await GroupProvider(hass).async_resolve({"plugins": [{"type": "nope"}]}, window())


async def test_a_group_cannot_contain_a_group(hass, registry) -> None:
    """It would recurse until the stack gave out."""
    with pytest.raises(ProviderError, match="a group cannot contain another group"):
        await GroupProvider(hass).async_resolve(
            {"plugins": [{"type": "group", "plugins": []}]}, window()
        )


async def test_a_group_needs_at_least_one_plugin(hass, registry) -> None:
    from custom_components.today_tomorrow.providers.group import GROUP_SCHEMA

    with pytest.raises(Exception, match="at least one plugin"):
        GROUP_SCHEMA({"plugins": []})


async def test_every_child_is_watched(hass, registry) -> None:
    """A line is stale if any of its halves is."""
    entities = GroupProvider(hass).tracked_entities(
        {
            "plugins": [
                {"type": "says", "label": "School day", "watch": "calendar.school"},
                {
                    "type": "says",
                    "label": "Weather",
                    "watch": "weather.home",
                    "item_template": "{{ states('sensor.extra') }}",
                },
            ]
        }
    )
    assert entities == {"calendar.school", "weather.home", "sensor.extra"}


async def test_a_group_is_an_ordinary_section_to_the_card(hass, registry) -> None:
    """Banner, layout and section template all still apply."""
    sections = await async_resolve(
        hass,
        registry,
        [
            {
                "type": "group",
                "title": "The day",
                "variant": "banner",
                "days": [0],
                "plugins": [
                    {"type": "says", "label": "School day"},
                    {"type": "says", "label": "Sunny"},
                ],
            }
        ],
        window(),
    )
    assert len(sections) == 1
    section = sections[0]
    assert section.variant == "banner"
    assert len(section.days) == 1
    assert [i.label for i in section.days[0].items] == ["School day", "Sunny"]


async def test_a_group_section_template_sees_every_child(hass, registry) -> None:
    """One sentence out of all of them, which is the usual reason to group."""
    sections = await async_resolve(
        hass,
        registry,
        [
            {
                "type": "group",
                "days": [0],
                "section_template": "{{ today | map(attribute='label') | join(' · ') }}",
                "plugins": [
                    {"type": "says", "label": "School day"},
                    {"type": "says", "label": "Sunny 13–26°"},
                ],
            }
        ],
        window(),
    )
    assert sections[0].text == "School day · Sunny 13–26°"
