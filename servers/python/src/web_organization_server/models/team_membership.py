"""Place of a member in a team."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TeamMembership:
    """Place of a member in a team.

    Parameters
    ----------
    team_id : str
        Identifier of the team.
    account_id : str
        Account of the member.
    role : str
        Name of the team role the member plays, as the access model defines it.
    """

    team_id: str
    account_id: str
    role: str
