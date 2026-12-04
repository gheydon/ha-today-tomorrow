"""Reshaping whatever a provider returned, the way the card asked for.

A provider says what it found; everything here says how it should read. These
are shared options rather than per-provider ones because "can I word this my
way" has the same answer for every provider, and no provider should have to
grow a formatting feature in order to be usable.

Templates are rendered in Python, once, for the same reason the template
provider is: every viewer sees the same words at the same moment, and a card
cannot render a template itself without a subscription per template per viewer.
"""

from __future__ import annotations

import dataclasses
import logging
from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import TemplateError
from homeassistant.helpers.template import Template

from .const import (
    CONF_HIDE_ICONS_FOR,
    CONF_ITEM_DETAIL_TEMPLATE,
    CONF_ITEM_ICON_TEMPLATE,
    CONF_ITEM_TEMPLATE,
    CONF_SECTION_TEMPLATE,
)
from .models import Day, Item, Window
from .provider import ProviderError

_LOGGER = logging.getLogger(__name__)

# Which option writes which field of the item.
FIELDS: tuple[tuple[str, str], ...] = (
    (CONF_ITEM_TEMPLATE, "label"),
    (CONF_ITEM_DETAIL_TEMPLATE, "detail"),
    (CONF_ITEM_ICON_TEMPLATE, "icon"),
)


def matches(label: str, needles: Sequence[str]) -> bool:
    """Return whether a label contains any of the needles, ignoring case.

    Substrings rather than whole labels, like the waste provider's own icon
    overrides: "General" should catch "General Waste" without anyone having to
    reproduce their council's exact wording.
    """
    lowered = label.casefold()
    return any(needle.casefold() in lowered for needle in needles)


def template_entities(hass: HomeAssistant, config: Mapping[str, Any]) -> set[str]:
    """Return the entities this section's own templates read.

    The provider says what entities it depends on, but a template written on
    top of it can reach for anything at all — and the usual thing to reach for
    is the sensor a notification was already worded from. Without this, such a
    section renders correctly once and then sits there: the provider's own
    entities are the only ones that wake the card, and a template reading
    something else would only catch up at the daily rollover.

    Worked out by rendering and asking what was touched, the same way the
    template provider does. A template whose reads depend on the day could
    touch something else tomorrow, so this is a good guess rather than a
    guarantee.
    """
    entities: set[str] = set()
    for key in (*(key for key, _ in FIELDS), CONF_SECTION_TEMPLATE):
        raw = config.get(key)
        if not raw:
            continue
        try:
            info = Template(raw, hass).async_render_to_info()
        except TemplateError:
            # Unrenderable without the scope it expects, which says nothing
            # about whether the entities it names are worth watching; but
            # there is no way to learn them from here, so leave it be.
            continue
        if info.all_states or info.all_states_lifecycle:
            # Reads the whole machine, so there is nothing useful to track.
            return set()
        entities.update(info.entities)
    return entities


def apply(
    hass: HomeAssistant,
    config: Mapping[str, Any],
    found: Mapping[date, list[Item]],
    window: Window,
) -> dict[date, list[Item]]:
    """Return the provider's items with the card's own adjustments applied.

    Nothing configured is the common case and costs one dict copy.
    """
    templates = {field: Template(config[key], hass) for key, field in FIELDS if config.get(key)}
    hide_icons_for: Sequence[str] = config.get(CONF_HIDE_ICONS_FOR) or ()
    if not templates and not hide_icons_for:
        return dict(found)

    failures: list[str] = []
    attempts = 0
    rendered: dict[date, list[Item]] = {}

    for day, items in found.items():
        variables = {
            "day": day,
            "date": day.isoformat(),
            "offset": (day - window.dates[0]).days,
            "is_today": day == window.dates[0],
        }
        out: list[Item] = []
        for item in items:
            changes: dict[str, Any] = {}
            for field, template in templates.items():
                attempts += 1
                try:
                    scope = {**variables, "item": item.as_dict()}
                    value = str(template.async_render(scope, parse_result=False))
                except TemplateError as err:
                    failures.append(str(err))
                    continue
                # The label is the one field that has to be a string; an empty
                # detail or icon means "drop it", which None says properly.
                changes[field] = value if field == "label" else (value or None)

            # Matched against the label as it will actually read, so a pattern
            # follows what is on screen rather than what the provider happened
            # to call it before a template got to it.
            label = changes.get("label", item.label)
            if hide_icons_for and matches(label, hide_icons_for):
                changes["icon"] = None

            out.append(dataclasses.replace(item, **changes) if changes else item)
        rendered[day] = out

    if failures and attempts and len(failures) == attempts:
        # Nothing rendered at all, so the template is wrong rather than one
        # item lacking whatever it reached for.
        raise ProviderError(f"Item template could not be rendered: {failures[0]}")
    if failures:
        _LOGGER.warning("An item template failed for some items: %s", failures[0])
    return rendered


def render_section(
    hass: HomeAssistant,
    config: Mapping[str, Any],
    days: Sequence[Day],
) -> str | None:
    """Render a whole section from one template, or None if none is configured.

    The per-item templates adjust what a provider found; this replaces the
    layout outright. Everything found is in scope at once, so a section can be
    written as a sentence, a list, or whatever shape suits — the same way a
    notification message is written, rather than through options the card has
    to have thought of in advance.
    """
    raw = config.get(CONF_SECTION_TEMPLATE)
    if not raw:
        return None

    rows = [
        {
            "date": day.day.isoformat(),
            "day": day.day,
            "offset": offset,
            "is_today": offset == 0,
            "items": [item.as_dict() for item in day.items],
        }
        for offset, day in enumerate(days)
    ]
    scope: dict[str, Any] = {
        "days": rows,
        # Flattened and split out, because most of what anyone writes here is
        # "what is on today" and digging it out of days[0] every time is noise.
        "items": [item for row in rows for item in row["items"]],
        "today": rows[0]["items"] if rows else [],
        "tomorrow": rows[1]["items"] if len(rows) > 1 else [],
    }

    try:
        return str(Template(raw, hass).async_render(scope, parse_result=False))
    except TemplateError as err:
        raise ProviderError(f"Section template could not be rendered: {err}") from err
