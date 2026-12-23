"""Fixtures for testing."""

from collections.abc import AsyncGenerator
from copy import deepcopy
import logging
from traceback import format_exception

from aiohttp import ClientSession
from aiointercept import aiointercept
import pytest

from aiolyric.client import LyricClient

from . import (
    API_URL,
    RESPONSE_JSON_DEVICE,
    RESPONSE_JSON_GROUP,
    RESPONSE_JSON_LOCATION,
    load_fixture,
)

ACCESS_TOKEN = "secret-token"


class TokenClient(LyricClient):
    """A client that always has the same token."""

    async def async_get_access_token(self) -> str:
        """Return the access token."""
        return ACCESS_TOKEN


def assert_no_secrets(error: BaseException, *secrets: str) -> None:
    """Check the token and other secrets are nowhere in an error.

    An error raised from another, or while handling it, shows that one as well.
    """
    assert error.__cause__ is None
    assert error.__context__ is None
    for text in (
        str(error),
        repr(error),
        repr(vars(error)),
        "".join(format_exception(error)),
    ):
        for secret in (ACCESS_TOKEN, *secrets):
            assert secret not in text


@pytest.fixture
async def mock_api(
    caplog: pytest.LogCaptureFixture,
) -> AsyncGenerator[aiointercept]:
    """Answer Resideo's URLs from a local server.

    Each test adds the answers it needs. The test fails if a request had no
    answer, even when the library hides the error, or if an answer was never
    used. Give `repeat` a number: an answer with `repeat=True` is never used up.
    """
    async with aiointercept(mock_external_urls=True) as mocker:
        # aiointercept only logs unanswered requests to addresses it has been given,
        # so give it Resideo's, then drop the answer
        mocker.get(API_URL)
        mocker.handlers.clear()

        yield mocker

        unanswered = [
            record.getMessage()
            for when in ("setup", "call")
            for record in caplog.get_records(when)
            if record.name.startswith("aiointercept")
            and record.levelno >= logging.WARNING
        ]
        assert not unanswered, "a request had no answer"
        unused = [
            f"{method} {url}"
            for (url, method), answers in mocker.handlers.items()
            if answers
        ]
        assert not unused, "an answer was never used"


@pytest.fixture
async def lyric_client(mock_api: aiointercept) -> AsyncGenerator[LyricClient]:
    """Return a LyricClient that talks to the local server."""
    async with ClientSession() as session:
        yield TokenClient(session)


@pytest.fixture
def device_fixture_response() -> dict:
    """Return a fixture response for a device."""
    return deepcopy(RESPONSE_JSON_DEVICE)


@pytest.fixture
def location_fixture_response() -> dict:
    """Return a fixture response for a location."""
    return deepcopy(RESPONSE_JSON_LOCATION)


@pytest.fixture
def locations_documented_response() -> list[dict]:
    """Return Honeywell's documented locations."""
    return load_fixture("locations.json")


@pytest.fixture
def priority_fixture_response() -> dict:
    """Return a fixture response for a priority."""
    return load_fixture("priority_t9_t10.json")


@pytest.fixture
def priority_classic_fixture_response() -> dict:
    """Return Honeywell's documented priority, in the classic schema."""
    return load_fixture("priority_t9_t10_classic.json")


@pytest.fixture
def group_fixture_response() -> dict:
    """Return a fixture response for the rooms in a group."""
    return deepcopy(RESPONSE_JSON_GROUP)
