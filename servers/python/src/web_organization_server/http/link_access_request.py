"""Request body: the access a link gives."""

from pydantic import BaseModel, ConfigDict

from ..models import ProjectPermission


class LinkAccessRequest(BaseModel):
    """Request body: the access a link gives the team."""

    model_config = ConfigDict(extra="forbid")

    access: ProjectPermission
