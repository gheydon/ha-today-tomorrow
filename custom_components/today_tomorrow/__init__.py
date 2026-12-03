"""Today / Tomorrow: one card, fed by providers.

The integration does three things. It holds the registry of providers, it
answers the card's websocket commands, and it serves the card's own JavaScript
so nobody has to install a second repository or add a dashboard resource by
hand.
"""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import CARD_FILENAME, CARD_URL_PATH, DOMAIN
from .provider import ProviderRegistry, async_setup_providers
from .runtime import DATA, TodayTomorrowRuntime, runtime_for
from .websocket import async_register

_LOGGER = logging.getLogger(__name__)

# There is nothing to configure in YAML; everything a card shows is in the
# card's own configuration. Declaring this stops Home Assistant warning that
# the domain was not expected in configuration.yaml.
CONFIG_SCHEMA = cv.empty_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the registry and the websocket API.

    Both belong to the instance rather than to a config entry: a provider
    another integration registers is not owned by an entry, and the registry
    has to exist before the first card asks what types there are.
    """
    registry = ProviderRegistry()
    hass.data[DATA] = TodayTomorrowRuntime(registry=registry)
    await async_setup_providers(hass, registry)
    async_register(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Serve the card."""
    await _async_register_card(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the entry.

    The card's static path and script tag are deliberately left in place. Home
    Assistant cannot unregister either without a restart, and removing the
    integration while a dashboard still has the card on it would otherwise
    leave an unrenderable card rather than one that merely has no data.
    """
    return True


async def _async_register_card(hass: HomeAssistant) -> None:
    """Serve the bundled card and tell the frontend to load it.

    Done once however many entries exist. The URL carries a stamp so a changed
    bundle is fetched rather than served from the browser's cache, which is
    also why the files themselves can be cached hard.

    The stamp is the version *and* the bundle's own modification time. The
    version alone is not enough: it changes once per release, while the bundle
    changes on every ``npm run build``, so a developer rebuilding against a
    running instance would keep being served the card they had before — with
    nothing in any log to say so.
    """
    runtime = runtime_for(hass)
    if runtime.card_registered:
        return

    www = Path(__file__).parent / "www"
    bundle = www / CARD_FILENAME
    if not bundle.is_file():
        _LOGGER.error(
            "The card bundle is missing from %s. A release zip ships it; a checkout needs "
            "'npm install && npm run build' before the card will load",
            www,
        )
        return

    await hass.http.async_register_static_paths([StaticPathConfig(f"/{DOMAIN}", str(www), True)])

    integration = await async_get_integration(hass, DOMAIN)
    stamp = await hass.async_add_executor_job(_bundle_stamp, bundle, integration.version)
    add_extra_js_url(hass, f"{CARD_URL_PATH}?v={stamp}")

    runtime.card_registered = True
    _LOGGER.debug("Serving %s from %s as v=%s", CARD_URL_PATH, bundle, stamp)


def _bundle_stamp(bundle: Path, version: str | None) -> str:
    """Return a cache key that changes whenever the bundle does."""
    try:
        built = int(bundle.stat().st_mtime)
    except OSError:  # pragma: no cover - the caller already checked it is there
        return str(version or "0")
    return f"{version or '0'}-{built}"
