"""Test the lyric module."""

import asyncio
from collections.abc import AsyncGenerator, Awaitable, Callable
from copy import deepcopy
from functools import partial
from typing import Any

from aiohttp import ClientError, ClientSession
from aiointercept import CallbackResult, aiointercept
import pytest

from aiolyric import Lyric
from aiolyric.client import LyricClient
from aiolyric.const import REQUEST_TIMEOUT
from aiolyric.exceptions import (
    LyricAuthenticationException,
    LyricConnectionError,
    LyricException,
)
from aiolyric.objects.device import LyricDevice
from aiolyric.objects.location import LyricLocation

from . import API_URL, RESPONSE_JSON_DEVICE, RESPONSE_JSON_LOCATION
from .conftest import ACCESS_TOKEN, TokenClient, assert_no_secrets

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


READS: dict[str, tuple[Callable[[Lyric], Awaitable[Any]], str]] = {
    "locations": (lambda lyric: lyric.get_locations(), "/locations?apikey=KEY"),
    "devices": (
        lambda lyric: lyric.get_devices(123456),
        "/devices?apikey=KEY&locationId=123456",
    ),
    "rooms": (
        lambda lyric: lyric.get_thermostat_rooms(123456, "LCC-1"),
        "/devices/thermostats/LCC-1/priority?apikey=KEY&locationId=123456",
    ),
    "group": (
        lambda lyric: lyric.get_group_rooms(123456, "LCC-1", 0),
        "/devices/thermostats/LCC-1/group/0/rooms?apikey=KEY&locationId=123456",
    ),
}


@pytest.mark.parametrize(
    ("read", "answer", "response"),
    [
        *(
            pytest.param(read, answer, None, id=f"{read}-{name}")
            for read in READS
            for name, answer in {
                "html": {"body": "<html></html>", "content_type": "text/html"},
                "broken": {"body": '[{"locationID": 1'},
                "text": {"payload": "secret-key"},
            }.items()
        ),
        *(
            pytest.param(read, {"payload": payload}, response, id=f"{read}-{payload}")
            for read, payload, response in (
                ("locations", {}, {}),
                ("locations", {"code": "Odd"}, {"code": "Odd"}),
                ("locations", [1], None),
                ("locations", False, None),
                ("locations", [{"locationID": 1, "devices": {}}], None),
                ("devices", {"code": "Odd"}, {"code": "Odd"}),
                ("devices", [[]], None),
                ("rooms", [], None),
                ("rooms", {"priority": []}, {"priority": []}),
                (
                    "rooms",
                    {"code": "Odd", "priority": {"rooms": {}}},
                    {"code": "Odd", "priority": {"rooms": {}}},
                ),
                ("group", [], None),
                ("group", {"rooms": {}}, {"rooms": {}}),
                ("group", {"rooms": [1]}, {"rooms": [1]}),
                # Honeywell repeating what it was asked with
                (
                    "locations",
                    {"message": f"{ACCESS_TOKEN} secret-key"},
                    {"message": "REDACTED REDACTED"},
                ),
            )
        ),
        pytest.param("rooms", {"body": "null"}, None, id="rooms-null"),
        pytest.param("group", {"body": "null"}, None, id="group-null"),
    ],
)
async def test_unusable_answer(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    read: str,
    answer: dict[str, Any],
    response: dict[str, Any] | None,
) -> None:
    """Test a 200 that isn't the JSON it should be raises, and stores nothing."""
    call, path = READS[read]
    mock_api.get(API_URL + path.replace("KEY", "secret-key"), **answer)
    lyric = Lyric(lyric_client, "secret-key")

    with pytest.raises(LyricException) as exc_info:
        await call(lyric)

    error = exc_info.value
    assert type(error) is LyricException
    assert error.args == (
        {
            "request": {
                "method": "GET",
                "url": API_URL + path.replace("KEY", "REDACTED"),
            },
            "response": response,
            "status": 200,
        },
    )
    assert error.reason == (
        "Honeywell's answer isn't JSON"
        if answer.get("body", "null") != "null"
        else "Honeywell's answer has the wrong shape"
    )
    assert str(error) == error.reason
    assert error.status == 200
    assert error.response == response
    assert error.code == (response or {}).get("code")
    assert_no_secrets(error, "secret-key")
    assert lyric.locations == lyric.devices == []
    assert lyric.locations_dict == lyric.devices_dict == {}
    assert lyric.priorities_dict == lyric.rooms_dict == lyric.groups_dict == {}


async def test_null_lists_are_empty(
    mock_api: aiointercept,
    lyric_client: LyricClient,
) -> None:
    """Test null for the devices or rooms in an answer means there are none."""
    mock_api.get(
        f"{API_URL}/locations?apikey=KEY", payload=[{"locationID": 1, "devices": None}]
    )
    mock_api.get(
        API_URL + READS["rooms"][1],
        payload={"deviceId": "00005E005310", "priority": {"rooms": None}},
    )
    mock_api.get(API_URL + READS["group"][1], payload={"rooms": None})
    lyric = Lyric(lyric_client, "KEY")

    await lyric.get_locations()
    await lyric.get_thermostat_rooms(123456, "LCC-1")
    await lyric.get_group_rooms(123456, "LCC-1", 0)

    assert lyric.locations_dict[1].devices == []
    assert lyric.rooms_dict == {"00005E005310": {}}
    assert lyric.priorities_dict["00005E005310"].current_priority.rooms == []
    assert lyric.groups_dict["LCC-1"][0].rooms == []


UPDATES: dict[str, tuple[Callable[..., Awaitable[Any]], str]] = {
    "thermostat": (Lyric.update_thermostat, THERMOSTAT_URL),
    "fan": (partial(Lyric.update_fan, mode="Auto"), FAN_URL),
    "priority": (
        partial(Lyric.update_priority, priority_type="PickARoom"),
        PRIORITY_URL,
    ),
}


async def update(lyric: Lyric, client: LyricClient, name: str) -> Any:
    """Send one of the updates."""
    return await UPDATES[name][0](
        lyric,
        LyricLocation(client, deepcopy(RESPONSE_JSON_LOCATION)),
        LyricDevice(client, deepcopy(RESPONSE_JSON_DEVICE)),
    )


@pytest.mark.parametrize("name", UPDATES)
async def test_update_with_an_empty_answer(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    name: str,
) -> None:
    """Test an update doesn't need JSON back."""
    mock_api.add(
        UPDATES[name][1],
        "PUT" if name == "priority" else "POST",
        body="",
        content_type="text/plain",
    )

    response = await update(Lyric(lyric_client, "test"), lyric_client, name)

    assert response.status == 200
    assert await response.text() == ""


@pytest.fixture
async def broken_api(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> AsyncGenerator[str]:
    """Answer with half of what's needed: the parameter is what, and what follows.

    aiointercept can't stop in the middle of an answer.
    """
    start, then = request.param
    done = asyncio.Event()

    async def answer(
        reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        await reader.readuntil(b"\r\n\r\n")
        writer.write(start)
        await writer.drain()
        if then == "wait":
            await done.wait()
        writer.close()

    server = await asyncio.start_server(answer, "127.0.0.1", 0)
    url = f"http://127.0.0.1:{server.sockets[0].getsockname()[1]}/v2"
    monkeypatch.setattr("aiolyric.BASE_URL", url)
    if then == "refuse":
        server.close()
    yield url
    done.set()
    server.close()


def half_an_answer(status: int) -> bytes:
    """Return an answer that stops in the middle of its JSON."""
    return (
        f"HTTP/1.1 {status} Status\r\nContent-Type: application/json\r\n"
        "Content-Length: 100\r\n\r\n[{"
    ).encode()


@pytest.mark.parametrize(
    ("broken_api", "reason", "name"),
    [
        pytest.param((start, then), reason, name, id=f"{what}-{name}")
        for what, start, then, reason, names in (
            ("no answer", b"", "wait", "TimeoutError", [*READS, *UPDATES]),
            ("refused", b"", "refuse", "ClientConnectorError", [*READS, *UPDATES]),
            # An update has been accepted by then
            ("half, then nothing", half_an_answer(200), "wait", "TimeoutError", READS),
            (
                "half, then closed",
                half_an_answer(200),
                "close",
                "ClientPayloadError",
                READS,
            ),
        )
        for name in names
    ],
    indirect=["broken_api"],
)
async def test_connection_error(
    broken_api: str,
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    reason: str,
) -> None:
    """Test every method raises the same error when there's no whole answer."""
    if reason == "TimeoutError":
        monkeypatch.setattr("aiolyric.client.REQUEST_TIMEOUT", 0.05)

    async with ClientSession() as session:
        client = TokenClient(session)
        lyric = Lyric(client, "secret-key")
        call = READS[name][0](lyric) if name in READS else update(lyric, client, name)
        with pytest.raises(LyricException) as exc_info:
            await call

    error = exc_info.value
    assert type(error) is LyricConnectionError
    # Home Assistant refreshes the token on one of those
    assert not isinstance(error, LyricAuthenticationException)
    assert error.reason == reason
    assert str(error) == (
        f"Honeywell couldn't be reached or didn't answer in time ({reason})"
    )
    (details,) = error.args
    assert list(details) == ["request", "response", "status"]
    assert details["request"]["url"].startswith(broken_api)
    assert "apikey=REDACTED" in details["request"]["url"]
    assert details["response"] is None
    assert details["status"] is None
    assert error.status is None
    assert error.code is None
    assert error.response is None
    assert_no_secrets(error, "secret-key")


@pytest.mark.parametrize("name", UPDATES)
@pytest.mark.parametrize(
    "broken_api",
    [
        pytest.param((half_an_answer(200), "wait"), id="nothing"),
        pytest.param((half_an_answer(200), "close"), id="closed"),
    ],
    indirect=True,
)
@pytest.mark.usefixtures("broken_api")
async def test_accepted_update_with_half_an_answer(name: str) -> None:
    """Test an update Honeywell accepted neither fails nor waits for the rest."""
    async with ClientSession() as session:
        client = TokenClient(session)
        # Far less than the library's own limit
        async with asyncio.timeout(5):
            response = await update(Lyric(client, "test"), client, name)

        assert response.status == 200
        response.close()


@pytest.mark.parametrize("name", [*READS, *UPDATES])
@pytest.mark.parametrize(
    ("broken_api", "status", "exception"),
    [
        pytest.param(
            (half_an_answer(status), then), status, exception, id=f"{status}-{then}"
        )
        for status, exception in (
            (401, LyricAuthenticationException),
            (429, LyricException),
        )
        for then in ("wait", "close")
    ],
    indirect=["broken_api"],
)
@pytest.mark.usefixtures("broken_api")
async def test_status_with_half_an_answer(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    status: int,
    exception: type[LyricException],
) -> None:
    """Test the status counts, as Home Assistant asks to sign in again on a 401."""
    monkeypatch.setattr("aiolyric.client.REQUEST_TIMEOUT", 0.2)

    async with ClientSession() as session:
        client = TokenClient(session)
        lyric = Lyric(client, "secret-key")
        call = READS[name][0](lyric) if name in READS else update(lyric, client, name)
        with pytest.raises(LyricException) as exc_info:
            await call

    error = exc_info.value
    assert type(error) is exception
    assert error.status == status
    assert error.response is None
    assert error.reason is None
    assert str(error) == f"Honeywell answered with status {status}"
    assert_no_secrets(error, "secret-key")


async def test_client_with_only_get() -> None:
    """Test reading needs nothing but `get`, as in Home Assistant's tests."""

    class Response:
        """An answer with one location."""

        async def json(self) -> list[dict]:
            """Return the JSON."""
            return [{"locationID": 1}]

    class Client:
        """A client that isn't a LyricClient."""

        async def get(self, url: str) -> Response:
            """Return the answer."""
            return Response()

    lyric = Lyric(Client(), "test")  # type: ignore[arg-type]

    await lyric.get_locations()

    assert list(lyric.locations_dict) == [1]


def test_time_limit() -> None:
    """Test the limit is under the 60 seconds Home Assistant gives an update."""
    assert REQUEST_TIMEOUT == 20


@pytest.mark.parametrize("broken_api", [(half_an_answer(200), "wait")], indirect=True)
@pytest.mark.usefixtures("broken_api")
async def test_callers_own_timeout() -> None:
    """Test a time limit around aiolyric raises the caller's TimeoutError."""
    async with ClientSession() as session:
        lyric = Lyric(TokenClient(session), "test")
        with pytest.raises(TimeoutError):
            async with asyncio.timeout(0.05):
                await lyric.get_locations()


@pytest.mark.parametrize(
    "error", [TimeoutError("token"), ClientError("token"), KeyError("token")]
)
async def test_token_errors_come_out_as_they_are(error: Exception) -> None:
    """Test errors from getting a token, which Home Assistant reads the type of."""

    class FailingClient(LyricClient):
        """A client that can't get a token."""

        async def async_get_access_token(self) -> str:
            """Fail to get a token."""
            raise error

    async with ClientSession() as session:
        lyric = Lyric(FailingClient(session), "test")
        with pytest.raises(type(error)) as exc_info:
            await lyric.get_locations()

    assert exc_info.value is error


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


class Thermostat:
    """Honeywell's end of thermostat changes: what each sent, and when to answer."""

    def __init__(self, mock_api: aiointercept, url: str, changes: int = 1) -> None:
        """Expect a number of changes, and answer each at once."""
        self.sent: list[dict[str, Any]] = []
        self.arrived = asyncio.Event()
        self.answer = asyncio.Event()
        self.answer.set()
        self.first_status = 200
        mock_api.post(url, callback=self._answer, repeat=changes)

    async def _answer(self, url: Any, *, json: Any, **kwargs: Any) -> CallbackResult:
        self.sent.append(json)
        status = self.first_status if len(self.sent) == 1 else 200
        self.arrived.set()
        await self.answer.wait()
        return CallbackResult(status=status, payload={})


class Read:
    """Honeywell's end of a read of these devices, and when to answer."""

    def __init__(self, mock_api: aiointercept, kind: str, *devices: dict) -> None:
        """Expect one read of locations or devices, and answer it at once."""
        self.arrived = asyncio.Event()
        self.answer = asyncio.Event()
        self.answer.set()
        self._kind = kind
        self._payload: list[dict] = deepcopy(list(devices))
        url = f"{API_URL}/devices?apikey=test&locationId=123456"
        if kind == "locations":
            self._payload = [RESPONSE_JSON_LOCATION | {"devices": self._payload}]
            url = f"{API_URL}/locations?apikey=test"
        mock_api.get(url, callback=self._answer)

    async def _answer(self, url: Any, **kwargs: Any) -> CallbackResult:
        self.arrived.set()
        await self.answer.wait()
        return CallbackResult(payload=self._payload)

    async def run(self, lyric: Lyric) -> list[LyricDevice]:
        """Read, and return the devices stored."""
        if self._kind == "locations":
            await lyric.get_locations()
            return lyric.locations[0].devices
        await lyric.get_devices(123456)
        return lyric.devices


def sent(**changed: Any) -> dict[str, Any]:
    """Return what a change sends for the device in the fixture."""
    return {
        "mode": "Heat",
        "heatSetpoint": 15,
        "coolSetpoint": 28,
        "autoChangeoverActive": False,
        "thermostatSetpointStatus": "TemporaryHold",
    } | changed


@pytest.mark.parametrize("copies", [1, 2], ids=["one_device", "two_over_one_answer"])
async def test_changes_started_together(
    mock_api: aiointercept, lyric_client: LyricClient, copies: int
) -> None:
    """Test the second change builds on the first instead of undoing it.

    Home Assistant makes a new LyricDevice over the stored answer for each.
    """
    thermostat = Thermostat(mock_api, THERMOSTAT_URL, changes=2)
    lyric = Lyric(lyric_client, "test")
    location = LyricLocation(lyric_client, RESPONSE_JSON_LOCATION)
    device_json = deepcopy(RESPONSE_JSON_DEVICE)
    devices = [LyricDevice(lyric_client, device_json) for _ in range(copies)]

    await asyncio.gather(
        lyric.update_thermostat(location, devices[0], mode="Cool"),
        lyric.update_thermostat(location, devices[-1], cool_setpoint=24),
    )

    assert thermostat.sent == [sent(mode="Cool"), sent(mode="Cool", coolSetpoint=24)]


@pytest.mark.parametrize("read", ["locations", "devices"])
async def test_change_after_a_refresh_during_another(
    mock_api: aiointercept, lyric_client: LyricClient, read: str
) -> None:
    """Test a refresh from before the first change doesn't undo it."""
    thermostat = Thermostat(mock_api, THERMOSTAT_URL, changes=2)
    thermostat.answer.clear()
    lyric = Lyric(lyric_client, "test")
    location = LyricLocation(lyric_client, RESPONSE_JSON_LOCATION)
    other = RESPONSE_JSON_DEVICE | {"deviceID": "LCC-00005E005399", "macID": "other"}

    first = asyncio.create_task(
        lyric.update_thermostat(
            location,
            LyricDevice(lyric_client, deepcopy(RESPONSE_JSON_DEVICE)),
            mode="Cool",
        )
    )
    await thermostat.arrived.wait()
    devices = await Read(mock_api, read, RESPONSE_JSON_DEVICE, other).run(lyric)
    second = asyncio.create_task(
        lyric.update_thermostat(location, devices[0], cool_setpoint=24)
    )
    await asyncio.sleep(0)
    thermostat.answer.set()
    await asyncio.gather(first, second)

    assert thermostat.sent == [sent(mode="Cool"), sent(mode="Cool", coolSetpoint=24)]
    assert devices[1].changeable_values.mode == "Heat"
    assert devices[1].changeable_values.cool_setpoint == 28


@pytest.mark.parametrize("kind", ["locations", "devices"])
@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ([{"mode": "Cool"}], [sent(mode="Cool"), sent(mode="Cool", heatSetpoint=17)]),
        (
            [{"mode": "Cool", "cool_setpoint": 22}, {"mode": "Off"}],
            [
                sent(mode="Cool", coolSetpoint=22),
                sent(mode="Off", coolSetpoint=22),
                sent(mode="Off", coolSetpoint=22, heatSetpoint=17),
            ],
        ),
    ],
    ids=["one_change", "two_changes"],
)
async def test_changes_during_a_read(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    kind: str,
    changes: list[dict[str, Any]],
    expected: list[dict[str, Any]],
) -> None:
    """Test a read that began before a change doesn't undo it, and the last one counts.

    Another thermostat keeps what the read said.
    """
    thermostat = Thermostat(mock_api, THERMOSTAT_URL, changes=len(changes) + 1)
    other_id = "LCC-00005E005399"
    other = Thermostat(mock_api, THERMOSTAT_URL.replace("LCC-00005E005310", other_id))
    lyric = Lyric(lyric_client, "test")
    location = LyricLocation(lyric_client, RESPONSE_JSON_LOCATION)
    device = LyricDevice(lyric_client, deepcopy(RESPONSE_JSON_DEVICE))
    read = Read(
        mock_api,
        kind,
        RESPONSE_JSON_DEVICE,
        RESPONSE_JSON_DEVICE | {"deviceID": other_id},
    )
    read.answer.clear()

    reading = asyncio.create_task(read.run(lyric))
    await read.arrived.wait()
    for change in changes:
        await lyric.update_thermostat(location, device, **change)
    read.answer.set()
    devices = await reading
    await lyric.update_thermostat(location, devices[0], heat_setpoint=17)
    await lyric.update_thermostat(location, devices[1], heat_setpoint=17)

    assert thermostat.sent == expected
    assert other.sent == [sent(heatSetpoint=17)]


async def test_two_thermostats_changed_during_two_reads(
    mock_api: aiointercept, lyric_client: LyricClient
) -> None:
    """Test each read keeps the changes to both thermostats."""
    ids = ["LCC-00005E005310", "LCC-00005E005399"]
    thermostats = [
        Thermostat(mock_api, THERMOSTAT_URL.replace(ids[0], device_id), changes=2)
        for device_id in ids
    ]
    lyric = Lyric(lyric_client, "test")
    location = LyricLocation(lyric_client, RESPONSE_JSON_LOCATION)
    devices = [RESPONSE_JSON_DEVICE | {"deviceID": device_id} for device_id in ids]
    reads = [Read(mock_api, kind, *devices) for kind in ("locations", "devices")]
    for read in reads:
        read.answer.clear()

    reading = [asyncio.create_task(read.run(lyric)) for read in reads]
    for read in reads:
        await read.arrived.wait()
    for device in devices:
        await lyric.update_thermostat(
            location, LyricDevice(lyric_client, deepcopy(device)), mode="Cool"
        )
    for read, task in zip(reads, reading, strict=True):
        read.answer.set()
        await task
    # Each from another read, as a change is written into both
    for device in (lyric.locations[0].devices[0], lyric.devices[1]):
        await lyric.update_thermostat(location, device, heat_setpoint=17)

    for thermostat in thermostats:
        assert thermostat.sent == [
            sent(mode="Cool"),
            sent(mode="Cool", heatSetpoint=17),
        ]


@pytest.mark.parametrize("kind", ["locations", "devices"])
async def test_read_after_a_change_wins(
    mock_api: aiointercept, lyric_client: LyricClient, kind: str
) -> None:
    """Test a read that began after a change is taken as it is.

    Someone may have changed the thermostat itself since.
    """
    thermostat = Thermostat(mock_api, THERMOSTAT_URL, changes=2)
    lyric = Lyric(lyric_client, "test")
    location = LyricLocation(lyric_client, RESPONSE_JSON_LOCATION)
    device = LyricDevice(lyric_client, deepcopy(RESPONSE_JSON_DEVICE))
    on_the_wall = deepcopy(RESPONSE_JSON_DEVICE)
    on_the_wall["changeableValues"] |= {"mode": "Off", "coolSetpoint": 26}

    await lyric.update_thermostat(location, device, mode="Cool", cool_setpoint=24)
    devices = await Read(mock_api, kind, on_the_wall).run(lyric)
    await lyric.update_thermostat(location, devices[0], heat_setpoint=17)

    assert thermostat.sent == [
        sent(mode="Cool", coolSetpoint=24),
        sent(mode="Off", coolSetpoint=26, heatSetpoint=17),
    ]


@pytest.mark.parametrize("device_id", [None, ""])
async def test_change_to_a_device_without_an_id(
    mock_api: aiointercept, lyric_client: LyricClient, device_id: str | None
) -> None:
    """Test it's stored on that device, and never on another one without an ID."""
    url = THERMOSTAT_URL.replace("LCC-00005E005310", str(device_id))
    thermostat = Thermostat(mock_api, url, changes=4)
    lyric = Lyric(lyric_client, "test")
    location = LyricLocation(lyric_client, RESPONSE_JSON_LOCATION)
    without_id = RESPONSE_JSON_DEVICE | {"deviceID": device_id}
    device = LyricDevice(lyric_client, deepcopy(without_id))
    (before,) = await Read(mock_api, "locations", without_id).run(lyric)
    read = Read(mock_api, "devices", without_id)
    read.answer.clear()

    reading = asyncio.create_task(read.run(lyric))
    await read.arrived.wait()
    await lyric.update_thermostat(location, device, mode="Cool")
    read.answer.set()
    (during,) = await reading
    for item in (device, before, during):
        await lyric.update_thermostat(location, item, cool_setpoint=24)

    assert thermostat.sent == [
        sent(mode="Cool"),
        sent(mode="Cool", coolSetpoint=24),
        sent(coolSetpoint=24),
        sent(coolSetpoint=24),
    ]


@pytest.mark.parametrize("failure", ["error", "timeout", "cancelled"])
async def test_change_after_one_that_failed(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
) -> None:
    """Test the next change goes through, with the values from before the failure."""
    thermostat = Thermostat(mock_api, THERMOSTAT_URL, changes=2)
    thermostat.answer.clear()
    if failure == "error":
        thermostat.first_status = 500
    if failure == "timeout":
        monkeypatch.setattr("aiolyric.client.REQUEST_TIMEOUT", 0.2)
    lyric = Lyric(lyric_client, "test")
    location = LyricLocation(lyric_client, RESPONSE_JSON_LOCATION)
    device = LyricDevice(lyric_client, deepcopy(RESPONSE_JSON_DEVICE))
    before = deepcopy(device.attributes)

    first = asyncio.create_task(lyric.update_thermostat(location, device, mode="Cool"))
    second = asyncio.create_task(
        lyric.update_thermostat(location, device, cool_setpoint=24)
    )
    # Look at the device as soon as the first is over, before the second is
    after: list[dict[str, Any]] = []
    first.add_done_callback(lambda _: after.append(deepcopy(device.attributes)))
    await thermostat.arrived.wait()
    monkeypatch.undo()
    if failure == "error":
        thermostat.answer.set()
    if failure == "cancelled":
        first.cancel()
    with pytest.raises(
        asyncio.CancelledError if failure == "cancelled" else LyricException
    ):
        await first
    thermostat.answer.set()
    await second

    assert after == [before]
    assert thermostat.sent == [sent(mode="Cool"), sent(coolSetpoint=24)]


async def test_two_thermostats_at_once(
    mock_api: aiointercept, lyric_client: LyricClient
) -> None:
    """Test a change doesn't wait for one to another thermostat."""
    slow = Thermostat(mock_api, THERMOSTAT_URL)
    slow.answer.clear()
    url = THERMOSTAT_URL.replace("LCC-00005E005310", "LCC-00005E005399")
    other = Thermostat(mock_api, url)
    lyric = Lyric(lyric_client, "test")
    location = LyricLocation(lyric_client, RESPONSE_JSON_LOCATION)

    first = asyncio.create_task(
        lyric.update_thermostat(
            location,
            LyricDevice(lyric_client, deepcopy(RESPONSE_JSON_DEVICE)),
            mode="Cool",
        )
    )
    await slow.arrived.wait()
    async with asyncio.timeout(2):
        await lyric.update_thermostat(
            location,
            LyricDevice(
                lyric_client,
                deepcopy(RESPONSE_JSON_DEVICE) | {"deviceID": "LCC-00005E005399"},
            ),
            cool_setpoint=24,
        )
    assert not first.done()
    slow.answer.set()
    await first

    assert slow.sent == [sent(mode="Cool")]
    assert other.sent == [sent(coolSetpoint=24)]


async def test_accepted_change_is_stored(
    mock_api: aiointercept, lyric_client: LyricClient
) -> None:
    """Test the device has what was sent after a 200, and keeps everything else."""
    mock_api.post(THERMOSTAT_URL, payload={})
    device = LyricDevice(lyric_client, deepcopy(RESPONSE_JSON_DEVICE))
    expected = deepcopy(RESPONSE_JSON_DEVICE)
    expected["changeableValues"] |= {
        "mode": "Cool",
        "coolSetpoint": 24,
        "thermostatSetpointStatus": "HoldUntil",
        "nextPeriodTime": "22:00:00",
    }
    values = device.changeable_values

    await Lyric(lyric_client, "test").update_thermostat(
        LyricLocation(lyric_client, RESPONSE_JSON_LOCATION),
        device,
        mode="Cool",
        cool_setpoint=24,
        thermostat_setpoint_status="HoldUntil",
        next_period_time="22:00:00",
    )

    assert device.attributes == expected
    assert values.mode == "Cool"


@pytest.mark.parametrize("stored", [{}, {"changeableValues": None}])
async def test_accepted_change_is_stored_without_values(
    mock_api: aiointercept, lyric_client: LyricClient, stored: dict[str, Any]
) -> None:
    """Test a stored device that reported no values has what was sent after a 200."""
    mock_api.get(
        f"{API_URL}/devices?apikey=test&locationId=123456",
        payload=[{"deviceID": "LCC-00005E005310"} | stored],
    )
    mock_api.post(THERMOSTAT_URL, payload={})
    lyric = Lyric(lyric_client, "test")
    await lyric.get_devices(123456)

    await lyric.update_thermostat(
        LyricLocation(lyric_client, RESPONSE_JSON_LOCATION),
        LyricDevice(lyric_client, deepcopy(RESPONSE_JSON_DEVICE)),
        mode="Cool",
    )

    assert lyric.devices[0].attributes["changeableValues"] == sent(mode="Cool")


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
