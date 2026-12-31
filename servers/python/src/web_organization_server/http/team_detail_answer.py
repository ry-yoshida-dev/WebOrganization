"""Answer: a team with its members, links and requests."""

from typing import Self

from pydantic import BaseModel

from ..models import TeamDetail
from .link_answer import LinkAnswer
from .link_request_answer import LinkRequestAnswer
from .membership_answer import MembershipAnswer


class TeamDetailAnswer(BaseModel):
    """Answer: a team with its members, links and requests."""

    team_id: str
    name: str
    members: list[MembershipAnswer]
    links: list[LinkAnswer]
    requests: list[LinkRequestAnswer]

    @classmethod
    def from_detail(cls, detail: TeamDetail) -> Self:
        """Describe a team."""
        team_name: str = detail.team.name
        return cls(
            team_id=detail.team.team_id,
            name=team_name,
            members=[
                MembershipAnswer(
                    account_id=membership.account_id,
                    display_name=detail.members[membership.account_id].display_name,
                    role=membership.role,
                )
                for membership in detail.memberships
            ],
            links=[
                LinkAnswer.from_link(link, team_name, detail.projects[link.project_id].name) for link in detail.links
            ],
            requests=[
                LinkRequestAnswer.from_link_request(request, team_name, detail.projects[request.project_id].name)
                for request in detail.requests
            ],
        )
