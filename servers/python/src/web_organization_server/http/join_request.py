"""Request body: joining the organization."""

from pydantic import BaseModel, ConfigDict


class JoinRequest(BaseModel):
    """Request body: joining the organization."""

    model_config = ConfigDict(extra="forbid")

    display_name: str
