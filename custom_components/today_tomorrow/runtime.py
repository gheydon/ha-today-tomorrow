"""What the integration holds while it is running.

Only the provider registry, which is deliberately not per config entry: a
provider another integration registers belongs to the instance, and a card
asking which types exist should get the same answer however many entries
happen to be set up.
"""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.core import HomeAssistant, callback
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN
from .provider import ProviderRegistry

DATA: HassKey[TodayTomorrowRuntime] = HassKey(DOMAIN)


@dataclass(slots=True)
class TodayTomorrowRuntime:
    """The registry, and whether the card has been served up."""

    registry: ProviderRegistry
    card_registered: bool = False


@callback
def runtime_for(hass: HomeAssistant) -> TodayTomorrowRuntime:
    """Return the running state, which setup has always put there first."""
    return hass.data[DATA]
