"""Standing of a member in the whole organization."""

from enum import Enum


class MemberRole(Enum):
    """Standing of a member in the whole organization."""

    ADMINISTRATOR = "administrator"
    MEMBER = "member"

    def includes(self, other: "MemberRole") -> bool:
        """Tell whether this role may do everything the other may.

        Parameters
        ----------
        other : MemberRole
            Role to compare with.

        Returns
        -------
        bool
            True when this role is the other or above it.
        """
        match self:
            case MemberRole.ADMINISTRATOR:
                return True
            case MemberRole.MEMBER:
                return other is MemberRole.MEMBER
