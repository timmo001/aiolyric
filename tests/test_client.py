"""Test the lytic client module."""

from traceback import format_exception
from unittest.mock import patch

from aioresponses import aioresponses
import pytest

from aiolyric.client import LyricClient
from aiolyric.const import BASE_URL
from aiolyric.exceptions import LyricAuthenticationException, LyricException


@pytest.mark.asyncio
async def test_get(
    mock_aioresponse: aioresponses,
    lyric_client: LyricClient,
) -> None:
    """Test the get method."""
    mock_aioresponse.get(
        BASE_URL,
        payload={"test": "test"},
    )
    response = await lyric_client.get(BASE_URL)
    assert response.status == 200
    assert await response.json() == {"test": "test"}


@pytest.mark.asyncio
async def test_post(
    mock_aioresponse: aioresponses,
    lyric_client: LyricClient,
) -> None:
    """Test the post method."""
    mock_aioresponse.post(
        BASE_URL,
        payload={"test": "test"},
    )
    response = await lyric_client.post(BASE_URL)
    assert response.status == 200
    assert await response.json() == {"test": "test"}


@pytest.mark.asyncio
async def test_request(
    mock_aioresponse: aioresponses,
    lyric_client: LyricClient,
) -> None:
    """Test the request method."""
    mock_aioresponse.get(
        BASE_URL,
        payload={"test": "test"},
    )
    response = await lyric_client.request(
        "GET",
        BASE_URL,
    )
    assert response.status == 200
    assert await response.json() == {"test": "test"}

    mock_aioresponse.post(
        BASE_URL,
        payload={"test": "test"},
    )
    response = await lyric_client.request(
        "POST",
        BASE_URL,
    )
    assert response.status == 200
    assert await response.json() == {"test": "test"}


@pytest.mark.asyncio
async def test_authentication_exception(
    mock_aioresponse: aioresponses,
    lyric_client: LyricClient,
) -> None:
    """Test the request method with an authentication error."""
    mock_aioresponse.clear()
    mock_aioresponse.get(
        BASE_URL,
        status=401,
        payload={"test": "test"},
    )
    with pytest.raises(LyricAuthenticationException):
        await lyric_client.request(
            "GET",
            BASE_URL,
        )


@pytest.mark.asyncio
async def test_exception(
    mock_aioresponse: aioresponses,
    lyric_client: LyricClient,
) -> None:
    """Test the request method with an error."""
    mock_aioresponse.clear()
    mock_aioresponse.get(
        BASE_URL,
        status=500,
        payload={"test": "test"},
    )
    with pytest.raises(LyricException):
        await lyric_client.request(
            "GET",
            BASE_URL,
        )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "exception"),
    [
        (401, LyricAuthenticationException),
        (500, LyricException),
    ],
)
@pytest.mark.parametrize(
    ("answer", "response"),
    [
        ({"payload": {"code": "Server"}}, {"code": "Server"}),
        ({"body": "<html></html>", "content_type": "text/html"}, None),
    ],
    ids=["json", "html"],
)
async def test_exception_without_secrets(
    mock_aioresponse: aioresponses,
    lyric_client: LyricClient,
    status: int,
    exception: type[LyricException],
    answer: dict,
    response: dict | None,
) -> None:
    """Test errors keep their shape and leave out the token and API key."""
    url = f"{BASE_URL}/devices?apikey=secret-key&locationId=123456"
    mock_aioresponse.get(url, status=status, **answer)
    with (
        patch.object(
            lyric_client, "async_get_access_token", return_value="secret-token"
        ),
        pytest.raises(LyricException) as exc_info,
    ):
        await lyric_client.request("GET", url)

    error = exc_info.value
    assert type(error) is exception
    assert error.args == (
        {
            "request": {
                "method": "GET",
                "url": f"{BASE_URL}/devices?apikey=REDACTED&locationId=123456",
            },
            "response": response,
            "status": status,
        },
    )
    for text in (str(error), repr(error), "".join(format_exception(error))):
        assert "secret-token" not in text
        assert "secret-key" not in text
