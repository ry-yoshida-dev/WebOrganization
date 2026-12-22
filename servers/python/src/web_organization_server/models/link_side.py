"""Ends of a link between a team and a project."""

from enum import Enum


class LinkSide(Enum):
    """End of a link between a team and a project, each answered for by its own people.

    Managers of the project answer for the project, and leaders of the team for the team.
    """

    PROJECT = "project"
    TEAM = "team"
