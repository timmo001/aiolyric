"""Test the Lyric client module."""

from collections.abc import Callable
from copy import copy, deepcopy
from pickle import dumps, loads
from typing import Any

from aiohttp import ClientSession
from aiointercept import aiointercept
import pytest

from aiolyric.client import LyricClient
from aiolyric.exceptions import (
    LyricAuthenticationException,
    LyricConnectionError,
    LyricException,
)

from . import API_URL
from .conftest import ACCESS_TOKEN, TokenClient, assert_no_secrets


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
        (201, LyricException),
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
        ({"body": '{"code": '}, None),
    ],
    ids=["json", "html", "broken"],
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
    assert error.status == status
    assert error.response == response
    assert error.code == (response and "GetPriorityFailed")
    assert error.reason is None
    assert str(error) == f"Honeywell answered with status {status}" + (
        " (GetPriorityFailed: Failed)" if response else ""
    )
    assert repr(error) == f"{exception.__name__}({error.args[0]!r})"
    assert_no_secrets(error, "secret-key")


async def test_exception_hides_secrets_wherever_they_are(
    mock_api: aiointercept,
    lyric_client: LyricClient,
) -> None:
    """Test a token and key the caller passes, or Honeywell repeats, stay out."""
    mock_api.get(
        f"{API_URL}/devices?apikey=secret%2Fkey&locationId=123456",
        status=400,
        payload={
            "code": "BadRequest",
            "message": f"Bearer {ACCESS_TOKEN} with secret/key",
            "links": ["/v2/devices?apikey=secret%2Fkey&locationId=123456"],
            f"{ACCESS_TOKEN} secret/key": [{"secret/key": 1}],
        },
    )

    with pytest.raises(LyricException) as exc_info:
        await lyric_client.get(
            f"{API_URL}/devices",
            params={"apikey": "secret/key", "locationId": "123456"},
            headers={"Authorization": "Bearer caller-token", "X-Token": "caller-token"},
        )

    error = exc_info.value
    assert error.args == (
        {
            "request": {
                "method": "GET",
                "url": f"{API_URL}/devices",
                "params": {"apikey": "REDACTED", "locationId": "123456"},
            },
            "response": {
                "code": "BadRequest",
                "message": "Bearer REDACTED with REDACTED",
                "links": ["/v2/devices?apikey=REDACTED&locationId=123456"],
                "REDACTED REDACTED": [{"REDACTED": 1}],
            },
            "status": 400,
        },
    )
    assert_no_secrets(error, "secret/key", "secret%2Fkey", "caller-token")


@pytest.mark.parametrize("key", ["e", "GET", "apikey", "1234567"])
@pytest.mark.parametrize(
    ("query", "params", "shown"),
    [
        ("?apikey={}", None, None),
        ("", {"apikey": "{}", "a": "b"}, {"apikey": "REDACTED", "a": "b"}),
        ("", [("apikey", "{}"), ("a", "b")], [["apikey", "REDACTED"], ["a", "b"]]),
        ("", "apikey={}&a=b", "apikey=REDACTED&a=b"),
    ],
    ids=["address", "dict", "pairs", "text"],
)
async def test_short_key_is_only_hidden_by_name(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    key: str,
    query: str,
    params: Any,
    shown: Any,
) -> None:
    """Test a short key is hidden, and leaves the words it's a part of alone."""
    answer = {
        "code": "GetPriorityFailed",
        "message": "GET the apikey= of 12345678",
        "apikey=": "e",
    }
    extra = "" if params is None else "&a=b"
    mock_api.get(f"{API_URL}/devices?apikey={key}{extra}", status=400, payload=answer)
    if isinstance(params, dict):
        params = {**params, "apikey": key}
    elif isinstance(params, list):
        params = [("apikey", key), *params[1:]]
    elif params is not None:
        params = params.format(key)

    with pytest.raises(LyricException) as exc_info:
        await lyric_client.get(f"{API_URL}/devices{query.format(key)}", params=params)

    assert exc_info.value.args == (
        {
            "request": {
                "method": "GET",
                "url": f"{API_URL}/devices" + ("?apikey=REDACTED" if query else ""),
                "params": shown,
            },
            "response": answer,
            "status": 400,
        },
    )


async def test_key_of_8_characters_is_hidden_in_text(
    mock_api: aiointercept,
    lyric_client: LyricClient,
) -> None:
    """Test the shortest key that's hidden wherever Honeywell repeats it."""
    url = f"{API_URL}/devices?apikey=12345678"
    mock_api.get(url, status=400, payload={"message": "Bad key 12345678"})

    with pytest.raises(LyricException) as exc_info:
        await lyric_client.get(url)

    assert exc_info.value.response == {"message": "Bad key REDACTED"}


async def test_names_in_the_request_are_kept(
    mock_api: aiointercept,
    lyric_client: LyricClient,
) -> None:
    """Test a key that's also a name in the request only hides the values."""
    mock_api.post(f"{API_URL}/devices?apikey=heatSetpoint", status=400, payload={})

    with pytest.raises(LyricException) as exc_info:
        await lyric_client.post(
            f"{API_URL}/devices?apikey=heatSetpoint",
            json={"heatSetpoint": 20, "mode": "heatSetpoint"},
        )

    assert exc_info.value.args[0]["request"] == {
        "method": "POST",
        "url": f"{API_URL}/devices?apikey=REDACTED",
        "json": {"heatSetpoint": 20, "mode": "REDACTED"},
    }


@pytest.mark.parametrize(
    ("response", "text"),
    [
        ({"code": "Odd"}, "Honeywell answered with status 429 (Odd)"),
        ({"message": "Slow down"}, "Honeywell answered with status 429 (Slow down)"),
        ({"code": 429, "message": ["no"]}, "Honeywell answered with status 429 (429)"),
        ({"code": "", "message": "No"}, "Honeywell answered with status 429 (No)"),
        ({"code": None, "message": ""}, "Honeywell answered with status 429"),
    ],
)
def test_exception_text(response: dict[str, Any], text: str) -> None:
    """Test the text has what Honeywell said, when it said something."""
    assert str(LyricException({"response": response, "status": 429})) == text


@pytest.mark.parametrize(
    "again",
    [copy, deepcopy, lambda error: loads(dumps(error))],  # noqa: S301
    ids=["copy", "deepcopy", "pickle"],
)
@pytest.mark.parametrize("reason", ["TimeoutError", None])
def test_exception_can_be_copied(
    again: Callable[[LyricException], LyricException], reason: str | None
) -> None:
    """Test a copied or pickled error says the same."""
    error = LyricConnectionError({"response": None, "status": None}, reason=reason)

    other = again(error)

    assert type(other) is LyricConnectionError
    assert other.args == error.args
    assert other.reason == reason
    assert str(other) == str(error)


@pytest.mark.parametrize("exception", [LyricException, LyricConnectionError])
@pytest.mark.parametrize(
    "args",
    [
        (),
        ("error",),
        ("one", 2),
        ({},),
        ({"response": None, "status": None},),
        ({"response": []},),
    ],
)
def test_exception_made_by_hand(exception: type[LyricException], args: tuple) -> None:
    """Test the attributes work on any error, as Home Assistant's tests make them."""
    error = exception(*args)

    assert isinstance(error, Exception)
    assert str(error) == str(Exception(*args))
    assert error.reason is None
    assert error.status is None
    assert error.code is None
    assert error.response is None


@pytest.mark.parametrize("change", [str.title, str.lower])
@pytest.mark.parametrize("method", ["get", "post", "put"])
async def test_headers(
    mock_api: aiointercept,
    lyric_client: LyricClient,
    method: str,
    change: Callable[[str], str],
) -> None:
    """Test the caller's headers are sent with the token, and aren't written to."""
    url = f"{API_URL}/devices?apikey=test"
    mock_api.add(url, method.upper(), payload={})
    headers = {
        change("Content-Type"): "text/plain",
        change("Authorization"): "Bearer caller-token",
    }
    before = headers.copy()

    await getattr(lyric_client, method)(url, headers=headers)

    request = mock_api.last_request
    assert request is not None
    assert request.headers.getall("Content-Type") == ["text/plain"]
    assert request.headers.getall("Authorization") == [f"Bearer {ACCESS_TOKEN}"]
    assert headers == before


async def test_answer_can_be_read(
    mock_api: aiointercept,
    lyric_client: LyricClient,
) -> None:
    """Test a request returns aiohttp's answer, for callers that read it themselves."""
    url = f"{API_URL}/devices?apikey=test"
    mock_api.get(url, payload={"deviceID": "LCC-00005E005310"})

    response = await lyric_client.get(url)

    assert response.status == 200
    assert await response.json() == {"deviceID": "LCC-00005E005310"}


async def test_status_with_a_session_that_raises(mock_api: aiointercept) -> None:
    """Test a 401 is an authentication error, even if the session raises its own."""
    url = f"{API_URL}/devices?apikey=secret-key"
    mock_api.get(url, status=401, payload={})

    async with ClientSession(raise_for_status=True) as session:
        with pytest.raises(LyricAuthenticationException) as exc_info:
            await TokenClient(session).get(url)

    assert exc_info.value.status == 401
    assert_no_secrets(exc_info.value, "secret-key")


async def test_client_needs_a_token_method() -> None:
    """Test a client that can't get a token can't be made."""
    async with ClientSession() as session:
        with pytest.raises(TypeError, match="async_get_access_token"):
            LyricClient(session)  # type: ignore[abstract]
