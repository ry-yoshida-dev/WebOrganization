"""Answer: a project with its managers, links and requests."""

from typing import Self

from pydantic import BaseModel

from ..models import ProjectDetail, ProjectPermission
from .link_answer import LinkAnswer
from .link_request_answer import LinkRequestAnswer
from .member_answer import MemberAnswer


class ProjectDetailAnswer(BaseModel):
    """Answer: a project with what the reader may do, its managers, links and requests."""

    project_id: str
    name: str
    permission: ProjectPermission
    managers: list[MemberAnswer]
    links: list[LinkAnswer]
    requests: list[LinkRequestAnswer]

    @classmethod
    def of(cls, detail: ProjectDetail) -> Self:
        """Describe a project."""
        project_name: str = detail.project.name
        return cls(
            project_id=detail.project.project_id,
            name=project_name,
            permission=detail.permission,
            managers=[MemberAnswer.of(manager) for manager in detail.managers],
            links=[LinkAnswer.of(link, detail.teams[link.team_id].name, project_name) for link in detail.links],
            requests=[
                LinkRequestAnswer.of(request, detail.teams[request.team_id].name, project_name)
                for request in detail.requests
            ],
        )
