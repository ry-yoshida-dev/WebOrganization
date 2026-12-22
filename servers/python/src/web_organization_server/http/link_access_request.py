"""Request body: the access a link gives."""

from pydantic import BaseModel, ConfigDict


class LinkAccessRequest(BaseModel):
    """Request body: the name of the link access a link gives the team."""

    model_config = ConfigDict(extra="forbid")

    access: str
