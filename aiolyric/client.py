"""Lyric client."""

from abc import ABC, abstractmethod
import asyncio
from collections.abc import Callable, Mapping
from contextlib import suppress
import logging
import re
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from aiohttp import ClientError, ClientResponse, ClientSession

from .const import REQUEST_TIMEOUT
from .exceptions import (
    LyricAuthenticationException,
    LyricConnectionError,
    LyricException,
)


class LyricClient(ABC):
    """Client to handle API calls."""

    logger = logging.getLogger(__name__)

    def __init__(
        self,
        session: ClientSession,
    ) -> None:
        """Initialize the client."""
        self._session = session

    @abstractmethod
    async def async_get_access_token(self) -> str:
        """Return a valid access token."""

    async def get(
        self,
        url: str,
        **kwargs: Any,
    ) -> ClientResponse:
        """Make a GET request."""
        return await self.request("GET", url, **kwargs)

    async def post(
        self,
        url: str,
        **kwargs: Any,
    ) -> ClientResponse:
        """Make a POST request."""
        return await self.request(
            "POST",
            url,
            **kwargs,
        )

    async def put(
        self,
        url: str,
        **kwargs: Any,
    ) -> ClientResponse:
        """Make a PUT request."""
        return await self.request(
            "PUT",
            url,
            **kwargs,
        )

    async def request(
        self,
        method: str,
        url: str,
        **kwargs: Any,
    ) -> ClientResponse:
        """Make a request, and return the answer when its status is 200.

        A GET has its whole answer by then. An update doesn't wait for the rest:
        Honeywell has accepted it. Errors from `async_get_access_token` come out
        as they are.
        """
        headers = {
            "Content-Type": "application/json",
            **dict(kwargs.pop("headers", None) or {}),
        }
        access_token = await self.async_get_access_token()
        headers["Authorization"] = f"Bearer {access_token}"

        # Raise outside the except blocks: aiohttp's errors have the API key in
        # them, and would show in the traceback as this one's context.
        failure: str | None = None
        response: ClientResponse | None = None
        body = None
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                response = await self._session.request(
                    method,
                    url,
                    headers=headers,
                    # The status is checked below, whatever the session does
                    **{**kwargs, "raise_for_status": False},
                )
                if response.status != 200:
                    with suppress(ClientError, ValueError):
                        body = await response.json()
                elif method.upper() == "GET":
                    await response.read()
        except (ClientError, TimeoutError) as err:
            failure = type(err).__name__

        # Honeywell's status counts, even if the rest of the answer never came
        if response is not None and response.status != 200:
            exception = (
                LyricAuthenticationException
                if response.status == 401
                else LyricException
            )
            raise exception(
                _error_details(method, url, kwargs, access_token, body, response.status)
            )
        if response is None or failure is not None:
            raise LyricConnectionError(
                _error_details(method, url, kwargs, access_token), reason=failure
            )
        return response


async def _get_json[T](client: LyricClient, url: str, read: Callable[[Any], T]) -> T:
    """Make a GET request, and return what `read` makes of the JSON.

    `read` raises a TypeError or an AttributeError for JSON of the wrong shape.
    """
    response = await client.get(url)

    body = None
    try:
        body = await response.json()
        LyricClient.logger.debug(body)
        return read(body)
    except ClientError, ValueError:
        reason = "Honeywell's answer isn't JSON"
    except AttributeError, TypeError:
        reason = "Honeywell's answer has the wrong shape"

    # Outside the except blocks, as in request
    access_token = response.request_info.headers.get("Authorization", "")
    raise LyricException(
        _error_details(
            "GET",
            url,
            {},
            access_token.removeprefix("Bearer "),
            body,
            response.status,
        ),
        reason=reason,
    )


def _error_details(
    method: str,
    url: str,
    kwargs: dict[str, Any],
    access_token: str,
    body: Any = None,
    status: int | None = None,
) -> dict[str, Any]:
    """Return what an error says, without the access token or the API key."""
    params = kwargs.get("params") or {}
    if isinstance(params, str):
        params = parse_qsl(params)
    elif isinstance(params, Mapping):
        params = params.items()
    keys = (
        str(value)
        for name, value in (*parse_qsl(urlsplit(str(url)).query), *params)
        if name == "apikey"
    )
    # Real ones are far longer, and a short one can be a part of any word
    secrets = [secret for secret in (str(access_token), *keys) if len(secret) >= 8]

    def redact(value: Any, names: bool = False) -> Any:
        if isinstance(value, str):
            for secret in secrets:
                value = value.replace(secret, "REDACTED")
            # The key can be percent-encoded in an address
            return re.sub(r"(?<=\bapikey=)[^&#\s]+", "REDACTED", value)
        if isinstance(value, Mapping):
            return {
                redact(name) if names else name: redact(item, names)
                for name, item in value.items()
            }
        if isinstance(value, list | tuple):
            return [redact(item, names) for item in value]
        return value

    request = {"method": method, **redact({"url": str(url), **kwargs})}
    shown = request.get("params")
    if isinstance(shown, dict) and "apikey" in shown:
        shown["apikey"] = "REDACTED"
    elif isinstance(shown, list):
        request["params"] = [
            [name, "REDACTED" if name == "apikey" else value] for name, value in shown
        ]

    return {
        "request": request,
        "response": redact(body, names=True) if isinstance(body, dict) else None,
        "status": status,
    }
