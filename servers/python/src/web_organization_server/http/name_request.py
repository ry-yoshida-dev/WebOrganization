"""Request body: a name for a team or a project."""

from pydantic import BaseModel, ConfigDict


class NameRequest(BaseModel):
    """Request body: a name for a team or a project."""

    model_config = ConfigDict(extra="forbid")

    name: str
