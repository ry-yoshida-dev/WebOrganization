"""Answer: a member."""

from typing import Self

from pydantic import BaseModel

from ..models import Member, MemberRole


class MemberAnswer(BaseModel):
    """Answer: a member."""

    account_id: str
    display_name: str
    role: MemberRole

    @classmethod
    def of(cls, member: Member) -> Self:
        """Describe a member."""
        return cls(account_id=member.account_id, display_name=member.display_name, role=member.role)
