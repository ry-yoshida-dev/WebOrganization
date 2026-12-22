"""Place of a member in a team."""

from dataclasses import dataclass

from .team_role import TeamRole


@dataclass(frozen=True)
class TeamMembership:
    """Place of a member in a team.

    Parameters
    ----------
    team_id : str
        Identifier of the team.
    account_id : str
        Account of the member.
    role : TeamRole
        Part the member plays in the team.
    """

    team_id: str
    account_id: str
    role: TeamRole
