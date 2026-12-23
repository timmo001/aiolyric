"""Lyric device."""

from .base import LyricBaseClient, LyricBaseObject


class VacationHold(LyricBaseObject):
    """Vacation hold."""

    @property
    def enabled(self) -> bool:
        """Return if enabled."""
        return self.attributes.get("enabled", self.attributes.get("Enabled", False))


class CurrentSchedulePeriod(LyricBaseObject):
    """Current schedule period."""

    @property
    def day(self) -> str | None:
        """Return the day."""
        return self.attributes.get("day", self.attributes.get("Day", None))

    @property
    def period(self) -> str | None:
        """Return the period."""
        return self.attributes.get("period", self.attributes.get("Period", None))


class ScheduleCapabilities(LyricBaseObject):
    """Schedule capabilities."""

    @property
    def available_schedule_types(self) -> list[str]:
        """Return available schedule types."""
        return self.attributes.get("availableScheduleTypes", [])

    @property
    def schedulable_fan(self) -> bool:
        """Return if fan is schedulable."""
        return self.attributes.get("schedulableFan", False)


class ScheduleType(LyricBaseObject):
    """Schedule type."""

    @property
    def schedule_type(self) -> str | None:
        """Return the schedule type."""
        return self.attributes.get("scheduleType", None)

    @property
    def schedule_sub_type(self) -> str | None:
        """Return the schedule sub type."""
        return self.attributes.get(
            "scheduleSubType", self.attributes.get("scheduleSubtype", None)
        )


class SettingsHardwareSettings(LyricBaseObject):
    """Hardware settings."""

    @property
    def brightness(self) -> int | None:
        """Return the brightness."""
        return self.attributes.get("brightness", None)

    @property
    def max_brightness(self) -> int | None:
        """Return the max brightness."""
        return self.attributes.get("maxBrightness", None)


class SettingsTemperatureMode(LyricBaseObject):
    """Temperature mode."""

    @property
    def air(self) -> bool:
        """Return if air is enabled."""
        return self.attributes.get("air", True)


class SettingsSpecialMode(LyricBaseObject):
    """Special mode."""

    @property
    def auto_changeover_active(self) -> bool | None:
        """Return if auto changeover is active, or None if not supported."""
        return self.attributes.get("autoChangeoverActive", None)

    @property
    def emergency_heat_active(self) -> bool | None:
        """Return if emergency heat is active, or None if not supported."""
        return self.attributes.get("emergencyHeatActive", None)


class SettingsFanChangeableValues(LyricBaseObject):
    """Fan changeable values."""

    @property
    def mode(self) -> str | None:
        """Return the fan mode."""
        return self.attributes.get("mode", None)


class SettingsFan(LyricBaseObject):
    """Fan settings."""

    @property
    def allowed_modes(self) -> list[str]:
        """Return the allowed fan modes."""
        return self.attributes.get("allowedModes", [])

    @property
    def changeable_values(self) -> SettingsFanChangeableValues:
        """Return the fan changeable values."""
        return SettingsFanChangeableValues(self.attributes.get("changeableValues", {}))


class Settings(LyricBaseObject):
    """Settings."""

    @property
    def hardware_settings(self) -> SettingsHardwareSettings:
        """Return hardware settings."""
        return SettingsHardwareSettings(self.attributes.get("hardwareSettings", {}))

    @property
    def fan(self) -> SettingsFan:
        """Return fan settings."""
        return SettingsFan(self.attributes.get("fan", {}))

    @property
    def temperature_mode(self) -> SettingsTemperatureMode:
        """Return temperature mode."""
        return SettingsTemperatureMode(self.attributes.get("temperatureMode", {}))

    @property
    def special_mode(self) -> SettingsSpecialMode:
        """Return special mode."""
        return SettingsSpecialMode(self.attributes.get("specialMode", {}))

    @property
    def device_pairing_enabled(self) -> bool:
        """Return if device pairing is enabled."""
        return self.attributes.get("devicePairingEnabled", True)


class DeviceSettings(LyricBaseObject):
    """Device settings."""


class Service(LyricBaseObject):
    """Service."""

    @property
    def mode(self) -> str | None:
        """Return the mode."""
        return self.attributes.get("mode", None)


class ChangeableValues(LyricBaseObject):
    """Changeable values."""

    @property
    def mode(self) -> str | None:
        """Return the mode."""
        return self.attributes.get("mode", None)

    @property
    def auto_changeover_active(self) -> bool | None:
        """Return if auto changeover is active."""
        return self.attributes.get("autoChangeoverActive", None)

    @property
    def emergency_heat_active(self) -> bool | None:
        """Return the thermostat setpoint status."""
        return self.attributes.get("emergencyHeatActive", None)

    @property
    def heat_setpoint(self) -> float | None:
        """Return the heat setpoint."""
        return self.attributes.get("heatSetpoint", None)

    @property
    def cool_setpoint(self) -> float | None:
        """Return the cool setpoint."""
        return self.attributes.get("coolSetpoint", None)

    @property
    def thermostat_setpoint_status(self) -> str | None:
        """Return the thermostat setpoint status."""
        return self.attributes.get("thermostatSetpointStatus", None)

    @property
    def hold_until(self) -> str | None:
        """Return the hold until time."""
        return self.attributes.get("holdUntil", None)

    @property
    def next_period_time(self) -> str | None:
        """Return the next period time."""
        return self.attributes.get("nextPeriodTime", None)

    @property
    def heat_cool_mode(self) -> str | None:
        """Return the heat cool mode."""
        return self.attributes.get("heatCoolMode", None)

    @property
    def end_heat_setpoint(self) -> float | None:
        """Return the end heat setpoint."""
        return self.attributes.get("endHeatSetpoint", None)

    @property
    def end_cool_setpoint(self) -> float | None:
        """Return the end cool setpoint."""
        return self.attributes.get("endCoolSetpoint", None)


class OperationStatus(LyricBaseObject):
    """Operation status."""

    @property
    def mode(self) -> str | None:
        """Return the mode."""
        return self.attributes.get("mode", None)

    @property
    def fan_request(self) -> bool:
        """Return the fan request."""
        return self.attributes.get("fanRequest", False)

    @property
    def circulation_fan_request(self) -> bool:
        """Return the circulation fan request."""
        return self.attributes.get("circulationFanRequest", False)


class HeatAndCoolDemand(LyricBaseObject):
    """Heat and cool demand."""

    @property
    def current_stage(self) -> int | None:
        """Return the current equipment stage."""
        return self.attributes.get("CurrentStage", None)

    @property
    def demand(self) -> float | None:
        """Return the demand percentage."""
        return self.attributes.get("Demand", None)

    @property
    def mode(self) -> str | None:
        """Return the mode."""
        return self.attributes.get("Mode", None)

    @property
    def stages_on(self) -> list[bool]:
        """Return which equipment stages are on."""
        return self.attributes.get("StagesOn", [])

    @property
    def fan_request(self) -> bool:
        """Return the fan request."""
        return self.attributes.get("FanRequest", False)

    @property
    def circulation_fan_request(self) -> bool:
        """Return the circulation fan request."""
        return self.attributes.get("CirculationFanRequest", False)


class SmartAway(LyricBaseObject):
    """Smart away settings, used when nobody is home."""

    @property
    def active(self) -> bool:
        """Return if smart away is active."""
        return self.attributes.get("active", False)

    @property
    def time_of_day(self) -> str | None:
        """Return the time of day smart away ends."""
        return self.attributes.get("timeOfDay", None)

    @property
    def duration_in_hours(self) -> int | None:
        """Return the duration in hours."""
        return self.attributes.get("durationInHours", None)

    @property
    def duration_in_days(self) -> int | None:
        """Return the duration in days."""
        return self.attributes.get("durationInDays", None)

    @property
    def last_used_format(self) -> str | None:
        """Return the last used format."""
        return self.attributes.get("lastUsedFormat", None)

    @property
    def ends_in(self) -> str | None:
        """Return when smart away ends."""
        return self.attributes.get("endsIn", None)


class DeviceGroup(LyricBaseObject):
    """Group of rooms on a thermostat."""

    @property
    def id(self) -> int | None:
        """Return the group ID."""
        return self.attributes.get("id", None)

    @property
    def name(self) -> str | None:
        """Return the group name."""
        return self.attributes.get("name", None)

    @property
    def rooms(self) -> list[int]:
        """Return the IDs of the rooms in the group."""
        return self.attributes.get("rooms", [])


class LyricDevice(LyricBaseClient):
    """Lyric Device."""

    @property
    def location_id(self) -> int | None:
        """Return the location ID."""
        return self.attributes.get("locationID", None)

    @property
    def indoor_humidity(self) -> float | None:
        """Return the indoor humidity."""
        return self.attributes.get("indoorHumidity", None)

    @property
    def indoor_humidity_status(self) -> str | None:
        """Return the humidity sensor status."""
        return self.attributes.get("indoorHumidityStatus", None)

    @property
    def displayed_outdoor_humidity(self) -> float | None:
        """Return the displayed outdoor humidity."""
        return self.attributes.get("displayedOutdoorHumidity", None)

    @property
    def vacation_hold(self) -> VacationHold:
        """Return the vacation hold."""
        return VacationHold(self.attributes.get("vacationHold", {}))

    @property
    def current_schedule_period(self) -> CurrentSchedulePeriod:
        """Return the current schedule period."""
        return CurrentSchedulePeriod(self.attributes.get("currentSchedulePeriod", {}))

    @property
    def schedule_capabilities(self) -> ScheduleCapabilities:
        """Return the schedule capabilities."""
        return ScheduleCapabilities(self.attributes.get("scheduleCapabilities", {}))

    @property
    def schedule_type(self) -> ScheduleType:
        """Return the schedule type."""
        return ScheduleType(self.attributes.get("scheduleType", {}))

    @property
    def schedule_status(self) -> str | None:
        """Return the schedule status."""
        return self.attributes.get("scheduleStatus", None)

    @property
    def allowed_time_increments(self) -> int | None:
        """Return the allowed time increments."""
        return self.attributes.get("allowedTimeIncrements", None)

    @property
    def settings(self) -> Settings:
        """Return the settings."""
        return Settings(self.attributes.get("settings", {}))

    @property
    def device_class(self) -> str | None:
        """Return the device class."""
        return self.attributes.get("deviceClass", None)

    @property
    def device_type(self) -> str | None:
        """Return the device type."""
        return self.attributes.get("deviceType", None)

    @property
    def device_id(self) -> str | None:
        """Return the device ID."""
        return self.attributes.get("deviceID", None)

    @property
    def device_os_version(self) -> str | None:
        """Return the device OS/firmware version."""
        return self.attributes.get("deviceOsVersion", None)

    @property
    def firmware_version(self) -> str | None:
        """Return the firmware version. Honeywell documents it on a D6."""
        return self.attributes.get("firmwareVersion", None)

    @property
    def thermostat_version(self) -> str | None:
        """Return the thermostat version. Honeywell documents it on a Round."""
        return self.attributes.get("thermostatVersion", None)

    @property
    def user_defined_device_name(self) -> str | None:
        """Return the name the user gave the device."""
        return self.attributes.get("userDefinedDeviceName", None)

    @property
    def name(self) -> str | None:
        """Return the name."""
        return self.attributes.get("name", None)

    @property
    def is_alive(self) -> bool:
        """Return if the device is alive."""
        return self.attributes.get("isAlive", True)

    @property
    def is_upgrading(self) -> bool:
        """Return if the device is upgrading."""
        return self.attributes.get("isUpgrading", False)

    @property
    def is_provisioned(self) -> bool:
        """Return if the device is provisioned."""
        return self.attributes.get("isProvisioned", True)

    @property
    def mac_id(self) -> str | None:
        """Return the MAC ID."""
        return self.attributes.get("macID", None)

    @property
    def device_settings(self) -> DeviceSettings:
        """Return the device settings."""
        return DeviceSettings(self.attributes.get("deviceSettings", {}))

    @property
    def service(self) -> Service:
        """Return the service."""
        return Service(self.attributes.get("service", {}))

    @property
    def device_registration_date(self) -> str | None:
        """Return the device registration date."""
        return self.attributes.get("deviceRegistrationDate", None)

    @property
    def data_sync_status(self) -> str | None:
        """Return the data sync status."""
        return self.attributes.get("dataSyncStatus", None)

    @property
    def units(self) -> str | None:
        """Return the units."""
        return self.attributes.get("units", None)

    @property
    def indoor_temperature(self) -> float | None:
        """Return the indoor temperature."""
        return self.attributes.get("indoorTemperature", None)

    @property
    def outdoor_temperature(self) -> float | None:
        """Return the outdoor temperature."""
        return self.attributes.get("outdoorTemperature", None)

    @property
    def allowed_modes(self) -> list[str]:
        """Return the allowed modes."""
        return self.attributes.get("allowedModes", [])

    @property
    def deadband(self) -> float | None:
        """Return the deadband."""
        return self.attributes.get("deadband", None)

    @property
    def has_dual_setpoint_status(self) -> bool:
        """Return if the device has dual setpoint status."""
        return self.attributes.get("hasDualSetpointStatus", False)

    @property
    def min_heat_setpoint(self) -> float | None:
        """Return the minimum heat setpoint."""
        return self.attributes.get("minHeatSetpoint", None)

    @property
    def max_heat_setpoint(self) -> float | None:
        """Return the maximum heat setpoint."""
        return self.attributes.get("maxHeatSetpoint", None)

    @property
    def min_cool_setpoint(self) -> float | None:
        """Return the minimum cool setpoint."""
        return self.attributes.get("minCoolSetpoint", None)

    @property
    def max_cool_setpoint(self) -> float | None:
        """Return the maximum cool setpoint."""
        return self.attributes.get("maxCoolSetpoint", None)

    @property
    def changeable_values(self) -> ChangeableValues:
        """Return the changeable values."""
        return ChangeableValues(self.attributes.get("changeableValues", {}))

    @property
    def operation_status(self) -> OperationStatus:
        """Return the operation status."""
        return OperationStatus(self.attributes.get("operationStatus", {}))

    @property
    def heat_and_cool_demand(self) -> HeatAndCoolDemand:
        """Return the heat and cool demand."""
        return HeatAndCoolDemand(self.attributes.get("heatAndCoolDemand", {}))

    @property
    def smart_away(self) -> SmartAway | None:
        """Return the smart away settings, or None if not available."""
        smart_away = self.attributes.get("smartAway")
        return SmartAway(smart_away) if smart_away is not None else None

    @property
    def groups(self) -> list[DeviceGroup]:
        """Return the groups of rooms."""
        return [DeviceGroup(x) for x in self.attributes.get("groups", [])]

    @property
    def priority_type(self) -> str | None:
        """Return the room priority type."""
        return self.attributes.get("priorityType", None)

    @property
    def device_model(self) -> str | None:
        """Return the device model."""
        return self.attributes.get("deviceModel", None)

    @property
    def fan_mode(self) -> str | None:
        """Return the fan mode."""
        return self.attributes.get("fanMode", None)
