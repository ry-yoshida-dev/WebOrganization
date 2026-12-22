"""Where a proposed link stands."""

from enum import Enum


class LinkState(Enum):
    """Where a proposed link stands."""

    ACTIVE = "active"
    PENDING = "pending"
