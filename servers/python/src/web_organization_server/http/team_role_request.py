"""Request body: the role of a member in a team."""

from pydantic import BaseModel, ConfigDict


class TeamRoleRequest(BaseModel):
    """Request body: the name of the team role a member plays."""

    model_config = ConfigDict(extra="forbid")

    role: str
