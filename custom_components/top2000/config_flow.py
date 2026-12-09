from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import (
    CONF_EDITION,
    CONF_SCAN_INTERVAL,
    DEFAULT_EDITION,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    EDITION_LAST_YEAR,
    EDITION_THIS_YEAR,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)


def _settings_schema(scan_interval: int, edition: str) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_EDITION, default=edition): SelectSelector(
                SelectSelectorConfig(
                    options=[EDITION_THIS_YEAR, EDITION_LAST_YEAR],
                    mode=SelectSelectorMode.LIST,
                    translation_key=CONF_EDITION,
                )
            ),
            vol.Required(CONF_SCAN_INTERVAL, default=scan_interval): NumberSelector(
                NumberSelectorConfig(
                    min=MIN_SCAN_INTERVAL,
                    max=MAX_SCAN_INTERVAL,
                    step=1,
                    unit_of_measurement="s",
                    mode=NumberSelectorMode.BOX,
                )
            ),
        }
    )


def _options_from(user_input: dict) -> dict:
    return {CONF_EDITION: user_input[CONF_EDITION], CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL])}


class Top2000ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        if user_input is None:
            return self.async_show_form(
                step_id="user", data_schema=_settings_schema(DEFAULT_SCAN_INTERVAL, DEFAULT_EDITION)
            )
        return self.async_create_entry(title="Top 2000", data={}, options=_options_from(user_input))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> Top2000OptionsFlow:
        return Top2000OptionsFlow()


class Top2000OptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input: dict | None = None) -> FlowResult:
        if user_input is None:
            options = self.config_entry.options
            schema = _settings_schema(
                options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL), options.get(CONF_EDITION, DEFAULT_EDITION)
            )
            return self.async_show_form(step_id="init", data_schema=schema)
        return self.async_create_entry(data=_options_from(user_input))
