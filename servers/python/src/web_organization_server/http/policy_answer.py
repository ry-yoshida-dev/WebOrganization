"""Answer: how the organization is run, for the screens to offer only what is allowed."""

from typing import Self

from pydantic import BaseModel

from ..models import LinkSide, MemberRole
from ..organization_policy import OrganizationPolicy
from .access_model_answer import AccessModelAnswer


class PolicyAnswer(BaseModel):
    """Answer: how the organization is run, for the screens to offer only what is allowed."""

    access_model: AccessModelAnswer
    proposing_sides: list[LinkSide]
    consenting_sides: list[LinkSide]
    max_teams_per_project: int | None
    max_projects_per_team: int | None
    max_managing_teams_per_project: int | None
    is_owner_team_required: bool
    team_creator_role: MemberRole
    project_creator_role: MemberRole
    is_joining_open: bool
    is_project_list_open: bool

    @classmethod
    def of(cls, policy: OrganizationPolicy) -> Self:
        """Describe a policy."""
        return cls(
            access_model=AccessModelAnswer.of(policy.access_model),
            proposing_sides=sorted(policy.proposing_sides, key=lambda side: side.value),
            consenting_sides=sorted(policy.consenting_sides, key=lambda side: side.value),
            max_teams_per_project=policy.max_teams_per_project,
            max_projects_per_team=policy.max_projects_per_team,
            max_managing_teams_per_project=policy.max_managing_teams_per_project,
            is_owner_team_required=policy.is_owner_team_required,
            team_creator_role=policy.team_creator_role,
            project_creator_role=policy.project_creator_role,
            is_joining_open=policy.is_joining_open,
            is_project_list_open=policy.is_project_list_open,
        )
