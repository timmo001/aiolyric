"""Lyric location."""

from .base import LyricBaseClient, LyricBaseObject
from .device import LyricDevice


class LocationRoleMapping(LyricBaseObject):
    """Represents a location role mapping."""

    @property
    def location_id(self) -> int | None:
        """The ID of the location."""
        return self.attributes.get("locationID", None)

    @property
    def role(self) -> str | None:
        """The role of the location."""
        return self.attributes.get("role", None)

    @property
    def location_name(self) -> str | None:
        """The name of the location."""
        return self.attributes.get("locationName", None)

    @property
    def status(self) -> int | None:
        """The status of the location."""
        return self.attributes.get("status", None)


class User(LyricBaseObject):
    """Represents a user."""

    @property
    def user_id(self) -> int | None:
        """The ID of the user."""
        return self.attributes.get("userID", None)

    @property
    def username(self) -> str | None:
        """The username of the user."""
        return self.attributes.get("username", None)

    @property
    def first_name(self) -> str | None:
        """The first name of the user."""
        return self.attributes.get("firstname", None)

    @property
    def last_name(self) -> str | None:
        """The last name of the user."""
        return self.attributes.get("lastname", None)

    @property
    def created(self) -> int | None:
        """The creation date of the user."""
        return self.attributes.get("created", None)

    @property
    def deleted(self) -> int | None:
        """The deletion date of the user."""
        return self.attributes.get("deleted", None)

    @property
    def activated(self) -> bool:
        """Whether the user is activated."""
        return self.attributes.get("activated", True)

    @property
    def connected_home_account_exists(self) -> bool:
        """Whether a connected home account exists for the user."""
        return self.attributes.get("connectedHomeAccountExists", True)

    @property
    def location_role_mapping(self) -> list[LocationRoleMapping]:
        """The location role mappings of the user."""
        return [
            LocationRoleMapping(x)
            for x in self.attributes.get("locationRoleMapping", [])
        ]

    @property
    def is_opt_out(self) -> str | None:
        """Whether the user has opted out."""
        return self.attributes.get("isOptOut", None)

    @property
    def is_current_user(self) -> bool:
        """Whether the user is the current user."""
        return self.attributes.get("isCurrentUser", True)


class Time(LyricBaseObject):
    """Represents a time range."""

    @property
    def start(self) -> str | None:
        """The start time."""
        return self.attributes.get("start", None)

    @property
    def end(self) -> str | None:
        """The end time."""
        return self.attributes.get("end", None)


class Schedules(LyricBaseObject):
    """Represents a list of schedules."""

    @property
    def time(self) -> list[Time]:
        """The time ranges of the schedule."""
        return [Time(x) for x in self.attributes.get("time", [])]

    @property
    def days(self) -> list[str]:
        """The days of the schedule."""
        return self.attributes.get("days", [])


class ConfigurationFaceRecognition(LyricBaseObject):
    """Represents the face recognition configuration."""

    @property
    def enabled(self) -> bool:
        """Whether face recognition is enabled."""
        return self.attributes.get("enabled", False)

    @property
    def max_persons(self) -> int | None:
        """The maximum number of persons for face recognition."""
        return self.attributes.get("maxPersons", None)

    @property
    def max_etas(self) -> int | None:
        """The maximum number of ETAs for face recognition."""
        return self.attributes.get("maxEtas", None)

    @property
    def max_eta_persons(self) -> int | None:
        """The maximum number of ETA persons for face recognition."""
        return self.attributes.get("maxEtaPersons", None)

    @property
    def schedules(self) -> list[Schedules]:
        """The schedules for face recognition."""
        return [Schedules(x) for x in self.attributes.get("schedules", [])]


class Configuration(LyricBaseObject):
    """Represents the configuration of a location."""

    @property
    def face_recognition(self) -> ConfigurationFaceRecognition:
        """The face recognition configuration."""
        return ConfigurationFaceRecognition(self.attributes.get("faceRecognition", {}))


class GeoOccupancy(LyricBaseObject):
    """Represents how many users are inside or outside a geofence."""

    @property
    def within_fence(self) -> int | None:
        """The number of users within the geofence."""
        return self.attributes.get("withinFence", None)

    @property
    def outside_fence(self) -> int | None:
        """The number of users outside the geofence."""
        return self.attributes.get("outsideFence", None)


class GeoFence(LyricBaseObject):
    """Represents a geofence."""

    @property
    def enabled(self) -> bool:
        """Whether the geofence is enabled."""
        return self.attributes.get("geofenceEnabled", False)

    @property
    def geo_fence_id(self) -> int | None:
        """The ID of the geofence."""
        return self.attributes.get("geoFenceID", None)

    @property
    def latitude(self) -> float | None:
        """The latitude of the geofence."""
        return self.attributes.get("latitude", None)

    @property
    def longitude(self) -> float | None:
        """The longitude of the geofence."""
        return self.attributes.get("longitude", None)

    @property
    def radius(self) -> float | None:
        """The radius of the geofence."""
        return self.attributes.get("radius", None)

    @property
    def geo_occupancy(self) -> GeoOccupancy:
        """The occupancy of the geofence."""
        return GeoOccupancy(self.attributes.get("geoOccupancy", {}))


class LyricLocation(LyricBaseClient):
    """Represents a Lyric location."""

    @property
    def location_id(self) -> int | None:
        """The ID of the location."""
        return self.attributes.get("locationID", None)

    @property
    def name(self) -> str | None:
        """The name of the location."""
        return self.attributes.get("name", None)

    @property
    def street_address(self) -> str | None:
        """The street address of the location."""
        return self.attributes.get("streetAddress", None)

    @property
    def city(self) -> str | None:
        """The city of the location."""
        return self.attributes.get("city", None)

    @property
    def state(self) -> str | None:
        """The state of the location."""
        return self.attributes.get("state", None)

    @property
    def country(self) -> str | None:
        """The country of the location."""
        return self.attributes.get("country", None)

    @property
    def zipcode(self) -> str | None:
        """The zipcode of the location."""
        return self.attributes.get("zipcode", None)

    @property
    def devices(self) -> list[LyricDevice]:
        """The devices associated with the location."""
        devices = []
        for x in self.attributes.get("devices") or []:
            x["locationID"] = self.location_id
            devices.append(LyricDevice(self.client, x))
        return devices

    @property
    def devices_dict(self) -> dict[str | None, LyricDevice]:
        """A dictionary of devices associated with the location."""
        devices_dict: dict[str | None, LyricDevice] = {}
        for device in self.devices:
            devices_dict[device.mac_id] = device
        return devices_dict

    @property
    def users(self) -> list[User]:
        """The users associated with the location."""
        return [User(x) for x in self.attributes.get("users", [])]

    @property
    def time_zone(self) -> str | None:
        """The timezone of the location."""
        return self.attributes.get("timeZone", None)

    @property
    def time_zone_id(self) -> str | None:
        """The ID of the timezone of the location."""
        return self.attributes.get("timeZoneId", None)

    @property
    def iana_time_zone(self) -> str | None:
        """The IANA timezone of the location."""
        return self.attributes.get("ianaTimeZone", None)

    @property
    def daylight_saving_time_enabled(self) -> bool:
        """Whether daylight saving time is enabled for the location."""
        return self.attributes.get("daylightSavingTimeEnabled", True)

    @property
    def geo_fences(self) -> list[GeoFence]:
        """The geofences of the location."""
        return [GeoFence(x) for x in self.attributes.get("geoFences", [])]

    @property
    def geo_fence_enabled(self) -> bool:
        """Whether geofencing is enabled for the location."""
        return self.attributes.get("geoFenceEnabled", False)

    @property
    def predictive_air_enabled(self) -> bool:
        """Whether predictive air is enabled for the location."""
        return self.attributes.get("predictiveAIREnabled", False)

    @property
    def comfort_level(self) -> int | None:
        """The comfort level of the location."""
        return self.attributes.get("comfortLevel", None)

    @property
    def geo_fence_notification_enabled(self) -> bool:
        """Whether geofence notifications are enabled for the location."""
        return self.attributes.get("geoFenceNotificationEnabled", False)

    @property
    def geo_fence_notification_type_id(self) -> int | None:
        """The ID of the geofence notification type for the location."""
        return self.attributes.get("geoFenceNotificationTypeId", None)

    @property
    def configuration(self) -> Configuration:
        """The configuration of the location."""
        return Configuration(self.attributes.get("configuration", {}))
