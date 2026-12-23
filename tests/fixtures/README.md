# Fixtures

| File | Models | Source |
| --- | --- | --- |
| `locations.json` | D6, T9-T10, T5-T6 and Round thermostats, a security base station, a leak detector and a shutoff valve | Honeywell's example for [Get all Locations](https://developer.honeywellhome.com/lyric/apis/get/locations) |
| `priority_t9_t10_classic.json` | T9-T10 | Honeywell's example for [Get Room Priority](https://developer.honeywellhome.com/lyric/apis/get/devices/thermostats/%7BdeviceId%7D/priority) |
| `priority_t9_t10.json` | T9-T10 | [timmo001/aiolyric#165](https://github.com/timmo001/aiolyric/pull/165): the older hand-written fixture with its key names corrected from a live answer. The values are not a live answer |

## What was replaced

Honeywell's examples are as published on 2026-12-23, except for these values:

- `locations.json`: `username`, `firstname`, `lastname`, `userID`, `locationID`,
  `zipcode`, `latitude`, `longitude`, `mac`, `macID`, `deviceMac`, `deviceID`,
  `deviceId`, `deviceInternalID`, `serialNumber`, `serial`, `homeId`,
  `geoFenceID`, `transactionId` and the `name` in `wifiInfo`
- `priority_t9_t10_classic.json`: `deviceId`
- `priority_t9_t10.json`: `deviceId`

The made-up values keep the type of the published ones, and their length and
letter case too, except that emails differ in length and MAC addresses in which
characters are letters. The same MAC address or ID is the same everywhere, in both
of Honeywell's files.

Every key, and every other value, is as published. Leave missing or oddly spelled
keys alone: they are what the tests check.

## Adding one

Name it after the model, add it to the table, and replace the same kinds of value.
Use `example.com` for emails and `00005E005300` to `00005E0053FF` for MAC addresses.
