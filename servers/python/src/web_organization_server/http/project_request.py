"""Request body: a new project."""

from pydantic import BaseModel, ConfigDict


class ProjectRequest(BaseModel):
    """Request body: a new project, under a team when ``owner_team_id`` is given."""

    model_config = ConfigDict(extra="forbid")

    name: str
    owner_team_id: str | None = None
