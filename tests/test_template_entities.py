"""Which entities a card is woken by: the provider's, and its templates'."""

from __future__ import annotations

from custom_components.today_tomorrow import restyle
from custom_components.today_tomorrow.provider import ProviderRegistry
from custom_components.today_tomorrow.providers.waste import WasteProvider
from custom_components.today_tomorrow.resolver import tracked_entities


async def test_a_section_template_is_woken_by_what_it_reads(hass) -> None:
    """A template worded from a sensor has to follow that sensor.

    The provider knows nothing about it, so without this the section would
    render once and then wait for midnight.
    """
    hass.states.async_set("sensor.bins", "General Waste in 6 days")
    found = restyle.template_entities(
        hass,
        {"section_template": "{{ states('sensor.bins') }}"},
    )
    assert found == {"sensor.bins"}


async def test_every_template_option_is_searched_for_entities(hass) -> None:
    """All four of them, not only the section-wide one."""
    found = restyle.template_entities(
        hass,
        {
            "item_template": "{{ states('sensor.one') }}",
            "item_detail_template": "{{ states('sensor.two') }}",
            "item_icon_template": "{{ states('sensor.three') }}",
            "section_template": "{{ states('sensor.four') }}",
        },
    )
    assert found == {"sensor.one", "sensor.two", "sensor.three", "sensor.four"}


async def test_a_template_reading_everything_tracks_nothing(hass) -> None:
    """Watching the whole machine is worse than waiting for the rollover."""
    assert (
        restyle.template_entities(
            hass, {"section_template": "{{ states | map(attribute='state') | list }}"}
        )
        == set()
    )


async def test_templates_and_providers_are_tracked_together(hass) -> None:
    """A section depends on both halves, so both are watched."""
    registry = ProviderRegistry()
    registry.register(WasteProvider(hass))
    entities = tracked_entities(
        hass,
        registry,
        [
            {
                "type": "waste",
                "entity": "calendar.bins",
                "section_template": "{{ states('sensor.bins') }}",
            }
        ],
    )
    assert entities == {"calendar.bins", "sensor.bins"}


async def test_a_template_is_tracked_even_when_the_provider_is_unknown(hass) -> None:
    """The templates are the card's, so a broken plugin does not lose them."""
    entities = tracked_entities(
        hass,
        ProviderRegistry(),
        [{"type": "nothing-like-it", "section_template": "{{ states('sensor.bins') }}"}],
    )
    assert entities == {"sensor.bins"}


async def test_an_item_template_is_read_without_rendering_it(hass) -> None:
    """It asks for `item`, which does not exist outside a real render.

    Rendering to find out cost an ERROR in the log for every such template on
    every subscribe, which is how this was found.
    """
    found = restyle.template_entities(
        hass,
        {
            "item_template": (
                "{{ item.label }} {{ item.data.templow | round }}{{ states('sensor.units') }}"
            )
        },
    )
    assert found == {"sensor.units"}


async def test_the_dotted_spelling_is_understood(hass) -> None:
    """`states.sensor.bins` names one entity as surely as states('...') does."""
    assert restyle.template_entities(hass, {"section_template": "{{ states.sensor.bins }}"}) == {
        "sensor.bins"
    }


async def test_state_attr_and_is_state_are_read_too(hass) -> None:
    found = restyle.template_entities(
        hass,
        {
            "item_template": "{{ state_attr('sensor.a', 'x') }}",
            "section_template": "{% if is_state('binary_sensor.b', 'on') %}yes{% endif %}",
        },
    )
    assert found == {"sensor.a", "binary_sensor.b"}


async def test_an_entity_id_built_at_render_time_tracks_nothing(hass) -> None:
    """It cannot be known from the text, and a wrong guess is worse than none."""
    assert (
        restyle.template_entities(
            hass, {"section_template": "{{ states('sensor.' ~ item.data.stream) }}"}
        )
        == set()
    )


async def test_a_template_that_will_not_parse_is_not_fatal(hass) -> None:
    """Whether it renders is the section's problem, reported there."""
    assert restyle.template_entities(hass, {"section_template": "{% for %}"}) == set()


async def test_a_template_naming_nothing_tracks_nothing(hass) -> None:
    assert restyle.template_entities(hass, {"item_template": "{{ item.label | upper }}"}) == set()
