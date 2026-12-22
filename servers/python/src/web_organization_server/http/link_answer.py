"""Answer: a link between a team and a project."""

from typing import Self

from pydantic import BaseModel

from ..models import ProjectPermission, TeamProjectLink


class LinkAnswer(BaseModel):
    """Answer: a link between a team and a project, in effect."""

    team_id: str
    team_name: str
    project_id: str
    project_name: str
    access: ProjectPermission

    @classmethod
    def of(cls, link: TeamProjectLink, team_name: str, project_name: str) -> Self:
        """Describe a link."""
        return cls(
            team_id=link.team_id,
            team_name=team_name,
            project_id=link.project_id,
            project_name=project_name,
            access=link.access,
        )
