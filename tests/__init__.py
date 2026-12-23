"""Setup for tests."""

import json
from pathlib import Path
from typing import Any, Final

# Written out, not read from the library, so a wrong address there fails
API_URL: Final[str] = "https://api.honeywellhome.com/v2"


def load_fixture(name: str) -> Any:
    """Return the JSON in a file in tests/fixtures."""
    path = Path(__file__).parent / "fixtures" / name
    return json.loads(path.read_text(encoding="utf-8"))


RESPONSE_JSON_DEVICE: Final[dict] = {
    "locationID": 123456,
    "indoorHumidity": 51,
    "displayedOutdoorHumidity": 51,
    "vacationHold": {"Enabled": False},
    "currentSchedulePeriod": {"Day": "Monday", "Period": "P2"},
    "scheduleCapabilities": {
        "availableScheduleTypes": ["None", "Geofenced", "TimedEmea"],
        "schedulableFan": False,
    },
    "scheduleType": {"scheduleType": "Timed", "scheduleSubtype": "EMEA"},
    "scheduleStatus": "Resume",
    "allowedTimeIncrements": 10,
    "settings": {
        "hardwareSettings": {"brightness": 5, "maxBrightness": 5},
        "fan": {
            "allowedModes": ["On", "Auto", "Circulate"],
            "changeableValues": {"mode": "Auto"},
        },
        "temperatureMode": {"air": True},
        "specialMode": {"autoChangeoverActive": False, "emergencyHeatActive": False},
        "devicePairingEnabled": True,
    },
    "deviceClass": "Thermostat",
    "deviceType": "Thermostat",
    "deviceID": "LCC-00005E005310",
    "deviceOsVersion": "RCHT8610WF2006",
    "userDefinedDeviceName": "Hallway",
    "name": "Thermostat",
    "isAlive": True,
    "isUpgrading": False,
    "isProvisioned": True,
    "macID": "00005E005310",
    "deviceSettings": {},
    "service": {"mode": "Up"},
    "deviceRegistrationDate": "2019-01-01T19:32:20.4766667",
    "dataSyncStatus": "Initiated",
    "units": "Celsius",
    "indoorTemperature": 23.5,
    "outdoorTemperature": 16,
    "allowedModes": ["Heat", "Off"],
    "deadband": 0,
    "hasDualSetpointStatus": False,
    "minHeatSetpoint": 5,
    "maxHeatSetpoint": 35,
    "minCoolSetpoint": -18,
    "maxCoolSetpoint": -18,
    "changeableValues": {
        "mode": "Heat",
        "autoChangeoverActive": False,
        "emergencyHeatActive": False,
        "heatSetpoint": 15,
        "coolSetpoint": 28,
        "thermostatSetpointStatus": "NoHold",
        "holdUntil": "21:00:00",
        "nextPeriodTime": "19:00:00",
        "endHeatSetpoint": 62,
        "endCoolSetpoint": 85,
        "heatCoolMode": "Heat",
    },
    "operationStatus": {
        "mode": "EquipmentOff",
        "fanRequest": False,
        "circulationFanRequest": False,
    },
    "heatAndCoolDemand": {
        "CurrentStage": 1,
        "Demand": 33,
        "Mode": "Cool",
        "StagesOn": [True, False, False, False],
        "FanRequest": True,
        "CirculationFanRequest": False,
    },
    "deviceModel": "T5-T6",
    "fanMode": "Auto",
    "indoorHumidityStatus": "Measured",
    "smartAway": {
        "active": False,
        "timeOfDay": "00:00:00",
        "durationInHours": 0,
        "durationInDays": 0,
        "lastUsedFormat": "TimeOfDay",
        "endsIn": "2000-01-01T00:00:00-06:00",
    },
    "groups": [{"id": 0, "name": "default", "rooms": [0, 1]}],
    "priorityType": "PickARoom",
}

RESPONSE_JSON_LOCATION: Final[dict] = {
    "locationID": 123456,
    "name": "Home",
    "streetAddress": "1 Example Street",
    "city": "London",
    "state": "",
    "country": "GB",
    "zipcode": "AB12 3AB",
    "devices": [
        {
            "displayedOutdoorHumidity": 51,
            "vacationHold": {"Enabled": False},
            "currentSchedulePeriod": {"Day": "Monday", "Period": "P2"},
            "scheduleCapabilities": {
                "availableScheduleTypes": ["None", "Geofenced", "TimedEmea"],
                "schedulableFan": False,
            },
            "scheduleType": {"scheduleType": "Timed", "scheduleSubtype": "EMEA"},
            "scheduleStatus": "Resume",
            "allowedTimeIncrements": 10,
            "settings": {
                "hardwareSettings": {"brightness": 5, "maxBrightness": 5},
                "fan": {
                    "allowedModes": ["On", "Auto", "Circulate"],
                    "changeableValues": {"mode": "Auto"},
                },
                "temperatureMode": {"air": True},
                "specialMode": {},
                "devicePairingEnabled": True,
            },
            "deviceClass": "Thermostat",
            "deviceType": "Thermostat",
            "deviceID": "LCC-00005E005311",
            "deviceOsVersion": "RCHT8610WF2006",
            "userDefinedDeviceName": "Thermostat",
            "name": "Thermostat",
            "isAlive": True,
            "isUpgrading": False,
            "isProvisioned": True,
            "macID": "00005E005311",
            "deviceSettings": {},
            "service": {"mode": "Up"},
            "deviceRegistrationDate": "2019-04-04T19:32:20.4766667",
            "dataSyncStatus": "Initiated",
            "units": "Celsius",
            "indoorTemperature": 23,
            "outdoorTemperature": 16,
            "allowedModes": ["Heat", "Off"],
            "deadband": 0,
            "hasDualSetpointStatus": False,
            "minHeatSetpoint": 5,
            "maxHeatSetpoint": 35,
            "minCoolSetpoint": -18,
            "maxCoolSetpoint": -18,
            "changeableValues": {
                "mode": "Heat",
                "heatSetpoint": 15,
                "coolSetpoint": 28,
                "thermostatSetpointStatus": "NoHold",
                "nextPeriodTime": "19:00:00",
                "heatCoolMode": "Heat",
                "endHeatSetpoint": None,
                "endCoolSetpoint": None,
            },
            "operationStatus": {
                "mode": "EquipmentOff",
                "fanRequest": False,
                "circulationFanRequest": False,
            },
            "heatAndCoolDemand": {
                "CurrentStage": 1,
                "Demand": 33,
                "Mode": "Cool",
                "StagesOn": [True, False, False, False],
                "FanRequest": True,
                "CirculationFanRequest": False,
            },
            "deviceModel": "T5-T6",
        }
    ],
    "users": [
        {
            "userID": 123456,
            "username": "example@example.com",
            "firstname": "Tim",
            "lastname": "Drake",
            "created": 1554403500,
            "deleted": -62135596800,
            "activated": True,
            "connectedHomeAccountExists": True,
            "locationRoleMapping": [
                {
                    "locationID": 1234567,
                    "role": "Adult",
                    "locationName": "Home",
                    "status": 1,
                }
            ],
            "isOptOut": "False",
            "isCurrentUser": True,
        }
    ],
    "timeZoneId": "GMTStandardTime",
    "timeZone": "GMT Standard Time",
    "ianaTimeZone": "Europe/London",
    "daylightSavingTimeEnabled": True,
    "geoFences": [
        {
            "geofenceEnabled": True,
            "geoFenceID": 345678,
            "latitude": 51.5,
            "longitude": -0.12,
            "radius": 500,
            "geoOccupancy": {"withinFence": 0, "outsideFence": 1},
        }
    ],
    "geoFenceEnabled": False,
    "predictiveAIREnabled": False,
    "comfortLevel": 0,
    "geoFenceNotificationEnabled": False,
    "geoFenceNotificationTypeId": 13,
    "configuration": {
        "faceRecognition": {
            "enabled": False,
            "maxPersons": 10,
            "maxEtas": 2,
            "maxEtaPersons": 1,
            "schedules": [
                {
                    "time": [{"start": "00:00:00", "end": "23:59:59"}],
                    "days": [
                        "Sunday",
                        "Monday",
                        "Tuesday",
                        "Wednesday",
                        "Thursday",
                        "Friday",
                        "Saturday",
                    ],
                }
            ],
        }
    },
}

RESPONSE_JSON_GROUP: Final[dict] = {
    "deviceId": "LCC-00005E005310",
    "groupId": 0,
    "rooms": [
        {
            "id": 0,
            "name": "Hallway",
            "type": "LivingSpace",
            "avgTemperature": 72.766,
            "avgHumidity": 24,
            "accessories": [
                {
                    "accessoryId": 0,
                    "accessoryAttribute": {
                        "type": "IndoorAirSensor",
                        "connectionMethod": "RL",
                        "name": "Hallway",
                        "model": "4352",
                        "serialNumber": "",
                        "softwareRevision": "1.0.3.0",
                        "hardwareRevision": "48.49.45.65",
                    },
                    "accessoryValue": {
                        "coolSetpoint": 0,
                        "heatSetpoint": 0,
                        "indoorHumidity": 22,
                        "indoorTemperature": 72.969,
                        "motionDet": True,
                        "occupancyDet": False,
                        "excludeTemp": False,
                        "excludeMotion": False,
                        "pressure": 0,
                        "occupancySensitivity": "Medium",
                        "occupancyTimeout": 0,
                        "status": "Ok",
                        "batteryStatus": "Low",
                        "rssiAverage": -44,
                    },
                }
            ],
        }
    ],
}
