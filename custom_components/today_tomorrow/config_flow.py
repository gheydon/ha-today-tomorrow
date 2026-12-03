"""Setting the integration up.

There is nothing to ask. The card's configuration lives on the card, which is
where someone editing a dashboard expects to find it, so the entry exists only
to give the integration somewhere to be installed from and something to show
on the Devices & services page.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN

TITLE = "Today / Tomorrow"


class TodayTomorrowConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a single-instance setup."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Confirm, then finish.

        Single instance: a second entry would serve the same card from the
        same registry and only make the page harder to read.
        """
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if user_input is None:
            return self.async_show_form(step_id="user")

        return self.async_create_entry(title=TITLE, data={})
