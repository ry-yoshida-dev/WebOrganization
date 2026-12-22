"""Request body: a change to a member."""

from pydantic import BaseModel, ConfigDict

from ..models import MemberRole


class MemberChangeRequest(BaseModel):
    """Request body: a change to a member; what is left out is kept."""

    model_config = ConfigDict(extra="forbid")

    display_name: str | None = None
    role: MemberRole | None = None
