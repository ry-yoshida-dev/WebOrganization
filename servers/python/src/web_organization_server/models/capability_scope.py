"""What a capability is held on."""

from enum import Enum


class CapabilityScope(Enum):
    """What a capability is held on, which decides the roles that may give it."""

    ORGANIZATION = "organization"
    """Held in the whole organization, given by organization roles."""
    TEAM = "team"
    """Held in one team, given by team roles."""
    PROJECT = "project"
    """Held on one project, given by project roles, and by team roles through link accesses."""
