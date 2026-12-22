"""Answer: a member's place in a team or a project."""

from pydantic import BaseModel


class MembershipAnswer(BaseModel):
    """Answer: a member's place in a team or a project, with the role they play in it."""

    account_id: str
    display_name: str
    role: str
