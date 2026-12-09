"""Which edition is shown: this year or last year, and that both follow the calendar by themselves."""

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.top2000.const import CHART_REFRESH_INTERVAL, EDITION_LAST_YEAR, EDITION_THIS_YEAR

from .common import LAST_YEAR, THIS_YEAR, entity_id, mock_nporadio2, setup_integration


def edition_shown(hass: HomeAssistant, entry) -> str:
    return hass.states.get(entity_id(hass, entry, "sensor", "edition")).state


async def test_this_year_is_shown_once_it_is_published(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR, THIS_YEAR))

    entry = await setup_integration(hass, edition=EDITION_THIS_YEAR)

    assert edition_shown(hass, entry) == str(THIS_YEAR)


async def test_this_year_shows_last_year_until_this_years_list_is_published(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR,))

    entry = await setup_integration(hass, edition=EDITION_THIS_YEAR)

    assert edition_shown(hass, entry) == str(LAST_YEAR)


async def test_last_year_is_shown_even_when_this_year_is_published(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR, THIS_YEAR))

    entry = await setup_integration(hass, edition=EDITION_LAST_YEAR)

    assert edition_shown(hass, entry) == str(LAST_YEAR)


async def test_last_year_stays_last_year_when_this_year_is_published_later(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR,))
    entry = await setup_integration(hass, edition=EDITION_LAST_YEAR)

    mock_nporadio2(aioclient_mock, published=(LAST_YEAR, THIS_YEAR))
    freezer.tick(CHART_REFRESH_INTERVAL + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert edition_shown(hass, entry) == str(LAST_YEAR)


async def test_an_entry_without_a_choice_follows_the_newest_edition(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR, THIS_YEAR))

    entry = await setup_integration(hass)  # made before there was a choice

    assert edition_shown(hass, entry) == str(THIS_YEAR)


async def test_last_year_moves_on_by_itself_when_the_year_changes(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(f"{THIS_YEAR}-12-31 12:00:00")
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR, THIS_YEAR))
    entry = await setup_integration(hass, edition=EDITION_LAST_YEAR)
    assert edition_shown(hass, entry) == str(LAST_YEAR)

    freezer.move_to(f"{THIS_YEAR + 1}-01-02 12:00:00")  # a new year: what was this year is now last year
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert edition_shown(hass, entry) == str(THIS_YEAR)


async def test_this_year_moves_on_by_itself_when_the_year_changes_and_the_list_is_published(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(f"{THIS_YEAR}-12-31 12:00:00")
    mock_nporadio2(aioclient_mock, published=(LAST_YEAR, THIS_YEAR, THIS_YEAR + 1))
    entry = await setup_integration(hass, edition=EDITION_THIS_YEAR)
    assert edition_shown(hass, entry) == str(THIS_YEAR)

    freezer.move_to(f"{THIS_YEAR + 1}-01-02 12:00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert edition_shown(hass, entry) == str(THIS_YEAR + 1)
