"""Capabilities the organization itself gives meaning to."""

from enum import StrEnum


class OrganizationCapability(StrEnum):
    """Capability the organization itself gives meaning to, beside those the application declares.

    Being strings, they sit in the same sets as the application's own capabilities.
    """

    MANAGE_PROJECT = "project.manage"
    """Rename and delete the project, name its managers, and answer for it in links."""
    MANAGE_TEAM = "team.manage"
    """Rename and delete the team, set its members' roles, and answer for it in links; given by team roles only."""
