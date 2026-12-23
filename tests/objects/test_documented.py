"""Test the objects against Honeywell's documented locations.

The expected values are written out rather than read back from the fixture, so a
key that's wrong in the library can't pass by being wrong in the test as well.
"""

from collections.abc import Iterator
from inspect import getmembers
from typing import Any, Union, get_args, get_origin

import pytest

from aiolyric.client import LyricClient
from aiolyric.objects.base import LyricBaseObject
from aiolyric.objects.device import LyricDevice
from aiolyric.objects.group import LyricGroup
from aiolyric.objects.location import LyricLocation
from aiolyric.objects.priority import LyricPriority


@pytest.fixture
def home(
    lyric_client: LyricClient, locations_documented_response: list[dict]
) -> LyricLocation:
    """Return the documented location in the US."""
    return LyricLocation(lyric_client, locations_documented_response[0])


@pytest.fixture
def devices(home: LyricLocation) -> dict[str, LyricDevice]:
    """Return its devices by name."""
    return {device.name: device for device in home.devices}


def test_location(home: LyricLocation) -> None:
    """Test the documented location."""
    assert home.location_id == 123451
    assert home.name == "Home"
    assert home.country == "US"
    assert home.zipcode == "00000"
    assert home.time_zone_id == "Central"
    assert home.geo_fence_enabled is True
    assert home.geo_fences[0].enabled is True
    assert home.geo_fences[0].geo_fence_id == 345678
    assert home.geo_fences[0].radius == 500
    assert home.geo_fences[0].geo_occupancy.outside_fence == 1


def test_t9_t10(devices: dict[str, LyricDevice]) -> None:
    """Test the documented T9/T10."""
    device = devices["Living Room"]
    assert device.device_model == "T9-T10"
    assert device.device_id == "LCC-00005E005303"
    assert device.mac_id == "00005E005303"
    assert device.is_alive is False
    assert device.units == "Fahrenheit"
    assert device.indoor_temperature == 73
    assert device.outdoor_temperature == 45.5
    assert device.indoor_humidity == 21
    assert device.indoor_humidity_status == "Measured"
    assert device.displayed_outdoor_humidity == 51
    assert device.current_schedule_period.day == "Wednesday"
    assert device.current_schedule_period.period == "Away"
    assert device.schedule_capabilities.schedulable_fan is True
    assert device.schedule_type.schedule_type == "Timed"
    assert device.schedule_type.schedule_sub_type == "NA"
    assert device.settings.fan.changeable_values.mode == "Auto"
    assert device.allowed_modes == ["Heat", "Off", "Cool", "Auto"]
    assert device.priority_type == "PickARoom"
    assert device.groups[0].id == 0
    assert device.groups[0].rooms == [0, 1, 2, 3]
    assert device.changeable_values.mode == "Heat"
    assert device.changeable_values.heat_setpoint == 62
    assert device.changeable_values.cool_setpoint == 85
    assert device.changeable_values.thermostat_setpoint_status == "NoHold"
    assert device.changeable_values.next_period_time == "18:00:00"
    assert device.smart_away is None


def test_t5_t6(devices: dict[str, LyricDevice]) -> None:
    """Test the documented T5."""
    device = devices["T5"]
    assert device.device_model == "T5-T6"
    assert device.is_alive is True
    assert device.schedule_status == "Pause"
    assert device.schedule_type.schedule_type == "None"
    assert device.settings.hardware_settings.brightness == 5
    assert device.settings.fan.changeable_values.mode == "On"
    assert device.settings.temperature_mode.air is False
    assert device.min_heat_setpoint == 50
    assert device.max_heat_setpoint == 90
    assert device.changeable_values.heat_setpoint == 68
    assert device.changeable_values.next_period_time is None
    assert device.groups == []


def test_round(devices: dict[str, LyricDevice]) -> None:
    """Test the documented Lyric Round, which has no hold status or schedule type."""
    device = devices["Round"]
    assert device.device_model == "Round"
    assert device.thermostat_version == "02.02.20.00"
    assert device.firmware_version is None
    assert device.device_id == "TCC-2345678"
    assert device.mac_id == "00005E005307"
    assert device.is_provisioned is False
    assert device.min_cool_setpoint == 40
    assert device.max_cool_setpoint == 99
    assert device.settings.hardware_settings.max_brightness == 10
    assert device.settings.special_mode.auto_changeover_active is False
    assert device.settings.special_mode.emergency_heat_active is True
    assert device.schedule_type.schedule_type is None
    assert device.changeable_values.auto_changeover_active is False
    assert device.changeable_values.emergency_heat_active is True
    assert device.changeable_values.thermostat_setpoint_status is None
    assert device.operation_status.mode == "EquipmentOff"
    assert device.operation_status.fan_request is False
    assert device.smart_away is not None
    assert device.smart_away.last_used_format == "TimeOfDay"
    assert device.smart_away.ends_in == "2000-01-01T00:00:00-06:00"


def test_d6(devices: dict[str, LyricDevice]) -> None:
    """Test the documented D6, which is on vacation hold."""
    device = devices["D6"]
    assert device.device_model == "D6"
    assert device.firmware_version == "1.1.0.0"
    assert device.thermostat_version is None
    assert device.vacation_hold.enabled is True
    assert device.changeable_values.mode == "Off"
    assert device.changeable_values.heat_cool_mode == "Heat"
    assert device.changeable_values.end_heat_setpoint == 62
    assert device.changeable_values.end_cool_setpoint == 85


def test_pro(devices: dict[str, LyricDevice]) -> None:
    """Test the documented T5 Pro, which leaves out auto changeover.

    It has to read as None: False would be sent back to the thermostat.
    """
    device = devices["Pro"]
    assert device.device_model == "T5-T6"
    assert device.changeable_values.mode == "Cool"
    assert device.changeable_values.auto_changeover_active is None


def test_values_home_assistant_reads_on_every_device(
    lyric_client: LyricClient, locations_documented_response: list[dict]
) -> None:
    """Test a device that isn't a thermostat still reads as one with nothing set.

    Home Assistant reads these on every device while it sets up.
    """
    others = [
        device
        for location in locations_documented_response
        for device in LyricLocation(lyric_client, location).devices
        if device.device_class != "Thermostat"
    ]
    assert [device.device_class for device in others] == [
        "DeviceGateway",
        "LeakDetector",
        "ShutoffValve",
    ]
    for device in others:
        assert device.allowed_modes == []
        assert device.changeable_values.thermostat_setpoint_status is None
        assert device.changeable_values.auto_changeover_active is None
        assert "fan" not in device.settings.attributes
        assert device.settings.device_pairing_enabled is True


def fits(value: Any, kind: Any) -> bool:
    """Return if a value is what an annotation says, where a float can be an int."""
    args = get_args(kind)
    if get_origin(kind) is Union:
        return any(fits(value, arg) for arg in args)
    if get_origin(kind) is list:
        return type(value) is list and all(fits(item, args[0]) for item in value)
    if get_origin(kind) is dict:
        return type(value) is dict and all(
            fits(key, args[0]) and fits(item, args[1]) for key, item in value.items()
        )
    return type(value) is kind or (kind is float and type(value) is int)


def wrong_types(item: LyricBaseObject) -> Iterator[str]:
    """Yield each property under an object with a value its annotation rules out."""
    for name, prop in getmembers(
        type(item), lambda member: isinstance(member, property)
    ):
        value = getattr(item, name)
        kind = prop.fget.__annotations__["return"]
        if not fits(value, kind):
            yield f"{type(item).__name__}.{name} is {value!r}, not {kind}"
        for child in value if isinstance(value, list) else [value]:
            if isinstance(child, LyricBaseObject):
                yield from wrong_types(child)


def test_values_fit_their_types(
    lyric_client: LyricClient,
    locations_documented_response: list[dict],
    location_fixture_response: dict,
    device_fixture_response: dict,
    priority_classic_fixture_response: dict,
    priority_fixture_response: dict,
    group_fixture_response: dict,
) -> None:
    """Test every property gives what its annotation says, or mypy misleads callers.

    The hand-written location and device have values Honeywell's examples lack.
    """
    answers = [
        *(LyricLocation(lyric_client, item) for item in locations_documented_response),
        LyricLocation(lyric_client, location_fixture_response),
        LyricDevice(lyric_client, device_fixture_response),
        LyricPriority(priority_classic_fixture_response),
        LyricPriority(priority_fixture_response),
        LyricGroup(group_fixture_response),
    ]
    assert [wrong for answer in answers for wrong in wrong_types(answer)] == []


def test_values_the_fixtures_lack() -> None:
    """Test getters whose default is all that any fixture has."""
    device = LyricDevice(
        None,
        {
            "hasDualSetpointStatus": True,
            "isUpgrading": True,
            "operationStatus": {"fanRequest": True, "circulationFanRequest": True},
            "settings": {"devicePairingEnabled": False},
            "smartAway": {"active": True},
        },
    )
    assert device.has_dual_setpoint_status is True
    assert device.is_upgrading is True
    assert device.operation_status.fan_request is True
    assert device.operation_status.circulation_fan_request is True
    assert device.settings.device_pairing_enabled is False
    assert device.smart_away is not None
    assert device.smart_away.active is True
