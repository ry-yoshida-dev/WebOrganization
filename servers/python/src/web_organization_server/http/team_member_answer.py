"""Answer: a member of a team."""

from pydantic import BaseModel

from ..models import TeamRole


class TeamMemberAnswer(BaseModel):
    """Answer: a member of a team."""

    account_id: str
    display_name: str
    role: TeamRole
