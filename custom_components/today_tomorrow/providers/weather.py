"""What the sky is going to do.

A forecast is already per-day, which is most of the work done: the daily
forecast has one entry for today and one for tomorrow, and they line up with
the card's columns without any arithmetic. The other two kinds do not, so they
are grouped onto the day they fall on and a day can hold several rows.

Everything the forecast carried is passed through in ``data``, untouched and
under its own name, so a template can say "chance of rain" in whatever words
suit without this provider growing an option for each one.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from datetime import date
from typing import Any

import voluptuous as vol
from homeassistant.components.weather import DOMAIN as WEATHER_DOMAIN
from homeassistant.components.weather import WeatherEntityFeature
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_SUPPORTED_FEATURES,
    STATE_UNAVAILABLE,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from ..models import Item, Window
from ..provider import Found, Provider, ProviderError
from .calendar import capped

_LOGGER = logging.getLogger(__name__)

CONF_ENTITY = "entity"
CONF_FORECAST = "forecast"
CONF_LIMIT = "limit"
CONF_SHOW_TEMPERATURE = "show_temperature"
CONF_SHOW_PRECIPITATION = "show_precipitation"

SERVICE_GET_FORECASTS = "get_forecasts"

FORECAST_DAILY = "daily"
FORECAST_TWICE_DAILY = "twice_daily"
FORECAST_HOURLY = "hourly"
FORECASTS = (FORECAST_DAILY, FORECAST_TWICE_DAILY, FORECAST_HOURLY)

# Which feature flag each kind needs, so an entity that cannot answer is
# told apart from one that failed to.
REQUIRES: Mapping[str, WeatherEntityFeature] = {
    FORECAST_DAILY: WeatherEntityFeature.FORECAST_DAILY,
    FORECAST_TWICE_DAILY: WeatherEntityFeature.FORECAST_TWICE_DAILY,
    FORECAST_HOURLY: WeatherEntityFeature.FORECAST_HOURLY,
}

# Home Assistant's condition vocabulary is fixed, so this is a translation
# rather than a guess. The words are the ones a forecast would use out loud:
# "partlycloudy" is what the machine calls it, not what anyone reads.
CONDITIONS: Mapping[str, tuple[str, str]] = {
    "clear-night": ("Clear", "mdi:weather-night"),
    "cloudy": ("Cloudy", "mdi:weather-cloudy"),
    "exceptional": ("Exceptional", "mdi:alert-circle-outline"),
    "fog": ("Fog", "mdi:weather-fog"),
    "hail": ("Hail", "mdi:weather-hail"),
    "lightning": ("Thunderstorms", "mdi:weather-lightning"),
    "lightning-rainy": ("Thunderstorms and rain", "mdi:weather-lightning-rainy"),
    "partlycloudy": ("Partly cloudy", "mdi:weather-partly-cloudy"),
    "pouring": ("Pouring", "mdi:weather-pouring"),
    "rainy": ("Rain", "mdi:weather-rainy"),
    "snowy": ("Snow", "mdi:weather-snowy"),
    "snowy-rainy": ("Sleet", "mdi:weather-snowy-rainy"),
    "sunny": ("Sunny", "mdi:weather-sunny"),
    "windy": ("Windy", "mdi:weather-windy"),
    "windy-variant": ("Windy", "mdi:weather-windy-variant"),
}

FALLBACK_ICON = "mdi:weather-cloudy"

WEATHER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_ENTITY): cv.entity_domain(WEATHER_DOMAIN),
        vol.Optional(CONF_FORECAST, default=FORECAST_DAILY): vol.In(FORECASTS),
        vol.Optional(CONF_LIMIT): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional(CONF_SHOW_TEMPERATURE, default=True): cv.boolean,
        vol.Optional(CONF_SHOW_PRECIPITATION, default=True): cv.boolean,
    }
)


def described(condition: str | None) -> tuple[str, str]:
    """Return the label and icon for a forecast condition.

    An unknown condition keeps its own name rather than being hidden behind
    "Unknown": a forecast provider that invents a condition is still telling
    the truth about it, and the word is more use than a blank.
    """
    if not condition:
        return "Forecast", FALLBACK_ICON
    if condition in CONDITIONS:
        return CONDITIONS[condition]
    return condition.replace("-", " ").replace("_", " ").capitalize(), FALLBACK_ICON


def temperatures(entry: Mapping[str, Any], unit: str) -> str | None:
    """Return the temperature range, or the single figure if that is all there is.

    An hourly forecast has one temperature and no low, so a range would be
    invented. A daily one usually has both, and the low is the one people
    actually plan around.
    """
    high = entry.get("temperature")
    low = entry.get("templow")
    if high is None and low is None:
        return None
    if low is None:
        return f"{round(high)}{unit}"
    if high is None:
        return f"{round(low)}{unit}"
    return f"{round(low)}–{round(high)}{unit}"


def precipitation(entry: Mapping[str, Any], unit: str) -> str | None:
    """Return how wet it is going to be, in as few words as the data allows.

    The chance and the amount answer different questions and a forecast may
    carry either, so whichever is present is used and both are combined when
    both are. A zero chance is worth saying; a missing one is not.
    """
    chance = entry.get("precipitation_probability")
    amount = entry.get("precipitation")
    if chance is None and not amount:
        return None
    if amount:
        rounded = round(float(amount), 1)
        amount_text = f"{rounded:g} {unit}"
        if chance is None:
            return amount_text
        return f"{round(chance)}% chance of {amount_text}"
    return f"{round(chance)}% chance of rain"


class WeatherProvider(Provider):
    """Show the forecast for each day."""

    type = "weather"
    default_title = "Weather"
    default_icon = "mdi:weather-partly-cloudy"

    config_schema = WEATHER_SCHEMA

    options = (
        {
            "name": CONF_ENTITY,
            "required": True,
            "selector": {"entity": {"domain": WEATHER_DOMAIN}},
        },
        {
            "name": CONF_FORECAST,
            "selector": {"select": {"options": list(FORECASTS), "mode": "dropdown"}},
        },
        {"name": CONF_LIMIT, "selector": {"number": {"min": 1, "max": 24, "mode": "box"}}},
        {"name": CONF_SHOW_TEMPERATURE, "selector": {"boolean": {}}},
        {"name": CONF_SHOW_PRECIPITATION, "selector": {"boolean": {}}},
    )

    async def async_resolve(self, config: Mapping[str, Any], window: Window) -> Found:
        """Return the forecast entries that fall on each day."""
        entity_id = config[CONF_ENTITY]
        state = self.hass.states.get(entity_id)
        if state is None:
            raise ProviderError(
                f"{entity_id} does not exist. It may have been renamed, "
                "or its integration may have failed to load."
            )

        if state.state == STATE_UNAVAILABLE:
            # As with a calendar: unavailable entities are skipped rather than
            # asked, so the action matches nothing and fails without saying
            # which entity it meant.
            raise ProviderError(
                f"{entity_id} is unavailable, so it has nothing to answer with. "
                "Check whether the integration behind it has finished starting."
            )

        kind = config.get(CONF_FORECAST, FORECAST_DAILY)
        # Asked up front rather than left to the action, whose own complaint
        # arrives with an exception class name in front of it and does not say
        # what the entity *can* do. Not every forecaster offers all three.
        supported = WeatherEntityFeature(state.attributes.get(ATTR_SUPPORTED_FEATURES) or 0)
        if REQUIRES[kind] not in supported:
            offered = [name for name, flag in REQUIRES.items() if flag in supported]
            raise ProviderError(
                f"{entity_id} has no {kind} forecast. "
                + (f"It offers: {', '.join(offered)}." if offered else "It offers none.")
            )

        try:
            response = await self.hass.services.async_call(
                WEATHER_DOMAIN,
                SERVICE_GET_FORECASTS,
                {ATTR_ENTITY_ID: entity_id, "type": kind},
                blocking=True,
                return_response=True,
            )
        except HomeAssistantError as err:
            # As with a calendar: the state is there to be found, the entity
            # the action would ask is not, and the action does not say which
            # one it failed to match.
            raise ProviderError(f"{entity_id} could not be asked for a forecast: {err}") from err
        entries = (response or {}).get(entity_id, {}).get("forecast", [])

        units = self.hass.config.units
        degrees = units.temperature_unit
        length = units.accumulated_precipitation_unit

        wanted = set(window.dates)
        found: dict[date, list[Item]] = {}
        for entry in entries:
            moment = dt_util.parse_datetime(entry.get("datetime") or "")
            if moment is None:
                _LOGGER.debug("Skipping a forecast entry with no usable time: %s", entry)
                continue
            day = window.day_of(moment)
            if day not in wanted:
                continue
            found.setdefault(day, []).append(self._item(entry, moment, config, degrees, length))

        if (limit := config.get(CONF_LIMIT)) is not None:
            # An hourly forecast is a dozen rows a day, so the counter the
            # calendar provider uses earns its keep here too.
            return {day: capped(items, limit) for day, items in found.items()}
        return found

    def _item(
        self,
        entry: Mapping[str, Any],
        moment: Any,
        config: Mapping[str, Any],
        degrees: str,
        length: str,
    ) -> Item:
        """Return one forecast entry as a row."""
        label, icon = described(entry.get("condition"))

        parts: list[str] = []
        if config.get(CONF_SHOW_TEMPERATURE, True) and (temps := temperatures(entry, degrees)):
            parts.append(temps)
        if config.get(CONF_SHOW_PRECIPITATION, True) and (wet := precipitation(entry, length)):
            parts.append(wet)

        # A twice-daily entry says which half of the day it is, and without it
        # two rows reading "Sunny" and "Clear" look like a contradiction.
        if entry.get("is_daytime") is False:
            label = f"{label} overnight"

        return Item(
            label=label,
            detail=", ".join(parts) or None,
            icon=icon,
            start=dt_util.as_local(moment),
            all_day=config.get(CONF_FORECAST, FORECAST_DAILY) == FORECAST_DAILY,
            state=entry.get("condition"),
            # Passed through whole: a template can reach for wind_speed or
            # humidity without this provider having an option for either.
            data={**entry, "temperature_unit": degrees, "precipitation_unit": length},
        )

    def tracked_entities(self, config: Mapping[str, Any]) -> set[str]:
        """Refresh when the forecast's own entity updates."""
        return {config[CONF_ENTITY]}
