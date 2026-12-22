"""Ends of a link between a team and a project."""

from enum import Enum


class LinkSide(Enum):
    """End of a link between a team and a project, each answered for by its own people.

    Members holding ``ANSWER_PROJECT_LINKS`` answer for the project, and those holding ``ANSWER_TEAM_LINKS`` for the
    team.
    """

    PROJECT = "project"
    TEAM = "team"
