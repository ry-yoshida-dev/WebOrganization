"""Answer: a team, with the part the reader plays."""

from typing import Self

from pydantic import BaseModel

from ..models import Team, TeamRole, TeamSummary


class TeamAnswer(BaseModel):
    """Answer: a team, with the part the reader plays, or None when not in it."""

    team_id: str
    name: str
    role: TeamRole | None

    @classmethod
    def of(cls, team: Team, role: TeamRole | None) -> Self:
        """Describe a team."""
        return cls(team_id=team.team_id, name=team.name, role=role)

    @classmethod
    def of_summary(cls, summary: TeamSummary) -> Self:
        """Describe a team in a list."""
        return cls.of(summary.team, summary.role)
