"""Test Ambient PWS sensors."""

from collections.abc import Callable
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from pytest_homeassistant.common import MockConfigEntry

from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.util.json import JsonArrayType

ENTITY_ID = "sensor.home_inside_temperature"


async def test_sensor_unavailable_when_key_missing(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    data_devices: JsonArrayType,
) -> None:
    """Test a sensor becomes unavailable when its key is missing from new data."""
    websocket = MagicMock(connect=AsyncMock(), disconnect=AsyncMock())
    with patch(
        "homeassistant.components.ambient_station.Websocket", return_value=websocket
    ):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    on_subscribed: Callable[[dict[str, Any]], None] = (
        websocket.on_subscribed.call_args.args[0]
    )
    on_data: Callable[[dict[str, Any]], None] = websocket.on_data.call_args.args[0]

    on_subscribed({"devices": data_devices})
    await hass.async_block_till_done()
    assert (state := hass.states.get(ENTITY_ID))
    assert state.state == "20.5"

    station = data_devices[0]
    last_data = {
        key: value for key, value in station["lastData"].items() if key != "tempinf"
    }
    on_data({**last_data, "macAddress": station["macAddress"]})
    await hass.async_block_till_done()
    assert (state := hass.states.get(ENTITY_ID))
    assert state.state == STATE_UNAVAILABLE

    on_data({**last_data, "tempinf": 77.0, "macAddress": station["macAddress"]})
    await hass.async_block_till_done()
    assert (state := hass.states.get(ENTITY_ID))
    assert state.state == "25.0"
