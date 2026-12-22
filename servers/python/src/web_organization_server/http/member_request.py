"""Request body: a member added by someone managing members."""

from pydantic import BaseModel, ConfigDict, Field


class MemberRequest(BaseModel):
    """Request body: a member added by someone managing members, in the default role when none is given."""

    model_config = ConfigDict(extra="forbid")

    account_id: str = Field(min_length=1, max_length=256)
    display_name: str
    role: str | None = None
