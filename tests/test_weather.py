"""The forecast provider: grouping onto days, and wording the rows."""

from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo

import pytest
from homeassistant.const import ATTR_ENTITY_ID, ATTR_SUPPORTED_FEATURES
from homeassistant.core import ServiceCall, SupportsResponse
from homeassistant.util import dt as dt_util

from custom_components.today_tomorrow.models import Window
from custom_components.today_tomorrow.provider import ProviderError
from custom_components.today_tomorrow.providers.weather import (
    WeatherProvider,
    described,
    precipitation,
    temperatures,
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


def window() -> Window:
    return Window(dates=DAYS, tz=MELBOURNE)


def forecasting(hass, entries, *, exists=True, supports=7):
    """Stand in for the weather entity and its get_forecasts action.

    A real registered service rather than a patched call, so the provider has
    to ask for it the way it would on an instance — including the response
    being keyed by entity id, which is easy to get wrong.
    """
    if exists:
        hass.states.async_set("weather.home", "sunny", {ATTR_SUPPORTED_FEATURES: supports})

    async def _handle(call: ServiceCall) -> dict:
        assert call.data["type"] in ("daily", "twice_daily", "hourly")
        return {call.data[ATTR_ENTITY_ID]: {"forecast": entries}}

    hass.services.async_register(
        "weather",
        "get_forecasts",
        _handle,
        supports_response=SupportsResponse.ONLY,
    )
    return WeatherProvider(hass)


def test_conditions_are_translated_not_echoed() -> None:
    """ "partlycloudy" is what the machine calls it, not what anyone reads."""
    assert described("partlycloudy") == ("Partly cloudy", "mdi:weather-partly-cloudy")
    assert described("lightning-rainy")[0] == "Thunderstorms and rain"
    assert described("clear-night") == ("Clear", "mdi:weather-night")


def test_an_unknown_condition_keeps_its_own_name() -> None:
    """A forecast inventing a condition is still telling the truth about it."""
    label, icon = described("volcanic-ash")
    assert label == "Volcanic ash"
    assert icon == "mdi:weather-cloudy"


def test_no_condition_at_all_falls_back() -> None:
    assert described(None)[0] == "Forecast"


def test_temperatures_read_as_a_range_low_first() -> None:
    """The low is the one people plan around, so it leads."""
    assert temperatures({"temperature": 31.4, "templow": 13.6}, "°C") == "14–31°C"


def test_one_temperature_is_not_dressed_up_as_a_range() -> None:
    """An hourly forecast has no low, and inventing one would be a lie."""
    assert temperatures({"temperature": 22}, "°C") == "22°C"
    assert temperatures({"templow": 9}, "°C") == "9°C"
    assert temperatures({}, "°C") is None


def test_precipitation_combines_a_chance_with_an_amount() -> None:
    assert (
        precipitation({"precipitation_probability": 60, "precipitation": 5.0}, "mm")
        == "60% chance of 5 mm"
    )


def test_precipitation_uses_whichever_half_it_was_given() -> None:
    """They answer different questions, and a forecast may carry either."""
    assert precipitation({"precipitation_probability": 20}, "mm") == "20% chance of rain"
    assert precipitation({"precipitation": 2.5}, "mm") == "2.5 mm"
    assert precipitation({}, "mm") is None


def test_a_zero_chance_is_worth_saying() -> None:
    """ "0% chance of rain" is an answer; a blank is not."""
    assert precipitation({"precipitation_probability": 0}, "mm") == "0% chance of rain"


async def test_the_daily_forecast_lands_one_row_per_day(hass) -> None:
    provider = forecasting(
        hass,
        [
            {
                "datetime": "2026-12-04T00:00:00+11:00",
                "condition": "sunny",
                "temperature": 31.4,
                "templow": 13.6,
                "precipitation_probability": 0,
            },
            {
                "datetime": "2026-12-05T00:00:00+11:00",
                "condition": "rainy",
                "temperature": 19.0,
                "templow": 12.0,
                "precipitation": 8.0,
                "precipitation_probability": 90,
            },
        ],
    )
    found = await provider.async_resolve({"entity": "weather.home", "forecast": "daily"}, window())
    assert [i.label for i in found[DAYS[0]]] == ["Sunny"]
    assert found[DAYS[0]][0].detail == "14–31°C, 0% chance of rain"
    assert found[DAYS[1]][0].detail == "12–19°C, 90% chance of 8 mm"
    assert found[DAYS[1]][0].icon == "mdi:weather-rainy"


async def test_a_forecast_beyond_the_window_is_left_out(hass) -> None:
    """A daily forecast runs a week ahead; the card asked for two days."""
    provider = forecasting(
        hass,
        [
            {"datetime": "2026-12-05T00:00:00+11:00", "condition": "sunny"},
            {"datetime": "2026-12-09T00:00:00+11:00", "condition": "cloudy"},
        ],
    )
    found = await provider.async_resolve({"entity": "weather.home"}, window())
    assert set(found) == {DAYS[1]}


async def test_hourly_entries_group_onto_the_day_they_fall_on(hass) -> None:
    """Several rows for one day, in the local timezone rather than UTC."""
    provider = forecasting(
        hass,
        [
            # 23:00 UTC on the 3rd is 10:00 on the 4th in Melbourne: the
            # grouping has to be local or this lands on the wrong day.
            {"datetime": "2026-12-03T23:00:00+00:00", "condition": "sunny", "temperature": 24},
            {"datetime": "2026-12-04T04:00:00+00:00", "condition": "cloudy", "temperature": 28},
        ],
    )
    found = await provider.async_resolve({"entity": "weather.home", "forecast": "hourly"}, window())
    assert set(found) == {DAYS[0]}
    assert [i.label for i in found[DAYS[0]]] == ["Sunny", "Cloudy"]
    assert found[DAYS[0]][0].all_day is False


async def test_a_night_half_says_so(hass) -> None:
    """Otherwise "Sunny" then "Clear" on one day reads as a contradiction."""
    provider = forecasting(
        hass,
        [
            {"datetime": "2026-12-04T07:00:00+11:00", "condition": "sunny", "is_daytime": True},
            {
                "datetime": "2026-12-04T19:00:00+11:00",
                "condition": "clear-night",
                "is_daytime": False,
            },
        ],
    )
    found = await provider.async_resolve(
        {"entity": "weather.home", "forecast": "twice_daily"}, window()
    )
    assert [i.label for i in found[DAYS[0]]] == ["Sunny", "Clear overnight"]


async def test_the_whole_forecast_entry_reaches_a_template(hass) -> None:
    """So a template can say "windy" without an option being added for it."""
    provider = forecasting(
        hass,
        [{"datetime": "2026-12-04T00:00:00+11:00", "condition": "windy", "wind_speed": 45.0}],
    )
    found = await provider.async_resolve({"entity": "weather.home"}, window())
    assert found[DAYS[0]][0].data["wind_speed"] == 45.0
    assert found[DAYS[0]][0].data["temperature_unit"]


async def test_a_missing_weather_entity_is_reported_plainly(hass) -> None:
    """The renamed entity is the most common way a working card stops working."""
    provider = forecasting(hass, [], exists=False)
    with pytest.raises(ProviderError, match="weather.home does not exist"):
        await provider.async_resolve({"entity": "weather.home"}, window())


async def test_an_entry_with_no_time_is_skipped_not_fatal(hass) -> None:
    """One unusable entry costs that row and nothing more."""
    provider = forecasting(
        hass,
        [
            {"condition": "sunny"},
            {"datetime": "2026-12-04T00:00:00+11:00", "condition": "cloudy"},
        ],
    )
    found = await provider.async_resolve({"entity": "weather.home"}, window())
    assert [i.label for i in found[DAYS[0]]] == ["Cloudy"]


async def test_the_detail_can_be_turned_off(hass) -> None:
    """Both halves, so a banner can be the condition and nothing else."""
    provider = forecasting(
        hass,
        [
            {
                "datetime": "2026-12-04T00:00:00+11:00",
                "condition": "sunny",
                "temperature": 31,
                "precipitation_probability": 10,
            }
        ],
    )
    found = await provider.async_resolve(
        {
            "entity": "weather.home",
            "show_temperature": False,
            "show_precipitation": False,
        },
        window(),
    )
    assert found[DAYS[0]][0].detail is None


async def test_the_forecast_entity_is_watched(hass) -> None:
    assert WeatherProvider(hass).tracked_entities({"entity": "weather.home"}) == {"weather.home"}


async def test_an_unsupported_forecast_type_says_what_is_offered(hass) -> None:
    """met.no has no twice-daily forecast, and the action's own complaint
    arrives with an exception class name in front of it."""
    # Daily | hourly, which is what met.no reports.
    provider = forecasting(hass, [], supports=3)
    with pytest.raises(ProviderError) as raised:
        await provider.async_resolve(
            {"entity": "weather.home", "forecast": "twice_daily"}, window()
        )
    assert str(raised.value) == (
        "weather.home has no twice_daily forecast. It offers: daily, hourly."
    )


async def test_an_entity_offering_no_forecast_at_all_says_so(hass) -> None:
    provider = forecasting(hass, [], supports=0)
    with pytest.raises(ProviderError, match="It offers none."):
        await provider.async_resolve({"entity": "weather.home"}, window())


async def test_hourly_rows_can_be_capped(hass) -> None:
    """A dozen rows a day is not a card, so the calendar's counter is reused."""
    provider = forecasting(
        hass,
        [
            {
                "datetime": f"2026-12-04T{hour:02d}:00:00+11:00",
                "condition": "sunny",
                "temperature": 20 + hour,
            }
            for hour in range(9, 15)
        ],
    )
    found = await provider.async_resolve(
        {"entity": "weather.home", "forecast": "hourly", "limit": 3}, window()
    )
    labels = [i.label for i in found[DAYS[0]]]
    assert labels == ["Sunny", "Sunny", "Sunny", "+3 more"]
