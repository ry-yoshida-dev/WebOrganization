"""Answer: a team with its members, links and requests."""

from typing import Self

from pydantic import BaseModel

from ..models import TeamDetail
from .link_answer import LinkAnswer
from .link_request_answer import LinkRequestAnswer
from .team_member_answer import TeamMemberAnswer


class TeamDetailAnswer(BaseModel):
    """Answer: a team with its members, links and requests."""

    team_id: str
    name: str
    members: list[TeamMemberAnswer]
    links: list[LinkAnswer]
    requests: list[LinkRequestAnswer]

    @classmethod
    def of(cls, detail: TeamDetail) -> Self:
        """Describe a team."""
        team_name: str = detail.team.name
        return cls(
            team_id=detail.team.team_id,
            name=team_name,
            members=[
                TeamMemberAnswer(
                    account_id=membership.account_id,
                    display_name=detail.members[membership.account_id].display_name,
                    role=membership.role,
                )
                for membership in detail.memberships
            ],
            links=[LinkAnswer.of(link, team_name, detail.projects[link.project_id].name) for link in detail.links],
            requests=[
                LinkRequestAnswer.of(request, team_name, detail.projects[request.project_id].name)
                for request in detail.requests
            ],
        )
