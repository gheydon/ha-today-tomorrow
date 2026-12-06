"""Several providers on one line.

The card already puts each plugin in its own section, which is right when the
sections are about different things. It is wrong when they are about the same
thing: whether today is a school day and what the sky is doing are both
"what sort of day is it", and two banners say that worse than one line does.

So this is a provider that holds other plugins. It resolves each of them for
the same window and merges what they found onto the same days, in the order
they were written. Everything else — the layout, the banner, the templates —
is the ordinary section machinery, because to the card this is one section
like any other.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import replace
from datetime import date
from typing import Any

import voluptuous as vol

from .. import restyle
from ..const import CONF_TYPE
from ..models import Item, Window
from ..provider import Found, Provider, ProviderError, validate

_LOGGER = logging.getLogger(__name__)

CONF_PLUGINS = "plugins"

GROUP_SCHEMA = vol.Schema(
    {
        # A real list of real mappings. Not ensure_list: a single mapping
        # written where a list belongs is a mistake worth reporting, and
        # coercing it would hide the day someone meant to add a second one.
        vol.Required(CONF_PLUGINS): vol.All(
            [dict],
            vol.Length(min=1, msg="a group needs at least one plugin"),
        )
    }
)


class GroupProvider(Provider):
    """Resolve several plugins and merge them onto the same days."""

    type = "group"
    default_title = "Today"
    default_icon = None

    config_schema = GROUP_SCHEMA

    # `plugins` is a list of whole plugin configurations, which no selector
    # expresses, so it is left to YAML rather than described badly. The editor
    # keeps it as it is.
    options = ()

    async def async_resolve(self, config: Mapping[str, Any], window: Window) -> Found:
        """Return every child's items, merged by day and kept in order."""
        from ..runtime import runtime_for  # noqa: PLC0415 - avoids a cycle at import

        registry = runtime_for(self.hass).registry
        found: dict[date, list[Item]] = {}

        for position, child in enumerate(config[CONF_PLUGINS]):
            child_type = str(child.get(CONF_TYPE) or "")
            name = f"plugin {position + 1} ({child_type or 'no type'})"

            if child_type == self.type:
                # Nothing good comes of it and a configuration that nests into
                # itself would recurse until the stack gave out.
                raise ProviderError(f"{name}: a group cannot contain another group.")

            provider = registry.get(child_type)
            if provider is None:
                known = ", ".join(
                    described["type"]
                    for described in registry.describe()
                    if described["type"] != self.type
                )
                raise ProviderError(f"{name}: no such provider. Known types: {known}")

            try:
                options = validate(provider, child)
            except vol.Invalid as err:
                raise ProviderError(f"{name}: bad configuration: {err}") from err

            try:
                items = await provider.async_resolve(options, window)
            except ProviderError as err:
                # Named, because "calendar.school does not exist" on a line
                # holding three plugins does not say which one meant it.
                raise ProviderError(f"{name}: {err}") from err

            # Each child's own templates run over its own items, so the
            # weather can be worded short while the school day is left alone.
            items = restyle.apply(self.hass, child, items, window)

            # The card looks a renderer up by the section's type, and this
            # section is a group — so without saying otherwise, a bin merged
            # onto this line would lose the renderer that draws it as a bin.
            # Each child says which renderer its items want; one that already
            # named a renderer keeps it, since it knew something this does not.
            for day, day_items in items.items():
                found.setdefault(day, []).extend(
                    item if item.renderer else replace(item, renderer=child_type)
                    for item in day_items
                )

        return found

    def tracked_entities(self, config: Mapping[str, Any]) -> set[str]:
        """Return what every child depends on, templates included."""
        from ..runtime import runtime_for  # noqa: PLC0415 - avoids a cycle at import

        registry = runtime_for(self.hass).registry
        entities: set[str] = set()
        for child in config.get(CONF_PLUGINS) or ():
            entities.update(restyle.template_entities(self.hass, child))
            provider = registry.get(str(child.get(CONF_TYPE) or ""))
            if provider is None:
                continue
            try:
                options = validate(provider, child)
            except vol.Invalid:
                continue
            try:
                entities.update(provider.tracked_entities(options))
            except Exception:  # noqa: BLE001 - only ever an optimisation
                _LOGGER.debug("Child %s could not list its entities", provider.type)
        return entities
