"""Answer: a project with its managers, links and requests."""

from typing import Self

from pydantic import BaseModel

from ..models import ProjectDetail
from .link_answer import LinkAnswer
from .link_request_answer import LinkRequestAnswer
from .member_answer import MemberAnswer


class ProjectDetailAnswer(BaseModel):
    """Answer: a project with the capabilities the reader holds, its managers, links and requests."""

    project_id: str
    name: str
    capabilities: list[str]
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
            capabilities=sorted(detail.capabilities),
            managers=[MemberAnswer.of(manager) for manager in detail.managers],
            links=[LinkAnswer.of(link, detail.teams[link.team_id].name, project_name) for link in detail.links],
            requests=[
                LinkRequestAnswer.of(request, detail.teams[request.team_id].name, project_name)
                for request in detail.requests
            ],
        )
