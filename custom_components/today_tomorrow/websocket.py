"""The websocket commands the card talks to.

Three of them: what providers exist, resolve this configuration once, and keep
resolving it until I go away. The card's configuration is the only source of
truth, so nothing here is stored — the card sends what it has and gets back
what to draw.
"""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_change

from .const import DEFAULT_DAYS, DOMAIN
from .models import Section, Window
from .resolver import (
    DAYS_SCHEMA,
    OFFSET_SCHEMA,
    PLUGINS_SCHEMA,
    async_resolve,
    tracked_entities,
    window_for,
)
from .runtime import runtime_for

_LOGGER = logging.getLogger(__name__)

# How long to sit on a flurry of state changes before resolving again. Several
# entities changing at once is the normal case — a calendar rolling over at
# midnight moves every calendar in the house — and each change would otherwise
# cost a full round of provider calls.
PUSH_COOLDOWN = 0.75


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register the commands."""
    websocket_api.async_register_command(hass, ws_providers)
    websocket_api.async_register_command(hass, ws_resolve)
    websocket_api.async_register_command(hass, ws_subscribe)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/providers"})
@callback
def ws_providers(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Describe the providers that are registered.

    The card's editor builds its type picker from this rather than a hardcoded
    list, so a provider another integration adds is offered without the card
    knowing anything about it.
    """
    connection.send_result(msg["id"], {"providers": runtime_for(hass).registry.describe()})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/resolve",
        vol.Required("plugins"): PLUGINS_SCHEMA,
        vol.Optional("days", default=DEFAULT_DAYS): DAYS_SCHEMA,
        vol.Optional("offset", default=0): OFFSET_SCHEMA,
    }
)
@websocket_api.async_response
async def ws_resolve(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Resolve a card's configuration once."""
    window = window_for(hass, msg["days"], msg["offset"])
    sections = await async_resolve(hass, runtime_for(hass).registry, msg["plugins"], window)
    connection.send_result(msg["id"], _payload(window, sections, msg["offset"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/subscribe",
        vol.Required("plugins"): PLUGINS_SCHEMA,
        vol.Optional("days", default=DEFAULT_DAYS): DAYS_SCHEMA,
        vol.Optional("offset", default=0): OFFSET_SCHEMA,
    }
)
@websocket_api.async_response
async def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Resolve a card's configuration and keep it up to date.

    Two things make a card stale: something it is showing changed, or the day
    did. The first is watched per entity, the second on the clock — at local
    midnight every row means a different date, whether or not any state moved.
    """
    registry = runtime_for(hass).registry
    plugins = msg["plugins"]
    days = msg["days"]
    offset = msg["offset"]
    msg_id = msg["id"]

    async def _async_push() -> None:
        """Resolve again and send the result.

        The window is rebuilt rather than remembered, so the offset is still
        read against whatever today is now: a card stepped to tomorrow and
        left alone rolls over to the next day at midnight like every other
        card, instead of staying on a date that has since gone past.
        """
        window = window_for(hass, days, offset)
        sections = await async_resolve(hass, registry, plugins, window)
        connection.send_message(
            websocket_api.event_message(msg_id, _payload(window, sections, offset))
        )

    debouncer = Debouncer(
        hass,
        _LOGGER,
        cooldown=PUSH_COOLDOWN,
        immediate=True,
        function=_async_push,
    )

    @callback
    def _state_changed(_event: Event[EventStateChangedData]) -> None:
        """Note that something on the card moved."""
        debouncer.async_schedule_call()

    @callback
    def _rolled_over(_now: Any) -> None:
        """Note that today is now a different day."""
        debouncer.async_schedule_call()

    removes = [async_track_time_change(hass, _rolled_over, hour=0, minute=0, second=0)]

    if entities := tracked_entities(hass, registry, plugins):
        removes.append(async_track_state_change_event(hass, sorted(entities), _state_changed))
    else:
        _LOGGER.debug("Nothing to watch for this card; it will refresh on the day rolling over")

    @callback
    def _unsubscribe() -> None:
        """Stop watching when the card goes away."""
        for remove in removes:
            remove()
        debouncer.async_cancel()

    connection.subscriptions[msg_id] = _unsubscribe
    connection.send_result(msg_id)

    # The first payload goes out as an event like every later one, so the card
    # has a single code path for "here is what to draw".
    await _async_push()


@callback
def _payload(window: Window, sections: list[Section], anchor: int) -> dict[str, Any]:
    """Return the body of a resolve result or push event."""
    return {
        "dates": [day.isoformat() for day in window.dates],
        # Where the window starts, in days from today. The card needs it to
        # name the days: a day's offset says where it sits in the window, so
        # on a card showing yesterday the first one is offset zero and is not
        # today. Sent rather than assumed, because the card and the instance
        # can disagree about what day it is.
        "anchor": anchor,
        "sections": [section.as_dict() for section in sections],
    }
