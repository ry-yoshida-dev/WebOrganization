"""Request body: a member added by an administrator."""

from pydantic import BaseModel, ConfigDict, Field

from ..models import MemberRole


class MemberRequest(BaseModel):
    """Request body: a member added by an administrator."""

    model_config = ConfigDict(extra="forbid")

    account_id: str = Field(min_length=1, max_length=256)
    display_name: str
    role: MemberRole = MemberRole.MEMBER
