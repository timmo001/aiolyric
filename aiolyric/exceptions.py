"""Lyric: Exceptions."""

from typing import Any


class LyricException(Exception):
    """Raise this when something is off.

    The first argument is a dict with the `request`, the `response` and the
    `status`, without the access token or the API key. `reason` says what went
    wrong when the status doesn't.
    """

    def __init__(self, *args: Any, reason: str | None = None) -> None:
        """Initialize the exception."""
        super().__init__(*args)
        self.reason = reason

    def __str__(self) -> str:
        """Return a sentence for a person, as Home Assistant shows it to one."""
        if self.reason is not None:
            return self.reason
        if self.status is None:
            return super().__str__()
        said = ": ".join(
            str(part)
            for part in (self.code, (self.response or {}).get("message"))
            if part and isinstance(part, str | int)
        )
        return f"Honeywell answered with status {self.status}" + (
            f" ({said})" if said else ""
        )

    @property
    def _details(self) -> dict[str, Any]:
        """Return the first argument, or nothing if it isn't a dict."""
        if self.args and isinstance(self.args[0], dict):
            return self.args[0]
        return {}

    @property
    def status(self) -> int | None:
        """Return the HTTP status, or None for a connection error."""
        return self._details.get("status")

    @property
    def response(self) -> dict[str, Any] | None:
        """Return the JSON object Honeywell answered with, or None."""
        response = self._details.get("response")
        return response if isinstance(response, dict) else None

    @property
    def code(self) -> str | int | None:
        """Return Honeywell's code for the error, or None."""
        return (self.response or {}).get("code")


class LyricAuthenticationException(LyricException):
    """Raise this when there is an authentication issue."""


class LyricConnectionError(LyricException):
    """Raise this for a timeout or a lost connection.

    There was no answer, or only a part of one that was needed whole.
    """

    def __str__(self) -> str:
        """Return a sentence for a person, with the kind of error."""
        if self.reason is None:
            return super().__str__()
        return f"Honeywell couldn't be reached or didn't answer in time ({self.reason})"
