"""Request body: the role of a member in a team."""

from pydantic import BaseModel, ConfigDict

from ..models import TeamRole


class TeamRoleRequest(BaseModel):
    """Request body: the role of a member in a team."""

    model_config = ConfigDict(extra="forbid")

    role: TeamRole
