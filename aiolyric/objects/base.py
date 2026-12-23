"""Lyric base."""

import logging
from typing import Any

from aiolyric.client import LyricClient


class LyricBaseObject:
    """Base class for Lyric."""

    logger = logging.getLogger(__name__)

    def __init__(
        self,
        attributes: dict[str, Any],
    ) -> None:
        """Initialize."""
        self.attributes = attributes


class LyricBaseClient(LyricBaseObject):
    """Base class for Lyric."""

    def __init__(
        self,
        client: LyricClient,
        attributes: dict[str, Any],
    ) -> None:
        """Initialise."""
        super().__init__(attributes)
        self.client = client
