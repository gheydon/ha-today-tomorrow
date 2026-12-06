"""The day arithmetic, which is where this is easiest to get wrong."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest
import voluptuous as vol
from homeassistant.util import dt as dt_util

from custom_components.today_tomorrow import restyle
from custom_components.today_tomorrow.models import Day, Item, Window
from custom_components.today_tomorrow.provider import (
    Provider,
    ProviderError,
    ProviderRegistry,
)
from custom_components.today_tomorrow.providers import waste, workday
from custom_components.today_tomorrow.providers.calendar import _parse, capped
from custom_components.today_tomorrow.providers.waste import WasteProvider, icon_for
from custom_components.today_tomorrow.resolver import PLUGIN_DAYS_SCHEMA, async_resolve

MELBOURNE = ZoneInfo("Australia/Melbourne")


def window(*days: date) -> Window:
    """Return a window over the given days, in Melbourne."""
    return Window(dates=days, tz=MELBOURNE)


@pytest.fixture(autouse=True)
def _local_timezone():
    """Run with Melbourne as the local timezone, as the instance would."""
    original = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(MELBOURNE)
    yield
    dt_util.set_default_time_zone(original)


def test_window_bounds_are_local_midnights() -> None:
    """A day runs from local midnight to local midnight, not for 24 hours."""
    # Daylight saving begins in Melbourne on 4 October 2026, so that day is 23
    # hours long. Treating a day as a fixed span would put the end an hour out
    # and pull an event from the next day onto it.
    start, end = window(date(2026, 10, 4)).bounds(date(2026, 10, 4))
    assert start == datetime(2026, 10, 4, tzinfo=MELBOURNE)
    assert end == datetime(2026, 10, 5, tzinfo=MELBOURNE)
    elapsed = end.astimezone(dt_util.UTC) - start.astimezone(dt_util.UTC)
    assert elapsed.total_seconds() == 23 * 3600


def test_all_day_event_ends_the_day_before_its_end_date() -> None:
    """An all-day event's end date is exclusive, as iCalendar has it."""
    today = date(2026, 12, 3)
    event = _parse(
        {"summary": "General Waste", "start": "2026-12-03", "end": "2026-12-04"},
        window(today, date(2026, 12, 4)),
    )
    assert event is not None
    assert event.all_day is True
    # Only the 3rd, even though the window also holds the 4th.
    assert event.days == (today,)


def test_all_day_event_spanning_days_appears_on_each() -> None:
    """A multi-day event is relevant to every day it covers."""
    days = (date(2026, 12, 3), date(2026, 12, 4), date(2026, 12, 5))
    event = _parse(
        {"summary": "Camping", "start": "2026-12-03", "end": "2026-12-06"}, window(*days)
    )
    assert event is not None
    assert event.days == days


def test_timed_event_ending_at_midnight_stays_on_its_own_day() -> None:
    """An event finishing exactly at midnight does not claim tomorrow.

    The end is exclusive, so a party from 9pm to midnight is a Thursday
    thing. Rounding it onto Friday would put a row on the wrong day.
    """
    event = _parse(
        {
            "summary": "Party",
            "start": "2026-12-03T21:00:00+11:00",
            "end": "2026-12-04T00:00:00+11:00",
        },
        window(date(2026, 12, 3), date(2026, 12, 4)),
    )
    assert event is not None
    assert event.all_day is False
    assert event.days == (date(2026, 12, 3),)


def test_timed_event_crossing_midnight_appears_on_both_days() -> None:
    """A shift running past midnight belongs to both days."""
    event = _parse(
        {
            "summary": "Night shift",
            "start": "2026-12-03T22:00:00+11:00",
            "end": "2026-12-04T06:00:00+11:00",
        },
        window(date(2026, 12, 3), date(2026, 12, 4)),
    )
    assert event is not None
    assert event.days == (date(2026, 12, 3), date(2026, 12, 4))


def test_event_outside_the_window_is_dropped() -> None:
    """The action can return an event that only touches days we did not ask for."""
    assert (
        _parse(
            {"summary": "Later", "start": "2026-12-20", "end": "2026-12-21"},
            window(date(2026, 12, 3), date(2026, 12, 4)),
        )
        is None
    )


def test_event_without_times_is_dropped() -> None:
    """A malformed event takes out its own row, not the section."""
    assert _parse({"summary": "Broken"}, window(date(2026, 12, 3))) is None


@pytest.mark.parametrize(
    ("summary", "expected"),
    [
        ("General Waste", "mdi:trash-can"),
        ("Recycling", "mdi:recycle"),
        ("Green Waste", "mdi:leaf"),
        ("Food and Garden Organics", "mdi:leaf"),
        ("Hard Waste", "mdi:sofa"),
        ("Glass Recycling", "mdi:bottle-wine"),
        ("Something nobody named", "mdi:trash-can-outline"),
    ],
)
def test_waste_icons_come_from_the_summary(summary: str, expected: str) -> None:
    """Councils name their streams differently; the common ones just work."""
    assert icon_for(summary, {}) == expected


def test_waste_icon_override_matches_on_a_substring() -> None:
    """A council calling it "Yellow lid" can be mapped without the full summary."""
    assert icon_for("Yellow lid bin", {"yellow lid": "mdi:recycle"}) == "mdi:recycle"


def test_waste_icon_override_beats_the_built_in_guess() -> None:
    """An override is checked first, so it wins over a keyword that also matches."""
    assert icon_for("General Waste", {"general": "mdi:delete-empty"}) == "mdi:delete-empty"


def item(label: str) -> Item:
    """Return a bare item, for the cap tests."""
    return Item(label=label)


def test_a_day_under_the_limit_is_left_alone() -> None:
    """No counter row appears when nothing had to be dropped."""
    items = [item("One"), item("Two")]
    assert capped(items, 3) == items


def test_a_day_at_the_limit_is_left_alone() -> None:
    """Exactly at the limit is not over it."""
    items = [item("One"), item("Two"), item("Three")]
    assert capped(items, 3) == items


def test_the_limit_says_how_many_were_dropped() -> None:
    """Dropping an event silently is the bug this guards against."""
    items = [item(str(n)) for n in range(6)]
    result = capped(items, 3)
    assert [row.label for row in result] == ["0", "1", "2", "+3 more"]
    assert result[-1].data == {"hidden": 3}


def test_a_limit_of_one_still_shows_an_event() -> None:
    """The counter is extra, so the one event asked for is not displaced."""
    result = capped([item("One"), item("Two")], 1)
    assert [row.label for row in result] == ["One", "+1 more"]


@pytest.fixture
def no_collections(monkeypatch: pytest.MonkeyPatch):
    """Stand in for a council calendar with nothing in the window."""

    async def _none(hass, entity_id, win):
        return []

    monkeypatch.setattr(waste, "async_fetch_events", _none)


async def test_waste_fills_quiet_days_by_default(no_collections) -> None:
    """Silence does not answer "do the bins go out", so the day is labelled."""
    found = await WasteProvider(None).async_resolve(
        {"entity": "calendar.bins", "icons": {}, "empty_label": "No collection"},
        window(date(2026, 12, 3), date(2026, 12, 4)),
    )
    assert [item.label for item in found[date(2026, 12, 3)]] == ["No collection"]
    assert found[date(2026, 12, 3)][0].state == "off"


async def test_waste_empty_label_can_be_turned_off(no_collections) -> None:
    """Over a week the filler is six rows of nothing, so it has an off switch."""
    found = await WasteProvider(None).async_resolve(
        {"entity": "calendar.bins", "icons": {}, "empty_label": ""},
        window(date(2026, 12, 3), date(2026, 12, 4)),
    )
    assert found == {date(2026, 12, 3): [], date(2026, 12, 4): []}


class _Stub(Provider):
    """A provider that returns whatever it was handed."""

    type = "stub"
    default_title = "Stub"
    default_icon = None
    config_schema = None

    def __init__(self, found: dict) -> None:
        super().__init__(None)
        self._found = found

    async def async_resolve(self, config, win) -> dict:
        return self._found


async def _sections(found: dict, config: dict) -> list:
    """Resolve a single stub plugin and return the sections it produced."""
    registry = ProviderRegistry()
    registry.register(_Stub(found))
    return await async_resolve(None, registry, [{"type": "stub", **config}], window(*DAYS))


DAYS = (date(2026, 12, 3), date(2026, 12, 4))


async def test_a_section_is_kept_when_hide_when_empty_is_not_set() -> None:
    """The default is to draw the section, empty or not."""
    sections = await _sections({}, {})
    assert len(sections) == 1
    assert [day.items for day in sections[0].days] == [[], []]


async def test_hide_when_empty_drops_a_section_with_nothing_in_it() -> None:
    """Asked for bins today or tomorrow, and there are none: show no section."""
    assert await _sections({}, {"hide_when_empty": True}) == []


async def test_hide_when_empty_keeps_a_section_with_one_real_item() -> None:
    """One day having something is enough to keep both days' rows."""
    sections = await _sections({DAYS[1]: [Item(label="Recycling")]}, {"hide_when_empty": True})
    assert len(sections) == 1
    assert [item.label for item in sections[0].days[1].items] == ["Recycling"]


async def test_hide_when_empty_ignores_placeholder_rows() -> None:
    """ "No collection" is not a collection, so it cannot keep the section alive."""
    found = {day: [Item(label="No collection", placeholder=True)] for day in DAYS}
    assert await _sections(found, {"hide_when_empty": True}) == []


async def test_hide_when_empty_never_hides_a_failure() -> None:
    """A broken plugin that vanished would be the worst of both worlds."""
    registry = ProviderRegistry()
    sections = await async_resolve(
        None, registry, [{"type": "nope", "hide_when_empty": True}], window(*DAYS)
    )
    assert len(sections) == 1
    assert sections[0].error is not None


async def test_presentation_keys_reach_the_card_per_section() -> None:
    """A plugin can override the card, so they travel on the section."""
    sections = await _sections(
        {DAYS[0]: [Item(label="Something")]},
        {"show_empty": False, "show_day_labels": False},
    )
    payload = sections[0].as_dict()
    assert payload["show_empty"] is False
    assert payload["show_day_labels"] is False


async def test_presentation_keys_default_to_none() -> None:
    """None, not True: the card owns the default, so it can tell "unset" apart."""
    payload = (await _sections({}, {}))[0].as_dict()
    assert payload["show_empty"] is None
    assert payload["show_day_labels"] is None


async def test_presentation_keys_survive_a_failure() -> None:
    """A broken section is still laid out like the rest of the card."""
    registry = ProviderRegistry()
    sections = await async_resolve(
        None, registry, [{"type": "nope", "show_day_labels": False}], window(*DAYS)
    )
    assert sections[0].error is not None
    assert sections[0].as_dict()["show_day_labels"] is False


async def test_presentation_keys_are_not_passed_to_the_provider() -> None:
    """A provider's schema describes what it needs, not how it is drawn."""
    from custom_components.today_tomorrow.provider import validate

    options = validate(
        _Stub({}),
        {
            "type": "stub",
            "show_empty": False,
            "show_day_labels": False,
            "hide_when_empty": True,
            "title": "T",
        },
    )
    assert options == {}


async def test_show_title_reaches_the_card() -> None:
    """Hiding a section's heading is presentation, carried like the rest."""
    sections = await _sections({DAYS[0]: [Item(label="Workday")]}, {"show_title": False})
    assert sections[0].as_dict()["show_title"] is False


async def test_item_template_rewrites_the_label(hass) -> None:
    """The card's own wording, applied to whatever the provider returned."""
    found = {DAYS[0]: [Item(label="General Waste"), Item(label="Green Waste")]}
    out = restyle.apply(
        hass,
        {"item_template": "{{ item.label | replace(' Waste', '') }}"},
        found,
        window(*DAYS),
    )
    assert [item.label for item in out[DAYS[0]]] == ["General", "Green"]


async def test_item_template_sees_the_day_it_is_rendering(hass) -> None:
    """Rendered per day, so a template can answer differently for each."""
    found = {day: [Item(label="Bins")] for day in DAYS}
    out = restyle.apply(
        hass,
        {"item_template": "{{ item.label }} ({{ 'today' if is_today else 'tomorrow' }})"},
        found,
        window(*DAYS),
    )
    assert out[DAYS[0]][0].label == "Bins (today)"
    assert out[DAYS[1]][0].label == "Bins (tomorrow)"


async def test_an_empty_icon_template_drops_the_icon(hass) -> None:
    """Rendering to nothing means "no icon", which None says and "" does not."""
    out = restyle.apply(
        hass,
        {"item_icon_template": ""},
        {DAYS[0]: [Item(label="Bins", icon="mdi:trash-can")]},
        window(*DAYS),
    )
    # An empty option is not a template at all, so the icon is untouched.
    assert out[DAYS[0]][0].icon == "mdi:trash-can"

    out = restyle.apply(
        hass,
        {"item_icon_template": "{{ '' }}"},
        {DAYS[0]: [Item(label="Bins", icon="mdi:trash-can")]},
        window(*DAYS),
    )
    assert out[DAYS[0]][0].icon is None


async def test_a_wholly_broken_item_template_is_reported(hass) -> None:
    """A typo should say so, not quietly leave the items as they were."""
    with pytest.raises(ProviderError, match="Item template could not be rendered"):
        restyle.apply(
            hass,
            {"item_template": "{{ 1 / 0 }}"},
            {DAYS[0]: [Item(label="Bins")]},
            window(*DAYS),
        )


async def test_nothing_configured_leaves_the_items_alone(hass) -> None:
    """The common case, and it should cost nothing but a dict copy."""
    found = {DAYS[0]: [Item(label="Bins")]}
    assert restyle.apply(hass, {}, found, window(*DAYS)) == found


async def test_layout_and_variant_reach_the_card() -> None:
    """Presentation the card acts on, carried on the section like the rest."""
    sections = await _sections(
        {DAYS[0]: [Item(label="Workday")]},
        {"layout": "inline", "variant": "banner", "color": "var(--info-color)"},
    )
    payload = sections[0].as_dict()
    assert payload["layout"] == "inline"
    assert payload["variant"] == "banner"
    assert payload["color"] == "var(--info-color)"


async def test_show_icons_reaches_the_card() -> None:
    """Whether to draw icons is the card's business, carried per section."""
    sections = await _sections({DAYS[0]: [Item(label="Bins")]}, {"show_icons": False})
    assert sections[0].as_dict()["show_icons"] is False


async def test_an_icon_template_can_filter_which_icons_survive(hass) -> None:
    """Selective hiding, for when a blanket show_icons is too much."""
    found = {
        DAYS[0]: [
            Item(label="Green Waste", icon="mdi:leaf"),
            Item(label="Hard Waste", icon="mdi:sofa"),
        ]
    }
    out = restyle.apply(
        hass,
        {"item_icon_template": "{{ item.icon if 'Green' in item.label else '' }}"},
        found,
        window(*DAYS),
    )
    assert [item.icon for item in out[DAYS[0]]] == ["mdi:leaf", None]


async def test_hide_icons_for_drops_matching_icons_only(hass) -> None:
    """The middle ground between every icon and a template."""
    found = {
        DAYS[0]: [
            Item(label="Green Waste", icon="mdi:leaf"),
            Item(label="Hard Waste", icon="mdi:sofa"),
            Item(label="Recycling", icon="mdi:recycle"),
        ]
    }
    out = restyle.apply(hass, {"hide_icons_for": ["hard", "recycl"]}, found, window(*DAYS))
    assert [item.icon for item in out[DAYS[0]]] == ["mdi:leaf", None, None]


async def test_hide_icons_for_matches_a_substring_ignoring_case(hass) -> None:
    """Nobody should have to reproduce their council's exact wording."""
    found = {DAYS[0]: [Item(label="General Waste", icon="mdi:trash-can")]}
    out = restyle.apply(hass, {"hide_icons_for": ["GENERAL"]}, found, window(*DAYS))
    assert out[DAYS[0]][0].icon is None


async def test_hide_icons_for_matches_the_label_after_a_template(hass) -> None:
    """A pattern follows what is on screen, not what the provider first called it."""
    found = {DAYS[0]: [Item(label="General Waste", icon="mdi:trash-can")]}
    out = restyle.apply(
        hass,
        {
            "item_template": "{{ item.label | replace('General Waste', 'Landfill') }}",
            "hide_icons_for": ["landfill"],
        },
        found,
        window(*DAYS),
    )
    assert out[DAYS[0]][0].label == "Landfill"
    assert out[DAYS[0]][0].icon is None


def test_workday_entries_default_from_the_plugin() -> None:
    """A bare entity id in the list still gets the plugin's own wording."""
    resolved = workday.entries(
        {
            "entities": ["calendar.work", {"entity": "calendar.school", "working_label": "School"}],
            "working_label": "At work",
            "off_label": "Off",
            "working_icon": "mdi:briefcase",
            "off_icon": "mdi:briefcase-off",
        }
    )
    assert [entry["entity"] for entry in resolved] == ["calendar.work", "calendar.school"]
    # The bare one inherits both labels; the mapping keeps its own and
    # inherits the rest.
    assert resolved[0]["working_label"] == "At work"
    assert resolved[1]["working_label"] == "School"
    assert resolved[1]["off_label"] == "Off"


def test_workday_still_takes_a_single_entity() -> None:
    """The one-calendar spelling did not have to change to gain the other."""
    resolved = workday.entries({"entity": "calendar.work"})
    assert len(resolved) == 1
    assert resolved[0]["entity"] == "calendar.work"
    assert resolved[0]["working_label"] == workday.DEFAULT_WORKING


def test_workday_refuses_both_spellings_at_once() -> None:
    """One source of calendars, so there is no question which wins."""
    with pytest.raises(vol.Invalid):
        workday.WORKDAY_SCHEMA({"entity": "calendar.a", "entities": ["calendar.b"]})


def test_workday_needs_a_calendar() -> None:
    """Neither spelling is not a usable plugin, and the message says both."""
    with pytest.raises(vol.Invalid, match="entity"):
        workday.WORKDAY_SCHEMA({"working_label": "At work"})


async def test_section_template_replaces_the_rows(hass) -> None:
    """Written like a notification: everything found, in scope at once."""
    days = [
        Day(day=DAYS[0], offset=0, items=[Item(label="Workday"), Item(label="School term")]),
        Day(day=DAYS[1], offset=1, items=[Item(label="Day off")]),
    ]
    text = restyle.render_section(
        hass,
        {
            "section_template": (
                "{% for d in days %}{{ 'Today' if d.is_today else 'Tomorrow' }}: "
                "{{ d['items'] | map(attribute='label') | join(' and ') }}\n{% endfor %}"
            )
        },
        days,
    )
    assert text.strip() == "Today: Workday and School term\nTomorrow: Day off"


async def test_section_template_gets_today_and_tomorrow_directly(hass) -> None:
    """The two most-wanted lists, without digging them out of days."""
    days = [
        Day(day=DAYS[0], offset=0, items=[Item(label="Bins")]),
        Day(day=DAYS[1], offset=1, items=[Item(label="Recycling")]),
    ]
    text = restyle.render_section(
        hass,
        {"section_template": "{{ today[0].label }} then {{ tomorrow[0].label }}"},
        days,
    )
    assert text == "Bins then Recycling"


async def test_a_broken_section_template_is_reported(hass) -> None:
    """One template for the whole section, so a failure is the section's."""
    with pytest.raises(ProviderError, match="Section template could not be rendered"):
        restyle.render_section(
            hass, {"section_template": "{{ 1 / 0 }}"}, [Day(day=DAYS[0], items=[])]
        )


async def test_a_section_can_show_only_today() -> None:
    """A banner answering about today should not also carry tomorrow."""
    found = {DAYS[0]: [Item(label="Workday")], DAYS[1]: [Item(label="Day off")]}
    sections = await _sections(found, {"days": 1})
    assert [day.day for day in sections[0].days] == [DAYS[0]]
    assert [item.label for item in sections[0].days[0].items] == ["Workday"]


async def test_a_section_can_show_only_tomorrow_and_keeps_its_offset() -> None:
    """Filtering must not renumber the days and call tomorrow today."""
    found = {DAYS[0]: [Item(label="Workday")], DAYS[1]: [Item(label="Day off")]}
    sections = await _sections(found, {"days": [1]})
    assert [day.day for day in sections[0].days] == [DAYS[1]]
    # The card labels from this, so a wrong offset would read "Today".
    assert sections[0].days[0].offset == 1
    assert sections[0].as_dict()["days"][0]["offset"] == 1


async def test_only_today_plus_hide_when_empty_drops_a_quiet_section() -> None:
    """Nothing on today hides it, even though tomorrow has something."""
    found = {DAYS[1]: [Item(label="Day off")]}
    assert await _sections(found, {"days": 1, "hide_when_empty": True}) == []


async def test_only_today_keeps_a_section_that_has_something_today() -> None:
    """The other half of the same question."""
    found = {DAYS[0]: [Item(label="Workday")]}
    sections = await _sections(found, {"days": 1, "hide_when_empty": True})
    assert len(sections) == 1


async def test_a_failed_section_is_filtered_the_same_way() -> None:
    """An error section laid out differently from the rest would look broken."""
    sections = await async_resolve(
        None, ProviderRegistry(), [{"type": "nope", "days": 1}], window(*DAYS)
    )
    assert len(sections[0].days) == 1


def test_plugin_days_accepts_a_count_or_offsets() -> None:
    """A plain number is a count, never a one-item list."""
    assert PLUGIN_DAYS_SCHEMA(1) == 1
    assert PLUGIN_DAYS_SCHEMA([1]) == [1]
    assert PLUGIN_DAYS_SCHEMA([0, 1]) == [0, 1]
    with pytest.raises(vol.Invalid):
        PLUGIN_DAYS_SCHEMA(0)
    with pytest.raises(vol.Invalid):
        PLUGIN_DAYS_SCHEMA("soon")


def test_show_off_is_inherited_as_a_boolean_not_a_falsy_value() -> None:
    """False is an answer, so it must not be refilled from the plugin above."""
    resolved = workday.entries(
        {
            "entities": [
                {"entity": "calendar.school", "show_off": False},
                "calendar.work",
            ],
            "show_off": True,
        }
    )
    assert resolved[0]["show_off"] is False
    assert resolved[1]["show_off"] is True


def test_show_off_can_be_turned_off_for_every_calendar_at_once() -> None:
    """Set on the plugin, inherited by entries that do not say otherwise."""
    resolved = workday.entries(
        {"entities": ["calendar.work", "calendar.school"], "show_off": False}
    )
    assert [entry["show_off"] for entry in resolved] == [False, False]


def test_show_off_defaults_to_showing_it() -> None:
    """Knowing it is a day off is the useful half of the question."""
    assert workday.entries({"entity": "calendar.work"})[0]["show_off"] is True
