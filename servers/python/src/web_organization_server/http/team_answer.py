"""Answer: a team, with the part the reader plays."""

from typing import Self

from pydantic import BaseModel

from ..models import Team, TeamSummary


class TeamAnswer(BaseModel):
    """Answer: a team, with the team role the reader plays, or None when not in it."""

    team_id: str
    name: str
    role: str | None

    @classmethod
    def from_team(cls, team: Team, role: str | None) -> Self:
        """Describe a team."""
        return cls(team_id=team.team_id, name=team.name, role=role)

    @classmethod
    def from_summary(cls, summary: TeamSummary) -> Self:
        """Describe a team in a list."""
        return cls.from_team(summary.team, summary.role)
