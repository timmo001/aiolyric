# aiolyric

An async Python client for Honeywell Lyric thermostats, through Resideo's
[Honeywell Home API](https://developer.honeywellhome.com). It's what
[Home Assistant's Honeywell Lyric integration](https://www.home-assistant.io/integrations/lyric/)
uses.

It reads your locations, thermostats and room sensors, and changes a
thermostat's mode, setpoints, hold, fan and room priority.

## Install

```bash
pip install aiolyric
```

It needs Python 3.14.2 or newer.

## Use

Create an app on the
[developer site](https://developer.honeywellhome.com) for a client ID, and sign
in with OAuth2 for an access token. aiolyric doesn't sign in or refresh tokens:
it asks your `LyricClient` for a valid one before every request.

```python
import asyncio

from aiohttp import ClientSession
from aiolyric import Lyric
from aiolyric.client import LyricClient

CLIENT_ID = "your-client-id"
ACCESS_TOKEN = "your-access-token"


class Client(LyricClient):
    async def async_get_access_token(self) -> str:
        return ACCESS_TOKEN


async def main() -> None:
    async with ClientSession() as session:
        lyric = Lyric(Client(session), CLIENT_ID)
        await lyric.get_locations()

        for location in lyric.locations:
            for device in location.devices:
                print(location.name, device.name, device.indoor_temperature)


asyncio.run(main())
```

## What to expect

- The `get_` methods return nothing. They store what they read on `Lyric`, such
  as in `locations` and `rooms_dict`.
- The `update_` methods send a change. `update_thermostat` also writes what it sent
  into the device once Honeywell has accepted it. The others don't update what's
  stored: read it again to see the change.
- Honeywell wants the mode and both setpoints with every thermostat change, so
  `update_thermostat` fills in what you leave out from the device. Changes to one
  thermostat wait for each other, so the next one builds on the last. Send them
  all through the same `Lyric`.
- A read that began before a change was accepted keeps what the change sent. One
  that began after it is stored as it is, so a change made on the thermostat
  itself shows at the next read.
- Anything that goes wrong between aiolyric and Honeywell raises
  `LyricException`: an answer other than 200, or one that isn't the JSON it
  should be. The access token and client ID are kept out of it.
- Two kinds have their own class, both a `LyricException` too:
  `LyricAuthenticationException` for a 401, and `LyricConnectionError` for a
  timeout or a lost connection. Honeywell has 20 seconds to answer, and to send
  everything when you read.
- A change Honeywell accepts with a 200 has worked, even if the rest of its
  answer never comes. The `update_` methods don't wait for it.
- Errors your own `async_get_access_token` raises come out as they are.

```python
from aiolyric.exceptions import LyricConnectionError, LyricException

try:
    await lyric.get_locations()
except LyricConnectionError:
    print("Couldn't reach Honeywell")
except LyricException as err:
    print(err)  # Honeywell answered with status 400 (GetPriorityFailed: ...)
```

`status` is the HTTP status, `response` the JSON object Honeywell answered with
and `code` the code in it. `reason` says what went wrong when the status
doesn't: the kind of connection error, or what's wrong with a 200. Each is `None`
when there isn't one.

## Releases

aiolyric is released to PyPI with each
[GitHub release](https://github.com/timmo001/aiolyric/releases), using the
release tag as the version.

## Attributions / Contributions

- [@bramkragten](https://github.com/bramkragten) for the original
  implementation. Referenced his
  [package](https://github.com/bramkragten/python-lyric) quite a bit whilst
  writing this one.
- [@ludeeus](https://github.com/ludeeus) for his generator class. Made reading
  json into objects super simple. :tada:
- [Everyone else](https://github.com/timmo001/aiolyric/graphs/contributors).
  Thanks for the help!
