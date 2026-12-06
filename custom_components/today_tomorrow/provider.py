"""The provider contract, and the registry other integrations add to.

A provider answers one question: given a scrap of card configuration and a run
of days, what is worth showing on each of them. It does not render, does not
know the card exists, and is not told which day is "today" — a provider that
treats the first day specially would break the moment someone asks for three.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from datetime import date
from typing import Any, ClassVar

import voluptuous as vol
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.integration_platform import async_process_integration_platforms

from .const import DOMAIN, PROVIDER_PLATFORM
from .models import Item, Window

_LOGGER = logging.getLogger(__name__)

# What a provider returns: the items it found, keyed by the day they belong to.
# A day with nothing on it may be left out; the resolver fills the gaps, so a
# provider never has to remember to return empty lists.
Found = Mapping[date, list[Item]]


class ProviderError(Exception):
    """A failure a provider can describe better than its traceback can.

    Carries a message written for whoever is editing the card, and is shown as
    the section's error with no exception class name in front of it. Anything
    else a provider raises is a bug rather than a misconfiguration, and is
    reported as such.
    """


class Provider(ABC):
    """A source of things to show on a day."""

    type: ClassVar[str]
    """The ``type:`` written in card configuration. Unique across the registry."""

    default_title: ClassVar[str]
    """What the section is called when the card configuration does not say."""

    default_icon: ClassVar[str | None] = None

    options: ClassVar[tuple[dict[str, Any], ...]] = ()
    """Describes this provider's own options, for the card's visual editor.

    Each entry is a Home Assistant form field: ``name``, an optional
    ``required``, and a ``selector`` in the usual selector syntax. The editor
    builds a form from these, so a provider another integration ships gets a
    real editor without the card knowing anything about it.

    Describing is not validating — ``config_schema`` still decides what is
    accepted. An option left out here is simply not offered in the form and
    can still be set in YAML, which is how options that no selector expresses
    well (a list of mappings, a free-form map) are handled.
    """

    defaults: ClassVar[Mapping[str, Any]] = {}
    """Presentation this provider prefers, where the card configuration is silent.

    Some providers are a shape rather than a list. A date control has no use
    for a day name beside it or a heading above it, and would look broken with
    the card's usual furniture around it, so it says so here instead of every
    card having to turn those off by hand.

    Only the keys the resolver owns — ``show_day_labels``, ``layout`` and the
    rest — and only ever a default: a section that sets the key explicitly
    wins, and a card that sets it does not, because the provider knows its own
    shape better than a card-wide setting does.
    """

    config_schema: ClassVar[vol.Schema | None] = None
    """Validates this provider's own options, if it has any.

    Validation happens in the resolver rather than in ``async_resolve`` so a
    mistake in configuration is reported against the section that holds it,
    with the message voluptuous already wrote, instead of surfacing as an
    exception from inside a provider.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialise the provider."""
        self.hass = hass

    @abstractmethod
    async def async_resolve(self, config: Mapping[str, Any], window: Window) -> Found:
        """Return what to show on each day of the window."""

    @callback
    def tracked_entities(self, config: Mapping[str, Any]) -> set[str]:
        """Return the entities whose changes should refresh this section.

        A subscribed card is only pushed to when something it is showing has
        actually moved. Returning an empty set means the section refreshes on
        the daily rollover and nothing else, which is right for a provider
        that reads no state at all.
        """
        return set()


class ProviderRegistry:
    """Every provider this instance knows about, by type."""

    def __init__(self) -> None:
        """Initialise an empty registry."""
        self._providers: dict[str, Provider] = {}

    @callback
    def register(self, provider: Provider) -> None:
        """Add a provider, refusing to replace one that is already there.

        Last one wins would mean the behaviour of a card depended on the order
        integrations happened to load, which is not something anyone could
        debug. A clash is a packaging mistake and is worth a loud log line.
        """
        existing = self._providers.get(provider.type)
        if existing is not None:
            _LOGGER.error(
                "Ignoring provider %s from %s: the type is already registered by %s",
                provider.type,
                type(provider).__module__,
                type(existing).__module__,
            )
            return
        self._providers[provider.type] = provider
        _LOGGER.debug("Registered provider %s", provider.type)

    @callback
    def get(self, provider_type: str) -> Provider | None:
        """Return the provider for a type, if there is one."""
        return self._providers.get(provider_type)

    @callback
    def describe(self) -> list[dict[str, Any]]:
        """Describe the registered providers, for the card's editor."""
        return sorted(
            (
                {
                    "type": provider.type,
                    "title": provider.default_title,
                    "icon": provider.default_icon,
                    "options": [dict(option) for option in provider.options],
                }
                for provider in self._providers.values()
            ),
            key=lambda described: described["type"],
        )


async def async_setup_providers(hass: HomeAssistant, registry: ProviderRegistry) -> None:
    """Register the built-in providers, then watch for anyone else's.

    The platform scan covers integrations already loaded and any that load
    later, so an integration installed after this one still gets its providers
    picked up without a restart ordering dance.
    """
    # Imported here rather than at module scope: the providers import this
    # module for the base class.
    from .providers import BUILT_IN  # noqa: PLC0415

    for provider_class in BUILT_IN:
        registry.register(provider_class(hass))

    async def _process_platform(_hass: HomeAssistant, integration: str, platform: Any) -> None:
        """Let one integration add its providers."""
        register = getattr(platform, "async_register_today_tomorrow_providers", None)
        if register is None:
            _LOGGER.warning(
                "%s has a %s platform with no async_register_today_tomorrow_providers",
                integration,
                PROVIDER_PLATFORM,
            )
            return

        def _register(provider: Provider) -> None:
            registry.register(provider)

        await register(hass, _register)

    await async_process_integration_platforms(hass, PROVIDER_PLATFORM, _process_platform)
    _LOGGER.debug("%s provider registry ready", DOMAIN)


def validate(provider: Provider, config: Mapping[str, Any]) -> dict[str, Any]:
    """Return a provider's own options, validated.

    The keys the resolver owns are stripped first: a provider's schema should
    describe what it needs and nothing else, so adding a shared key here never
    means touching every provider.
    """
    from .const import (  # noqa: PLC0415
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
    )

    shared = {
        CONF_TYPE,
        CONF_TITLE,
        CONF_ICON,
        CONF_KEY,
        CONF_HIDE_WHEN_EMPTY,
        CONF_SHOW_EMPTY,
        CONF_SHOW_DAY_LABELS,
        CONF_SHOW_TITLE,
        CONF_SHOW_ICONS,
        CONF_LAYOUT,
        CONF_ITEM_TEMPLATE,
        CONF_ITEM_DETAIL_TEMPLATE,
        CONF_ITEM_ICON_TEMPLATE,
        CONF_VARIANT,
        CONF_COLOR,
        CONF_HIDE_ICONS_FOR,
        CONF_SECTION_TEMPLATE,
        CONF_DAYS,
    }
    options = {key: value for key, value in config.items() if key not in shared}
    if provider.config_schema is None:
        return options
    validated: dict[str, Any] = provider.config_schema(options)
    return validated


RegisterProvider = Callable[[Provider], None]
"""What an integration's platform is handed to add its providers with."""
