"""The options a provider describes must be options it actually accepts.

``options`` is for the visual editor and ``config_schema`` decides what is
valid. Two lists of the same names drift, so this holds them together: every
field the editor would offer has to be a field the schema takes, spelled the
same way, and anything marked required has to be required.
"""

from __future__ import annotations

from typing import Any

import pytest
import voluptuous as vol

from custom_components.today_tomorrow.providers import BUILT_IN
from custom_components.today_tomorrow.resolver import _LOOK_KEYS

# Selectors the card's editor knows how to render. A provider reaching for
# something outside this gets a form field that silently does nothing.
KNOWN_SELECTORS = {
    "entity",
    "boolean",
    "text",
    "number",
    "icon",
    "template",
    "select",
    "time",
}


def accepted(validator: Any) -> dict[str, Any]:
    """Return the keys a validator accepts, looking inside All and Any."""
    if isinstance(validator, vol.Schema):
        schema = validator.schema
        if isinstance(schema, dict):
            return {str(marker): marker for marker in schema}
        return {}
    for attribute in ("validators", "_validators"):
        parts = getattr(validator, attribute, None)
        if parts:
            keys: dict[str, Any] = {}
            for part in parts:
                keys.update(accepted(part))
            return keys
    return {}


@pytest.mark.parametrize("provider_class", BUILT_IN, ids=lambda cls: cls.type)
def test_every_described_option_is_one_the_schema_accepts(provider_class) -> None:
    """A form field the schema would reject is worse than no form field."""
    if not provider_class.options:
        pytest.skip(f"{provider_class.type} describes no options")
    keys = accepted(provider_class.config_schema)
    for option in provider_class.options:
        assert option["name"] in keys, (
            f"{provider_class.type} offers '{option['name']}' in its editor, "
            f"but its schema accepts only {sorted(keys)}"
        )


@pytest.mark.parametrize("provider_class", BUILT_IN, ids=lambda cls: cls.type)
def test_required_options_are_required_in_the_schema(provider_class) -> None:
    """Marking a field required in the form has to mean something."""
    keys = accepted(provider_class.config_schema)
    for option in provider_class.options:
        if not option.get("required"):
            continue
        marker = keys[option["name"]]
        assert isinstance(marker, vol.Required | vol.Exclusive), (
            f"{provider_class.type} marks '{option['name']}' required in its editor, "
            f"but the schema has it as {type(marker).__name__}"
        )


@pytest.mark.parametrize("provider_class", BUILT_IN, ids=lambda cls: cls.type)
def test_every_option_uses_a_selector_the_editor_renders(provider_class) -> None:
    """An unknown selector draws nothing, which looks like a broken editor."""
    for option in provider_class.options:
        selector = option.get("selector")
        assert isinstance(selector, dict) and len(selector) == 1, option
        assert next(iter(selector)) in KNOWN_SELECTORS, (
            f"{provider_class.type} uses selector {selector} for '{option['name']}', "
            f"which the card's editor does not render"
        )


def test_describe_carries_the_options_to_the_card() -> None:
    """The editor builds its forms from this, so it has to be in the payload."""
    from custom_components.today_tomorrow.provider import ProviderRegistry

    registry = ProviderRegistry()
    for provider_class in BUILT_IN:
        registry.register(provider_class(None))

    described = {entry["type"]: entry for entry in registry.describe()}
    assert set(described) == {provider_class.type for provider_class in BUILT_IN}
    assert described["calendar"]["options"][0]["name"] == "entity"
    assert described["calendar"]["options"][0]["selector"] == {"entity": {"domain": "calendar"}}


def test_a_providers_defaults_are_keys_the_resolver_owns() -> None:
    """A preference for a key nothing reads is a preference nothing applies.

    ``defaults`` is only consulted for the presentation the resolver strips
    out and puts on the section. Spelling one of those wrong, or reaching for
    an option that belongs to the provider's own schema, would be silent.
    """
    for provider_class in BUILT_IN:
        unknown = set(provider_class.defaults) - set(_LOOK_KEYS)
        assert not unknown, f"{provider_class.type} prefers keys nobody reads: {sorted(unknown)}"
