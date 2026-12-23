"""Lyric."""

import asyncio
from collections import defaultdict
import logging
from typing import Any

from aiohttp import ClientResponse

from .client import LyricClient, _get_json
from .const import BASE_URL
from .objects.device import LyricDevice
from .objects.group import LyricGroup
from .objects.location import LyricLocation
from .objects.priority import LyricPriority, LyricRoom


def _objects(json: Any) -> list[dict[str, Any]]:
    """Return a list of objects from an answer, where null means an empty one."""
    if json is None:
        return []
    if not isinstance(json, list) or not all(isinstance(item, dict) for item in json):
        raise TypeError("Not a list of objects")
    return json


def _write_changeable_values(device: LyricDevice, data: dict[str, Any]) -> None:
    """Write values into a device's JSON, keeping the ones that aren't given."""
    values = device.attributes.get("changeableValues") or {}
    values.update(data)
    device.attributes["changeableValues"] = values


class Lyric:
    """Handles authentication refresh tokens."""

    logger = logging.getLogger(__name__)

    def __init__(
        self,
        client: LyricClient,
        client_id: str,
    ) -> None:
        """Initialize the token manager class."""
        self._client = client
        self._client_id = client_id
        self._devices: list[LyricDevice] = []
        self._devices_dict: dict[str | None, LyricDevice] = {}
        self._locations: list[LyricLocation] = []
        self._locations_dict: dict[int | None, LyricLocation] = {}
        self._priorities_dict: dict[str, LyricPriority] = {}
        self._rooms_dict: dict[str, dict[int | None, LyricRoom]] = {}
        self._groups_dict: dict[str, dict[int, LyricGroup]] = {}
        self._thermostat_locks: defaultdict[str | None, asyncio.Lock] = defaultdict(
            asyncio.Lock
        )
        # How many changes were accepted, and each device's last with its number
        self._change_count = 0
        self._last_changes: dict[str, tuple[int, dict[str, Any]]] = {}

    @property
    def client_id(self) -> str:
        """Return the client id."""
        return self._client_id

    @property
    def devices(self) -> list[LyricDevice]:
        """Return the devices."""
        return self._devices

    @property
    def devices_dict(self) -> dict[str | None, LyricDevice]:
        """Return the devices dict."""
        return self._devices_dict

    @property
    def locations(self) -> list[LyricLocation]:
        """Return the locations."""
        return self._locations

    @property
    def locations_dict(self) -> dict[int | None, LyricLocation]:
        """Return the locations dict."""
        return self._locations_dict

    @property
    def priorities_dict(self) -> dict[str, LyricPriority]:
        """Return the priorities dict, keyed by device MAC address."""
        return self._priorities_dict

    @property
    def rooms_dict(self) -> dict[str, dict[int | None, LyricRoom]]:
        """Return the rooms dict, keyed by device MAC address then room ID."""
        return self._rooms_dict

    @property
    def groups_dict(self) -> dict[str, dict[int, LyricGroup]]:
        """Return the groups dict, keyed by device ID then group ID."""
        return self._groups_dict

    async def get_devices(
        self,
        location_id: int,
    ) -> None:
        """Get Devices."""

        def read(
            json: Any,
        ) -> tuple[list[LyricDevice], dict[str | None, LyricDevice]]:
            devices = [LyricDevice(self._client, device) for device in _objects(json)]
            return devices, {device.mac_id: device for device in devices}

        began = self._change_count
        devices, devices_dict = await _get_json(
            self._client,
            f"{BASE_URL}/devices?apikey={self.client_id}&locationId={location_id}",
            read,
        )
        self._write_changes_since(began, devices)
        self._devices, self._devices_dict = devices, devices_dict

    async def get_locations(self) -> None:
        """Get Locations."""

        def read(
            json: Any,
        ) -> tuple[list[LyricLocation], dict[int | None, LyricLocation]]:
            locations = [
                LyricLocation(self._client, location) for location in _objects(json)
            ]
            for location in locations:
                _objects(location.attributes.get("devices"))
            return locations, {location.location_id: location for location in locations}

        began = self._change_count
        locations, locations_dict = await _get_json(
            self._client,
            f"{BASE_URL}/locations?apikey={self.client_id}",
            read,
        )
        self._write_changes_since(
            began, [device for location in locations for device in location.devices]
        )
        self._locations, self._locations_dict = locations, locations_dict

    async def get_thermostat_rooms(
        self,
        location_id: int,
        device_id: str,
    ) -> None:
        """Get Priority, which contains accessory information."""

        def read(json: Any) -> tuple[str, LyricPriority, dict[int | None, LyricRoom]]:
            priority = LyricPriority(json)
            # Rooms contain motion, temp, and humidity averages for all accessories in a room
            rooms = [
                LyricRoom(room)
                for room in _objects(priority.current_priority.attributes.get("rooms"))
            ]
            # device id in the priority payload refers to the mac address of the device
            return priority.device_id, priority, {room.id: room for room in rooms}

        mac_id, priority, rooms = await _get_json(
            self._client,
            f"{BASE_URL}/devices/thermostats/{device_id}/priority?apikey={self.client_id}&locationId={location_id}",
            read,
        )
        self._priorities_dict[mac_id] = priority
        self._rooms_dict[mac_id] = rooms

    async def get_group_rooms(
        self,
        location_id: int,
        device_id: str,
        group_id: int,
    ) -> None:
        """Get the rooms in a group, with each room's accessories."""

        def read(json: Any) -> LyricGroup:
            group = LyricGroup(json)
            _objects(group.attributes.get("rooms"))
            return group

        group = await _get_json(
            self._client,
            f"{BASE_URL}/devices/thermostats/{device_id}/group/{group_id}/rooms?apikey={self.client_id}&locationId={location_id}",
            read,
        )
        self._groups_dict.setdefault(device_id, {})[group_id] = group

    async def update_thermostat(
        self,
        location: LyricLocation,
        device: LyricDevice,
        mode: str | None = None,
        heat_setpoint: float | None = None,
        cool_setpoint: float | None = None,
        auto_changeover_active: bool | None = None,
        thermostat_setpoint_status: str | None = None,
        next_period_time: str | None = None,
    ) -> ClientResponse:
        """Update Theremostat."""
        self.logger.debug("Update Thermostat")

        # Honeywell wants the mode and both setpoints every time, so a change fills
        # in what it wasn't given. Wait for the one before, or it would undo it.
        async with self._thermostat_locks[device.device_id]:
            data: dict[str, str | float | bool | None] = {}

            if mode is not None:
                data["mode"] = mode
            else:
                data["mode"] = device.changeable_values.mode

            if heat_setpoint is not None:
                data["heatSetpoint"] = heat_setpoint
            else:
                data["heatSetpoint"] = device.changeable_values.heat_setpoint
            if cool_setpoint is not None:
                data["coolSetpoint"] = cool_setpoint
            else:
                data["coolSetpoint"] = device.changeable_values.cool_setpoint

            # Only for TCC devices
            if auto_changeover_active is not None:
                data["autoChangeoverActive"] = auto_changeover_active
            elif device.changeable_values.auto_changeover_active is not None:
                data["autoChangeoverActive"] = (
                    device.changeable_values.auto_changeover_active
                )

            # Only for LCC devices
            if thermostat_setpoint_status is not None:
                data["thermostatSetpointStatus"] = thermostat_setpoint_status
            elif device.changeable_values.thermostat_setpoint_status is not None:
                if device.changeable_values.thermostat_setpoint_status == "NoHold":
                    data["thermostatSetpointStatus"] = "TemporaryHold"
                else:
                    data["thermostatSetpointStatus"] = (
                        device.changeable_values.thermostat_setpoint_status
                    )

            if data.get("thermostatSetpointStatus", "") == "HoldUntil":
                if next_period_time is not None:
                    data["nextPeriodTime"] = next_period_time
                else:
                    data["nextPeriodTime"] = device.changeable_values.next_period_time

            self.logger.debug(data)

            response = await self._client.post(
                f"{BASE_URL}/devices/thermostats/{device.device_id}?apikey={self._client_id}&locationId={location.location_id}",
                json=data,
            )
            self._store_changeable_values(device, data)
            return response

    def _store_changeable_values(
        self, device: LyricDevice, data: dict[str, str | float | bool | None]
    ) -> None:
        """Write what Honeywell accepted into a device, for the next change.

        A refresh can have replaced the stored answer since the caller took the
        device from it, so write it into the device stored now as well.
        """
        _write_changeable_values(device, data)
        if not device.device_id:
            return
        stored = [item for location in self._locations for item in location.devices]
        for item in (*stored, *self._devices):
            if item.device_id == device.device_id:
                _write_changeable_values(item, data)
        self._change_count += 1
        self._last_changes[device.device_id] = (self._change_count, data)

    def _write_changes_since(self, began: int, devices: list[LyricDevice]) -> None:
        """Write changes accepted since a read began into the devices it returned.

        The read may hold the values from before them. One that began after a
        change is newer than it, so it's left as it is.
        """
        for device_id, (number, data) in self._last_changes.items():
            if number > began:
                for device in devices:
                    if device.device_id == device_id:
                        _write_changeable_values(device, data)

    async def update_fan(
        self,
        location: LyricLocation,
        device: LyricDevice,
        mode: str,
    ) -> ClientResponse:
        """Update Fan."""
        self.logger.debug("Update Fan")

        data = {"mode": mode}

        self.logger.debug(data)

        return await self._client.post(
            f"{BASE_URL}/devices/thermostats/{device.device_id}/fan?apikey={self._client_id}&locationId={location.location_id}",
            json=data,
        )

    async def update_priority(
        self,
        location: LyricLocation,
        device: LyricDevice,
        priority_type: str,
        rooms: list[int] | None = None,
    ) -> ClientResponse:
        """Update Priority."""
        self.logger.debug("Update Priority")

        priority: dict[str, Any] = {
            "priorityType": priority_type,
        }

        if rooms is not None:
            priority["selectedRooms"] = rooms

        data = {"currentPriority": priority}

        self.logger.debug(data)

        return await self._client.put(
            f"{BASE_URL}/devices/thermostats/{device.device_id}/priority?apikey={self._client_id}&locationId={location.location_id}",
            json=data,
        )
