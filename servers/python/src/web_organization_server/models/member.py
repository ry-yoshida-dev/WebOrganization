"""Person taking part in the organization."""

from dataclasses import dataclass

from .member_role import MemberRole


@dataclass(frozen=True)
class Member:
    """Person taking part in the organization.

    Parameters
    ----------
    account_id : str
        Identifier of the person's account, given by the sign-in system.
    display_name : str
        Name shown to the other members.
    role : MemberRole
        Standing in the whole organization.
    """

    account_id: str
    display_name: str
    role: MemberRole
