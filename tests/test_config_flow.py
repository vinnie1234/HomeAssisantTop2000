from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.top2000.const import (
    CONF_EDITION,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    EDITION_LAST_YEAR,
    EDITION_THIS_YEAR,
)

from .common import LAST_YEAR, THIS_YEAR, mock_nporadio2, setup_integration


async def test_integration_is_added_with_an_edition_and_a_refresh_interval(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock)

    form = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})

    assert form["type"] is FlowResultType.FORM
    assert form["step_id"] == "user"
    assert form["data_schema"]({})[CONF_SCAN_INTERVAL] == DEFAULT_SCAN_INTERVAL
    assert form["data_schema"]({})[CONF_EDITION] == EDITION_THIS_YEAR

    created = await hass.config_entries.flow.async_configure(
        form["flow_id"], {CONF_EDITION: EDITION_LAST_YEAR, CONF_SCAN_INTERVAL: 45}
    )
    await hass.async_block_till_done()

    assert created["type"] is FlowResultType.CREATE_ENTRY
    assert created["title"] == "Top 2000"
    assert created["data"] == {}
    assert created["options"] == {CONF_EDITION: EDITION_LAST_YEAR, CONF_SCAN_INTERVAL: 45}


async def test_integration_can_only_be_added_once(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock)
    await setup_integration(hass)

    second = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})

    assert second["type"] is FlowResultType.ABORT
    assert second["reason"] == "single_instance_allowed"


async def test_refresh_interval_can_be_changed_and_is_used(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock)
    entry = await setup_integration(hass, scan_interval=30)
    assert entry.runtime_data.now_playing.update_interval == timedelta(seconds=30)

    form = await hass.config_entries.options.async_init(entry.entry_id)
    assert form["type"] is FlowResultType.FORM
    assert form["data_schema"]({})[CONF_SCAN_INTERVAL] == 30  # starts at what is set now
    saved = await hass.config_entries.options.async_configure(
        form["flow_id"], {CONF_EDITION: EDITION_THIS_YEAR, CONF_SCAN_INTERVAL: 120}
    )
    await hass.async_block_till_done()

    assert saved["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_EDITION: EDITION_THIS_YEAR, CONF_SCAN_INTERVAL: 120}
    assert entry.runtime_data.now_playing.update_interval == timedelta(seconds=120)  # the entry was reloaded


async def test_an_entry_from_before_the_edition_choice_starts_at_this_year(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock)
    entry = await setup_integration(hass)  # its options have no edition

    form = await hass.config_entries.options.async_init(entry.entry_id)

    assert form["data_schema"]({})[CONF_EDITION] == EDITION_THIS_YEAR


async def test_the_edition_can_be_changed_to_last_year_and_is_used(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR, THIS_YEAR))
    entry = await setup_integration(hass, edition=EDITION_THIS_YEAR)
    assert entry.runtime_data.chart.data.year == THIS_YEAR

    form = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        form["flow_id"], {CONF_EDITION: EDITION_LAST_YEAR, CONF_SCAN_INTERVAL: 30}
    )
    await hass.async_block_till_done()

    assert entry.runtime_data.chart.data.year == LAST_YEAR  # the entry was reloaded
