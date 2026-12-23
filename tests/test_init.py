"""Test the lyric module."""

import asyncio
from copy import deepcopy
from typing import Any

from aiointercept import aiointercept
import pytest

from aiolyric import Lyric
from aiolyric.client import LyricClient
from aiolyric.exceptions import LyricAuthenticationException, LyricException
from aiolyric.objects.device import LyricDevice
from aiolyric.objects.location import LyricLocation

from . import API_URL, RESPONSE_JSON_DEVICE, RESPONSE_JSON_LOCATION

THERMOSTATS_URL = f"{API_URL}/devices/thermostats"
THERMOSTAT_URL = f"{THERMOSTATS_URL}/LCC-00005E005310?apikey=test&locationId=123456"
FAN_URL = f"{THERMOSTATS_URL}/LCC-00005E005310/fan?apikey=test&locationId=123456"
PRIORITY_URL = (
    f"{THERMOSTATS_URL}/LCC-00005E005310/priority?apikey=test&locationId=123456"
)


async def last_sent_json(mock_api: aiointercept) -> Any:
    """Return the JSON body of the last request."""
    assert mock_api.last_request is not None
    return await mock_api.last_request.json()


def test_starts_empty(lyric_client: LyricClient) -> None:
    """Test everything can be read before the first request."""
    lyric = Lyric(lyric_client, "test")

    assert lyric.client_id == "test"
    assert lyric.devices == []
    assert lyric.devices_dict == {}
    assert lyric.locations == []
    assert lyric.locations_dict == {}
    assert lyric.priorities_dict == {}
    assert lyric.rooms_dict == {}
    assert lyric.groups_dict == {}


async def test_get_locations(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    locations_documented_response: list[dict],
) -> None:
    """Test locations are found by ID, and their devices by MAC address."""
    mock_api.get(
        f"{API_URL}/locations?apikey=test", payload=locations_documented_response
    )
    lyric = Lyric(lyric_client, "test")

    await lyric.get_locations()

    # The local server answers http as well, so the address alone doesn't show it
    assert mock_api.last_request is not None
    assert mock_api.last_request.headers["X-Aiointercept-Orig-Scheme"] == "https"
    assert [location.name for location in lyric.locations] == ["Home", "UK"]
    assert list(lyric.locations_dict) == [123451, 123452]
    home = lyric.locations_dict[123451]
    assert home is lyric.locations[0]
    assert home.devices_dict["00005E005303"].device_id == "LCC-00005E005303"
    # A Lyric Round's device ID isn't built from its MAC address
    assert home.devices_dict["00005E005307"].device_id == "TCC-2345678"
    assert lyric.locations_dict[123452].devices_dict["00005E005308"].name == "DHW"


@pytest.mark.parametrize("payload", [[], None], ids=["empty", "null"])
async def test_get_locations_clears(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    payload: list | None,
) -> None:
    """Test an answer without locations clears the ones from before."""
    url = f"{API_URL}/locations?apikey=test"
    mock_api.get(url, payload=[RESPONSE_JSON_LOCATION])
    mock_api.get(url, body="null" if payload is None else "[]")
    lyric = Lyric(lyric_client, "test")
    await lyric.get_locations()
    assert list(lyric.locations_dict) == [123456]

    await lyric.get_locations()

    assert lyric.locations == []
    assert lyric.locations_dict == {}


@pytest.mark.parametrize(
    ("status", "exception"),
    [(401, LyricAuthenticationException), (403, LyricException)],
)
async def test_get_locations_raises(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    status: int,
    exception: type[LyricException],
) -> None:
    """Test errors reach the caller, and only a 401 is an authentication error.

    Home Assistant refreshes the token, then asks to sign in again, on that one.
    """
    mock_api.get(f"{API_URL}/locations?apikey=test", status=status, payload={})
    lyric = Lyric(lyric_client, "test")

    with pytest.raises(LyricException) as exc_info:
        await lyric.get_locations()

    assert type(exc_info.value) is exception


async def test_get_devices(
    mock_api: aiointercept,
    lyric_client: LyricClient,
) -> None:
    """Test devices are found by MAC address, and an empty answer clears them."""
    url = f"{API_URL}/devices?apikey=test&locationId=123456"
    mock_api.get(url, payload=[RESPONSE_JSON_DEVICE])
    mock_api.get(url, payload=[])
    lyric = Lyric(lyric_client, "test")

    await lyric.get_devices(123456)
    assert lyric.devices[0].device_id == "LCC-00005E005310"
    assert lyric.devices_dict == {"00005E005310": lyric.devices[0]}

    await lyric.get_devices(123456)
    assert lyric.devices == []
    assert lyric.devices_dict == {}


async def test_get_thermostat_rooms(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    priority_fixture_response: dict,
    priority_classic_fixture_response: dict,
) -> None:
    """Test each thermostat's rooms are found by MAC address, then room ID.

    The two thermostats answer in Resideo's two schemas, and are asked side by
    side, as Home Assistant does.
    """
    mock_api.get(PRIORITY_URL, payload=priority_fixture_response)
    mock_api.get(
        f"{THERMOSTATS_URL}/LCC-00005E005303/priority?apikey=test&locationId=123451",
        payload=priority_classic_fixture_response,
    )
    lyric = Lyric(lyric_client, "test")

    await asyncio.gather(
        lyric.get_thermostat_rooms(123456, "LCC-00005E005310"),
        lyric.get_thermostat_rooms(123451, "LCC-00005E005303"),
    )

    assert {
        mac: priority.status for mac, priority in lyric.priorities_dict.items()
    } == {
        "00005E005310": "NoHold",
        "00005E005303": "TemporaryHold",
    }
    assert {
        mac: {room_id: (room.id, room.room_name) for room_id, room in rooms.items()}
        for mac, rooms in lyric.rooms_dict.items()
    } == {
        "00005E005310": {
            0: (0, "Hallway"),
            1: (1, "Office"),
            2: (2, "Master Bedroom"),
        },
        "00005E005303": {
            0: (0, "Living Room"),
            1: (1, "Guest Bedroom"),
            2: (2, "Master Bedroom"),
            3: (3, "Family Room"),
        },
    }


async def test_get_thermostat_rooms_forgets_a_removed_room(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    priority_fixture_response: dict,
) -> None:
    """Test a room that's gone from the answer is gone from the rooms."""
    mock_api.get(PRIORITY_URL, payload=priority_fixture_response)
    fewer_rooms = deepcopy(priority_fixture_response)
    fewer_rooms["priority"]["rooms"].pop()
    mock_api.get(PRIORITY_URL, payload=fewer_rooms)
    lyric = Lyric(lyric_client, "test")
    await lyric.get_thermostat_rooms(123456, "LCC-00005E005310")
    assert list(lyric.rooms_dict["00005E005310"]) == [0, 1, 2]

    await lyric.get_thermostat_rooms(123456, "LCC-00005E005310")

    assert list(lyric.rooms_dict["00005E005310"]) == [0, 1]


async def test_get_thermostat_rooms_raises(
    mock_api: aiointercept,
    lyric_client: LyricClient,
) -> None:
    """Test the error Home Assistant skips a thermostat without rooms on."""
    mock_api.get(
        PRIORITY_URL,
        status=400,
        payload={"code": "GetPriorityFailed", "message": "Failed"},
    )
    lyric = Lyric(lyric_client, "test")

    with pytest.raises(LyricException) as exc_info:
        await lyric.get_thermostat_rooms(123456, "LCC-00005E005310")

    error = exc_info.value.args[0]
    assert error["status"] == 400
    assert error["response"]["code"] == "GetPriorityFailed"
    assert lyric.rooms_dict == {}
    assert lyric.priorities_dict == {}


async def test_get_group_rooms(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    group_fixture_response: dict,
) -> None:
    """Test groups are found by device ID, then group ID, and add up."""
    for group_id in (0, 1):
        mock_api.get(
            f"{THERMOSTATS_URL}/LCC-00005E005310/group/{group_id}/rooms?apikey=test&locationId=123456",
            payload={**group_fixture_response, "groupId": group_id},
        )
    lyric = Lyric(lyric_client, "test")

    await lyric.get_group_rooms(123456, "LCC-00005E005310", 0)
    await lyric.get_group_rooms(123456, "LCC-00005E005310", 1)

    groups = lyric.groups_dict["LCC-00005E005310"]
    assert list(groups) == [0, 1]
    assert groups[0].rooms[0].name == "Hallway"


async def test_update_fan_payload(
    mock_api: aiointercept,
    lyric_client: LyricClient,
) -> None:
    """Test the fan update sends the mode, passed by name as Home Assistant does."""
    mock_api.post(FAN_URL, payload={})
    lyric = Lyric(lyric_client, "test")

    await lyric.update_fan(
        LyricLocation(lyric_client, RESPONSE_JSON_LOCATION),
        LyricDevice(lyric_client, RESPONSE_JSON_DEVICE),
        mode="Circulate",
    )

    assert await last_sent_json(mock_api) == {"mode": "Circulate"}


@pytest.mark.parametrize(
    ("changeable_values", "kwargs", "expected"),
    [
        pytest.param(
            {},
            {},
            {
                "mode": "Heat",
                "heatSetpoint": 15,
                "coolSetpoint": 28,
                "autoChangeoverActive": False,
                "thermostatSetpointStatus": "TemporaryHold",
            },
            id="defaults_from_device_and_no_hold_becomes_temporary",
        ),
        pytest.param(
            {},
            {"mode": "Cool", "heat_setpoint": 18, "cool_setpoint": 24},
            {
                "mode": "Cool",
                "heatSetpoint": 18,
                "coolSetpoint": 24,
                "autoChangeoverActive": False,
                "thermostatSetpointStatus": "TemporaryHold",
            },
            id="explicit_values_override_device",
        ),
        pytest.param(
            {"thermostatSetpointStatus": "PermanentHold"},
            {},
            {
                "mode": "Heat",
                "heatSetpoint": 15,
                "coolSetpoint": 28,
                "autoChangeoverActive": False,
                "thermostatSetpointStatus": "PermanentHold",
            },
            id="existing_hold_is_kept",
        ),
        pytest.param(
            {},
            {"thermostat_setpoint_status": "HoldUntil", "next_period_time": "22:00:00"},
            {
                "mode": "Heat",
                "heatSetpoint": 15,
                "coolSetpoint": 28,
                "autoChangeoverActive": False,
                "thermostatSetpointStatus": "HoldUntil",
                "nextPeriodTime": "22:00:00",
            },
            id="hold_until_sends_given_time",
        ),
        pytest.param(
            {},
            {"thermostat_setpoint_status": "HoldUntil"},
            {
                "mode": "Heat",
                "heatSetpoint": 15,
                "coolSetpoint": 28,
                "autoChangeoverActive": False,
                "thermostatSetpointStatus": "HoldUntil",
                "nextPeriodTime": "19:00:00",
            },
            id="hold_until_falls_back_to_device_time",
        ),
        pytest.param(
            {"autoChangeoverActive": None, "thermostatSetpointStatus": None},
            {},
            {"mode": "Heat", "heatSetpoint": 15, "coolSetpoint": 28},
            id="omits_values_the_device_does_not_report",
        ),
        # A Lyric Round reports no thermostatSetpointStatus
        pytest.param(
            {"thermostatSetpointStatus": None},
            {"auto_changeover_active": True},
            {
                "mode": "Heat",
                "heatSetpoint": 15,
                "coolSetpoint": 28,
                "autoChangeoverActive": True,
            },
            id="round_auto_changeover_on",
        ),
        pytest.param(
            {"autoChangeoverActive": True, "thermostatSetpointStatus": None},
            {"mode": "Cool", "auto_changeover_active": False},
            {
                "mode": "Cool",
                "heatSetpoint": 15,
                "coolSetpoint": 28,
                "autoChangeoverActive": False,
            },
            id="round_auto_changeover_off",
        ),
    ],
)
async def test_update_thermostat_payload(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    changeable_values: dict[str, Any],
    kwargs: dict[str, Any],
    expected: dict[str, Any],
) -> None:
    """Test the thermostat update sends the expected values.

    A changeable value of None is left out of the device, as Resideo does.
    """
    mock_api.post(THERMOSTAT_URL, payload={})
    device_json = deepcopy(RESPONSE_JSON_DEVICE)
    device_json["changeableValues"] = {
        key: value
        for key, value in (device_json["changeableValues"] | changeable_values).items()
        if value is not None
    }
    lyric = Lyric(lyric_client, "test")

    await lyric.update_thermostat(
        LyricLocation(lyric_client, RESPONSE_JSON_LOCATION),
        LyricDevice(lyric_client, device_json),
        **kwargs,
    )

    assert await last_sent_json(mock_api) == expected


@pytest.mark.parametrize(
    ("priority_type", "rooms", "expected"),
    [
        pytest.param(
            "PickARoom",
            [0, 1],
            {"currentPriority": {"priorityType": "PickARoom", "selectedRooms": [0, 1]}},
            id="with_rooms",
        ),
        pytest.param(
            "FollowMe",
            [],
            {"currentPriority": {"priorityType": "FollowMe", "selectedRooms": []}},
            id="with_an_empty_list",
        ),
        pytest.param(
            "PickARoom",
            None,
            {"currentPriority": {"priorityType": "PickARoom"}},
            id="without_rooms",
        ),
    ],
)
async def test_update_priority_payload(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    priority_type: str,
    rooms: list[int] | None,
    expected: dict[str, Any],
) -> None:
    """Test the priority update is a PUT and only sends rooms when given.

    Home Assistant passes both by name.
    """
    mock_api.put(PRIORITY_URL, payload={})
    lyric = Lyric(lyric_client, "test")

    await lyric.update_priority(
        LyricLocation(lyric_client, RESPONSE_JSON_LOCATION),
        LyricDevice(lyric_client, RESPONSE_JSON_DEVICE),
        priority_type=priority_type,
        rooms=rooms,
    )

    assert await last_sent_json(mock_api) == expected
