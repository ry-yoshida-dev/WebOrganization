"""Answer: a project with its members, links and requests."""

from typing import Self

from pydantic import BaseModel

from ..models import ProjectDetail
from .link_answer import LinkAnswer
from .link_request_answer import LinkRequestAnswer
from .membership_answer import MembershipAnswer


class ProjectDetailAnswer(BaseModel):
    """Answer: a project with the capabilities the reader holds, its direct members, links and requests."""

    project_id: str
    name: str
    capabilities: list[str]
    members: list[MembershipAnswer]
    links: list[LinkAnswer]
    requests: list[LinkRequestAnswer]

    @classmethod
    def from_detail(cls, detail: ProjectDetail) -> Self:
        """Describe a project."""
        project_name: str = detail.project.name
        return cls(
            project_id=detail.project.project_id,
            name=project_name,
            capabilities=sorted(detail.capabilities),
            members=[
                MembershipAnswer(
                    account_id=membership.account_id,
                    display_name=detail.members[membership.account_id].display_name,
                    role=membership.role,
                )
                for membership in detail.memberships
            ],
            links=[LinkAnswer.from_link(link, detail.teams[link.team_id].name, project_name) for link in detail.links],
            requests=[
                LinkRequestAnswer.from_link_request(request, detail.teams[request.team_id].name, project_name)
                for request in detail.requests
            ],
        )
