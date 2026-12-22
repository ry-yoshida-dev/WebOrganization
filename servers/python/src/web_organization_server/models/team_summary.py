"""Team in a list, with the part the member reading it plays."""

from dataclasses import dataclass

from .team import Team


@dataclass(frozen=True)
class TeamSummary:
    """Team in a list, with the part the member reading it plays.

    Parameters
    ----------
    team : Team
        The team.
    role : str | None
        Name of the team role the member plays in it, or None when not in it.
    """

    team: Team
    role: str | None
