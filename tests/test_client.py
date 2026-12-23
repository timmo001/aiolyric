"""Test the Lyric client module."""

from traceback import format_exception
from typing import Any

from aiohttp import ClientSession
from aiointercept import aiointercept
import pytest

from aiolyric.client import LyricClient
from aiolyric.exceptions import LyricAuthenticationException, LyricException

from . import API_URL
from .conftest import ACCESS_TOKEN


@pytest.mark.parametrize("method", ["get", "post", "put"])
async def test_request_carries_the_token(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    method: str,
) -> None:
    """Test every kind of request sends the token and the JSON content type."""
    url = f"{API_URL}/devices?apikey=test"
    mock_api.add(url, method.upper(), payload={})

    await getattr(lyric_client, method)(url)

    request = mock_api.last_request
    assert request is not None
    assert request.method == method.upper()
    assert request.headers["Authorization"] == f"Bearer {ACCESS_TOKEN}"
    assert request.headers["Content-Type"] == "application/json"


async def test_token_is_asked_for_on_every_request(mock_api: aiointercept) -> None:
    """Test a refreshed token is used, as Home Assistant refreshes it in the getter."""
    tokens = iter(["first", "second"])

    class RefreshingClient(LyricClient):
        """A client with a new token each time."""

        async def async_get_access_token(self) -> str:
            """Return the next token."""
            return next(tokens)

    url = f"{API_URL}/devices?apikey=test"
    mock_api.get(url, payload={}, repeat=2)
    async with ClientSession() as session:
        client = RefreshingClient(session)
        await client.get(url)
        await client.get(url)

    assert [
        request.headers["Authorization"] for _, request in mock_api.ordered_requests
    ] == ["Bearer first", "Bearer second"]


@pytest.mark.parametrize(
    ("status", "exception"),
    [
        (400, LyricException),
        (401, LyricAuthenticationException),
        (403, LyricException),
        (500, LyricException),
    ],
)
@pytest.mark.parametrize(
    ("answer", "response"),
    [
        (
            {"payload": {"code": "GetPriorityFailed", "message": "Failed"}},
            {"code": "GetPriorityFailed", "message": "Failed"},
        ),
        ({"body": "<html></html>", "content_type": "text/html"}, None),
    ],
    ids=["json", "html"],
)
async def test_exception_without_secrets(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    status: int,
    exception: type[LyricException],
    answer: dict[str, Any],
    response: dict[str, Any] | None,
) -> None:
    """Test errors keep the shape Home Assistant reads, without the token or key."""
    url = f"{API_URL}/devices?apikey=secret-key&locationId=123456"
    mock_api.get(url, status=status, **answer)

    with pytest.raises(LyricException) as exc_info:
        await lyric_client.request("GET", url)

    error = exc_info.value
    assert type(error) is exception
    assert error.args == (
        {
            "request": {
                "method": "GET",
                "url": f"{API_URL}/devices?apikey=REDACTED&locationId=123456",
            },
            "response": response,
            "status": status,
        },
    )
    for text in (str(error), repr(error), "".join(format_exception(error))):
        assert ACCESS_TOKEN not in text
        assert "secret-key" not in text
