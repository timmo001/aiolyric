"""Lyric client."""

from abc import abstractmethod
import asyncio
import logging
import re

from aiohttp import ClientError, ClientResponse, ClientSession

from .exceptions import LyricAuthenticationException, LyricException


class LyricClient:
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
        **kwargs,
    ) -> ClientResponse:
        """Make a GET request."""
        return await self.request("GET", url, **kwargs)

    async def post(
        self,
        url: str,
        **kwargs,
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
        **kwargs,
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
        **kwargs,
    ) -> ClientResponse:
        """Make a request."""
        if (headers := kwargs.get("headers")) is None:
            headers = {}

        access_token = await self.async_get_access_token()
        headers["Authorization"] = f"Bearer {access_token}"
        headers["Content-Type"] = "application/json"

        async with asyncio.timeout(20):
            response: ClientResponse = await self._session.request(
                method,
                url,
                headers=headers,
                **kwargs,
            )
        if response.status != 200:
            try:
                body = await response.json()
            except ClientError, ValueError:
                body = None

            # Raise outside the except block: aiohttp's error has the API key in
            # its text, and would show in the traceback as this one's context.
            exception = (
                LyricAuthenticationException
                if response.status == 401
                else LyricException
            )
            raise exception(
                {
                    "request": {
                        "method": method,
                        "url": re.sub(r"(?<=[?&]apikey=)[^&#]*", "REDACTED", url),
                        **kwargs,
                    },
                    "response": body,
                    "status": response.status,
                }
            )
        return response
