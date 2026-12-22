"""Group of members working together."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Team:
    """Group of members working together; its members and leaders are kept as team memberships.

    Parameters
    ----------
    team_id : str
        Identifier of the team.
    name : str
        Name shown to the members.
    """

    team_id: str
    name: str
