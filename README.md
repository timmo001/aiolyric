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
- The `update_` methods send a change and don't update the stored device. Call
  `get_locations` again to see it.
- An answer other than 200 raises `LyricException`, or
  `LyricAuthenticationException` for a 401. The access token and client ID are
  kept out of both. Catch them by name: they derive from `BaseException`, so
  `except Exception` misses them.
- Timeouts and connection errors come through as `TimeoutError` and aiohttp's
  own errors.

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
