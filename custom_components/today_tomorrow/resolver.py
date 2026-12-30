"""Turning a card's configuration into the sections it renders.

One section per configured provider, each holding every day that was asked
for, in order. A provider that returns nothing for a day still gets that day
with an empty list: the card is laid out as a grid of provider against day, so
a missing day would shift the row rather than leave a gap in it.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from datetime import timedelta
from typing import Any, Final

import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from . import restyle
from .const import (
    CONF_COLOR,
    CONF_DAYS,
    CONF_HIDE_ICONS_FOR,
    CONF_HIDE_WHEN_EMPTY,
    CONF_ICON,
    CONF_ITEM_DETAIL_TEMPLATE,
    CONF_ITEM_ICON_TEMPLATE,
    CONF_ITEM_TEMPLATE,
    CONF_KEY,
    CONF_LAYOUT,
    CONF_SECTION_TEMPLATE,
    CONF_SHOW_DAY_LABELS,
    CONF_SHOW_EMPTY,
    CONF_SHOW_ICONS,
    CONF_SHOW_TITLE,
    CONF_TITLE,
    CONF_TYPE,
    CONF_VARIANT,
    DEFAULT_DAYS,
    LAYOUTS,
    MAX_ANCHOR,
    MAX_DAYS,
    VARIANTS,
)
from .models import Day, Section, Window
from .provider import Provider, ProviderError, ProviderRegistry, validate

_LOGGER = logging.getLogger(__name__)

# A section can show less of the window than the card asked for: a count, for
# the first so many days, or the exact offsets, for "just tomorrow". The count
# is tried first, so a plain number is never read as a one-item list.
PLUGIN_DAYS_SCHEMA = vol.Any(
    vol.All(vol.Coerce(int), vol.Range(min=1, max=MAX_DAYS)),
    # A real list, not ensure_list: coercing would quietly turn `days: 0` into
    # "offset zero" when it was far more likely a mistake.
    vol.All(
        [vol.All(vol.Coerce(int), vol.Range(min=0, max=MAX_DAYS - 1))],
        vol.Length(min=1),
    ),
    msg="days must be a count, or a list of day offsets where 0 is today",
)

PLUGIN_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_TYPE): str,
        vol.Optional(CONF_KEY): str,
        vol.Optional(CONF_TITLE): str,
        vol.Optional(CONF_ICON): str,
        vol.Optional(CONF_HIDE_WHEN_EMPTY): cv.boolean,
        vol.Optional(CONF_SHOW_EMPTY): cv.boolean,
        vol.Optional(CONF_SHOW_DAY_LABELS): cv.boolean,
        vol.Optional(CONF_SHOW_TITLE): cv.boolean,
        vol.Optional(CONF_SHOW_ICONS): cv.boolean,
        vol.Optional(CONF_LAYOUT): vol.In(LAYOUTS),
        vol.Optional(CONF_VARIANT): vol.In(VARIANTS),
        vol.Optional(CONF_COLOR): cv.string,
        # Kept as text and turned into templates where hass is in hand, rather
        # than relying on a schema being validated somewhere that has it.
        vol.Optional(CONF_ITEM_TEMPLATE): cv.string,
        vol.Optional(CONF_ITEM_DETAIL_TEMPLATE): cv.string,
        vol.Optional(CONF_ITEM_ICON_TEMPLATE): cv.string,
        vol.Optional(CONF_HIDE_ICONS_FOR): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional(CONF_SECTION_TEMPLATE): cv.string,
        vol.Optional(CONF_DAYS): PLUGIN_DAYS_SCHEMA,
    },
    # A provider's own options sit alongside these and are validated against
    # that provider's schema, which this one knows nothing about.
    extra=vol.ALLOW_EXTRA,
)

PLUGINS_SCHEMA = vol.Schema([PLUGIN_SCHEMA])

DAYS_SCHEMA = vol.All(vol.Coerce(int), vol.Range(min=1, max=MAX_DAYS))

# Where the window starts, in days from today. Negative is the past, which is
# the whole point: a card asking for yesterday is asking for offset -1.
OFFSET_SCHEMA = vol.All(vol.Coerce(int), vol.Range(min=-MAX_ANCHOR, max=MAX_ANCHOR))


def window_for(hass: HomeAssistant, days: int = DEFAULT_DAYS, offset: int = 0) -> Window:
    """Return the window a card is asking about, in Home Assistant's own timezone.

    Built from the local date rather than from a UTC moment: "today" is a
    calendar day where the instance is, and the card is only ever asking about
    days.

    ``offset`` moves where the window starts, in days from today, so a card can
    be looking at yesterday or at next Tuesday. It is deliberately relative and
    not a date: a card stepped forward and then left alone still means "the day
    after today" tomorrow morning, rather than slowly falling into the past.
    """
    tz = dt_util.get_default_time_zone()
    start = dt_util.now(tz).date() + timedelta(days=offset)
    return Window(
        dates=tuple(start + timedelta(days=index) for index in range(days)),
        tz=tz,
        anchor=offset,
    )


async def async_resolve(
    hass: HomeAssistant,
    registry: ProviderRegistry,
    plugins: Sequence[Mapping[str, Any]],
    window: Window,
) -> list[Section]:
    """Return a section for every configured plugin.

    Each one is resolved in isolation. A card with four plugins on it should
    lose only the one that is broken, and say which, instead of going blank
    because a single entity went missing.
    """
    sections: list[Section] = []
    for index, config in enumerate(plugins):
        section = await _async_section(hass, registry, index, config, window)
        if section is not None:
            sections.append(section)
    return sections


async def _async_section(
    hass: HomeAssistant,
    registry: ProviderRegistry,
    index: int,
    config: Mapping[str, Any],
    window: Window,
) -> Section | None:
    """Resolve one plugin into a section, or None if it asked to be hidden.

    A failure is never hidden. ``hide_when_empty`` says there is nothing on,
    which is not the same as not knowing, and a section that silently vanished
    because its entity was renamed would be the worst of both.
    """
    provider_type = str(config.get(CONF_TYPE) or "")
    key = str(config.get(CONF_KEY) or f"{provider_type or 'plugin'}-{index}")
    provider = registry.get(provider_type)
    look = _look(config, provider)

    if provider is None:
        known = ", ".join(described["type"] for described in registry.describe())
        return _failed(
            key,
            provider_type,
            str(config.get(CONF_TITLE) or provider_type or "Unknown"),
            config.get(CONF_ICON),
            window,
            f"No provider of type '{provider_type}'. Known types: {known}",
            look,
            config.get(CONF_DAYS),
        )

    title = str(config.get(CONF_TITLE) or provider.default_title)
    icon = config.get(CONF_ICON) or provider.default_icon

    try:
        options = validate(provider, config)
    except vol.Invalid as err:
        return _failed(
            key,
            provider_type,
            title,
            icon,
            window,
            f"Bad configuration: {err}",
            look,
            config.get(CONF_DAYS),
        )

    # The card's window, marked with the days this section will keep. `days`
    # is applied further down, after the provider has already run, so without
    # this a provider that reaches past the end of what it draws — and
    # `tomorrow_before` is exactly that — aims at the card's last day instead
    # of the section's, and lands on a day about to be thrown away.
    kept = _kept_offsets(len(window.dates), config.get(CONF_DAYS))
    asked = (
        window
        if len(kept) == len(window.dates)
        else replace(window, shown=tuple(window.dates[offset] for offset in kept))
    )

    try:
        found = await provider.async_resolve(options, asked)
        # The card's own templates run over whatever came back, so a provider
        # never has to offer wording options of its own.
        found = restyle.apply(hass, config, found, window)
    except ProviderError as err:
        # Something the person editing the card can fix, said in their terms.
        _LOGGER.debug("Provider %s could not resolve: %s", provider_type, err)
        return _failed(
            key, provider_type, title, icon, window, str(err), look, config.get(CONF_DAYS)
        )
    except Exception as err:  # noqa: BLE001 - a provider must not take the card down
        _LOGGER.exception("Provider %s failed to resolve", provider_type)
        return _failed(
            key,
            provider_type,
            title,
            icon,
            window,
            f"{type(err).__name__}: {err}",
            look,
            config.get(CONF_DAYS),
        )

    days = _selected(
        [
            Day(day=day, items=list(found.get(day, ())), offset=offset)
            for offset, day in enumerate(window.dates)
        ],
        config.get(CONF_DAYS),
    )

    try:
        text = restyle.render_section(hass, config, days, window.anchor)
    except ProviderError as err:
        return _failed(
            key, provider_type, title, icon, window, str(err), look, config.get(CONF_DAYS)
        )

    # What counts as empty depends on what is being drawn. A section template
    # rendering to nothing is an empty section however many items went into it,
    # and a section with items is not empty just because it has no text.
    empty = (
        not text.strip()
        if text is not None
        else not any(item for day in days for item in day.items if not item.placeholder)
    )
    if config.get(CONF_HIDE_WHEN_EMPTY) and empty:
        _LOGGER.debug("Hiding section %s: nothing to show in the window", key)
        return None

    return Section(
        key=key, type=provider_type, title=title, icon=icon, days=days, text=text, **look
    )


# The presentation keys a section carries, which the resolver strips from the
# configuration and passes through untouched: what an empty cell or a day
# label should look like is the card's business, not this module's.
_LOOK_KEYS: Final = (
    CONF_SHOW_EMPTY,
    CONF_SHOW_DAY_LABELS,
    CONF_SHOW_TITLE,
    CONF_SHOW_ICONS,
    CONF_LAYOUT,
    CONF_VARIANT,
    CONF_COLOR,
)


def _look(config: Mapping[str, Any], provider: Provider | None) -> dict[str, Any]:
    """Return the presentation a section was given, under the provider's own.

    Three levels, narrowest first: what the section says, then what the
    provider would prefer, then None for "the card decides". A provider gets a
    say because some of them are a shape rather than a list — a date control
    wants no day column beside it and no heading above it, whatever the card
    asked for generally — and it is still only a default, so a section that
    sets the key explicitly wins.

    None is read as not having said, rather than as an answer. Writing
    ``show_title: null`` to mean "false" is nobody's intent, and treating it
    as an answer would make a provider's defaults unreachable from YAML that
    merely mentioned the key.
    """
    defaults = provider.defaults if provider is not None else {}
    look: dict[str, Any] = {}
    for conf_key in _LOOK_KEYS:
        value = config.get(conf_key)
        look[conf_key] = defaults.get(conf_key) if value is None else value
    return look


def _failed(
    key: str,
    provider_type: str,
    title: str,
    icon: str | None,
    window: Window,
    error: str,
    look: Mapping[str, Any],
    days_wanted: int | list[int] | None = None,
) -> Section:
    """Return a section that could not be resolved, with its days still laid out."""
    return Section(
        key=key,
        type=provider_type,
        title=title,
        icon=icon,
        days=_selected(
            [Day(day=day, items=[], offset=offset) for offset, day in enumerate(window.dates)],
            days_wanted,
        ),
        error=error,
        **look,
    )


def tracked_entities(
    hass: HomeAssistant, registry: ProviderRegistry, plugins: Iterable[Mapping[str, Any]]
) -> set[str]:
    """Return every entity a subscribed card should be woken by.

    Two sources, because a section has two halves: what the provider reads,
    and what the card's own templates read on top of it. A provider that
    cannot say, or whose configuration does not validate, is simply left out:
    the daily rollover re-resolves everything regardless, so the cost of
    missing one is a stale row rather than a wrong one for ever.
    """
    entities: set[str] = set()
    for config in plugins:
        # The templates are the card's, not the provider's, so they are read
        # from the configuration as written rather than from validated
        # options: a plugin whose provider is missing or whose own options are
        # wrong still has templates worth watching.
        entities.update(restyle.template_entities(hass, config))

        provider = registry.get(str(config.get(CONF_TYPE) or ""))
        if provider is None:
            continue
        try:
            options = validate(provider, config)
        except vol.Invalid:
            continue
        try:
            entities.update(provider.tracked_entities(options))
        except Exception:  # noqa: BLE001 - only ever an optimisation
            _LOGGER.debug("Provider %s could not list its entities", provider.type, exc_info=True)
    return entities


def _kept_offsets(count: int, wanted: int | list[int] | None) -> tuple[int, ...]:
    """Return which of a window's day offsets a section keeps, in order.

    A count means the first so many; a list means exactly those offsets. An
    offset the card never fetched is simply absent rather than an error: the
    card owns how far ahead it looks, and a section asking for day five of a
    two day card is over-specified rather than broken.

    The one place the rule is written. The provider is told which days it is
    drawing before it runs, and the days are cut down to those after it has,
    and the two answering differently is how an event lands on a day nobody
    ends up seeing.
    """
    if wanted is None:
        return tuple(range(count))
    if isinstance(wanted, int):
        return tuple(range(max(0, min(wanted, count))))
    keep = set(wanted)
    return tuple(offset for offset in range(count) if offset in keep)


def _selected(days: list[Day], wanted: int | list[int] | None) -> list[Day]:
    """Return the days a section asked for, keeping their own offsets."""
    keep = set(_kept_offsets(len(days), wanted))
    return [day for day in days if day.offset in keep]
