"""Person taking part in the organization."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Member:
    """Person taking part in the organization.

    Parameters
    ----------
    account_id : str
        Identifier of the person's account, given by the sign-in system.
    display_name : str
        Name shown to the other members.
    role : str
        Name of the organization role the member plays, as the access model defines it.
    """

    account_id: str
    display_name: str
    role: str
