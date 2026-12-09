from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.top2000.const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN

from .common import mock_nporadio2, setup_integration


async def test_integration_is_added_with_a_refresh_interval(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock)

    form = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})

    assert form["type"] is FlowResultType.FORM
    assert form["step_id"] == "user"
    assert form["data_schema"]({})[CONF_SCAN_INTERVAL] == DEFAULT_SCAN_INTERVAL

    created = await hass.config_entries.flow.async_configure(form["flow_id"], {CONF_SCAN_INTERVAL: 45})
    await hass.async_block_till_done()

    assert created["type"] is FlowResultType.CREATE_ENTRY
    assert created["title"] == "Top 2000"
    assert created["data"] == {}
    assert created["options"] == {CONF_SCAN_INTERVAL: 45}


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
    saved = await hass.config_entries.options.async_configure(form["flow_id"], {CONF_SCAN_INTERVAL: 120})
    await hass.async_block_till_done()

    assert saved["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_SCAN_INTERVAL: 120}
    assert entry.runtime_data.now_playing.update_interval == timedelta(seconds=120)  # the entry was reloaded
