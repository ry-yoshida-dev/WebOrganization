"""Request body: the role of a member in a team or a project."""

from pydantic import BaseModel, ConfigDict


class RoleRequest(BaseModel):
    """Request body: the name of the team role or project role a member plays."""

    model_config = ConfigDict(extra="forbid")

    role: str
