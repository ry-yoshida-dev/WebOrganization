"""Team in a list, with the part the member reading it plays."""

from dataclasses import dataclass

from .team import Team
from .team_role import TeamRole


@dataclass(frozen=True)
class TeamSummary:
    """Team in a list, with the part the member reading it plays.

    Parameters
    ----------
    team : Team
        The team.
    role : TeamRole | None
        Part the member plays in it, or None when not in it.
    """

    team: Team
    role: TeamRole | None
