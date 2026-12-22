"""Answer: a link waiting for consent."""

from typing import Self

from pydantic import BaseModel

from ..models import LinkRequest, LinkSide, ProjectPermission


class LinkRequestAnswer(BaseModel):
    """Answer: a link, or change of one, waiting for consent."""

    team_id: str
    team_name: str
    project_id: str
    project_name: str
    access: ProjectPermission
    requested_by: str
    consented_sides: list[LinkSide]

    @classmethod
    def of(cls, request: LinkRequest, team_name: str, project_name: str) -> Self:
        """Describe a request."""
        return cls(
            team_id=request.team_id,
            team_name=team_name,
            project_id=request.project_id,
            project_name=project_name,
            access=request.access,
            requested_by=request.requested_by,
            consented_sides=sorted(request.consented_sides, key=lambda side: side.value),
        )
