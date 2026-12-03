"""Whatever a template says.

The escape hatch: anything Home Assistant can answer with a template can go on
the card without a provider being written for it. The template is rendered
once per day, with the day it is being asked about in scope, so one line can
answer for both columns.

Rendering happens here rather than in the browser on purpose. A card cannot
render a template itself — it would have to open a subscription per template
per viewer — and doing it once in Python means every viewer sees the same
answer at the same moment.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from datetime import date
from typing import Any

import voluptuous as vol
from homeassistant.exceptions import TemplateError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.template import Template

from ..models import Item, Window
from ..provider import Found, Provider, ProviderError

_LOGGER = logging.getLogger(__name__)

CONF_TEMPLATE = "template"
CONF_DETAIL = "detail"
CONF_ICON_TEMPLATE = "icon_template"
CONF_HIDE_EMPTY = "hide_empty"

TEMPLATE_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_TEMPLATE): cv.template,
        vol.Optional(CONF_DETAIL): cv.template,
        vol.Optional(CONF_ICON_TEMPLATE): cv.template,
        vol.Optional(CONF_HIDE_EMPTY, default=True): cv.boolean,
    }
)


class TemplateProvider(Provider):
    """Render a template for each day and show what it returns."""

    type = "template"
    default_title = "Template"
    default_icon = None

    config_schema = TEMPLATE_SCHEMA

    options = (
        {"name": CONF_TEMPLATE, "required": True, "selector": {"template": {}}},
        {"name": CONF_DETAIL, "selector": {"template": {}}},
        {"name": CONF_ICON_TEMPLATE, "selector": {"template": {}}},
        {"name": CONF_HIDE_EMPTY, "selector": {"boolean": {}}},
    )

    async def async_resolve(self, config: Mapping[str, Any], window: Window) -> Found:
        """Return one item per day, from the rendered templates."""
        hide_empty = config.get(CONF_HIDE_EMPTY, True)
        found: dict[date, list[Item]] = {}
        failures: list[str] = []

        for day in window.dates:
            variables = self._variables(day, window)
            try:
                label = str(config[CONF_TEMPLATE].async_render(variables, parse_result=False))
            except TemplateError as err:
                failures.append(str(err))
                continue
            if hide_empty and not label.strip():
                continue
            detail = self._render(config[CONF_DETAIL], variables) if CONF_DETAIL in config else None
            icon = (
                self._render(config[CONF_ICON_TEMPLATE], variables)
                if CONF_ICON_TEMPLATE in config
                else None
            )
            found[day] = [
                Item(
                    label=label,
                    detail=detail or None,
                    icon=icon or None,
                    all_day=True,
                )
            ]

        if failures and not found:
            # Every day failed, so the template itself is wrong rather than one
            # day's entity being absent. Left to the per-day handling below it
            # would draw an empty section, which reads as "nothing on" when the
            # truth is that nothing could be worked out at all.
            raise ProviderError(f"Template could not be rendered: {failures[0]}")
        if failures:
            _LOGGER.warning("Template rendered for some days but not others: %s", failures[0])
        return found

    def _variables(self, day: date, window: Window) -> dict[str, Any]:
        """Return what the template can see.

        ``offset`` rather than a bare ``is_today`` flag, so the same template
        still makes sense if someone asks for more than two days.
        """
        return {
            "day": day,
            "date": day.isoformat(),
            "offset": (day - window.dates[0]).days,
            "is_today": day == window.dates[0],
        }

    def _render(self, template: Template, variables: Mapping[str, Any]) -> str | None:
        """Render a secondary template, or None if it could not be rendered.

        Only the detail and the icon come through here. Either one failing
        costs that part of the row and nothing more, so it is logged rather
        than raised; the label is handled in ``async_resolve``, where a
        failure has to be reported.
        """
        try:
            return str(template.async_render(variables, parse_result=False))
        except TemplateError as err:
            _LOGGER.warning("Template %s could not be rendered: %s", template.template, err)
            return None

    def tracked_entities(self, config: Mapping[str, Any]) -> set[str]:
        """Return the entities the templates read.

        Worked out by rendering for the first day and asking what was touched.
        A template whose reads depend on the day could touch something else
        tomorrow, so this is a good guess rather than a guarantee; the daily
        rollover re-resolves everything anyway.
        """
        entities: set[str] = set()
        for key in (CONF_TEMPLATE, CONF_DETAIL, CONF_ICON_TEMPLATE):
            template = config.get(key)
            if template is None:
                continue
            try:
                info = template.async_render_to_info()
            except TemplateError:
                continue
            if info.all_states or info.all_states_lifecycle:
                # Reads the whole machine, so there is nothing useful to track.
                return set()
            entities.update(info.entities)
        return entities
