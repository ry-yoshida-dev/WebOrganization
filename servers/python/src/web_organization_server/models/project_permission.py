"""What may be done with a project and its files."""

from enum import Enum


class ProjectPermission(Enum):
    """What may be done with a project and its files, each level including those below it."""

    VIEW = "view"
    EDIT = "edit"
    MANAGE = "manage"

    @property
    def rank(self) -> int:
        """Position among the levels, higher for more."""
        match self:
            case ProjectPermission.VIEW:
                return 0
            case ProjectPermission.EDIT:
                return 1
            case ProjectPermission.MANAGE:
                return 2

    def includes(self, other: "ProjectPermission") -> bool:
        """Tell whether this level allows everything the other does.

        Parameters
        ----------
        other : ProjectPermission
            Level to compare with.

        Returns
        -------
        bool
            True when this level is the other or above it.
        """
        return self.rank >= other.rank

    def at_most(self, limit: "ProjectPermission") -> "ProjectPermission":
        """Lower this level to a limit.

        Parameters
        ----------
        limit : ProjectPermission
            Highest level allowed.

        Returns
        -------
        ProjectPermission
            The lower of this level and the limit.
        """
        return self if limit.includes(self) else limit
