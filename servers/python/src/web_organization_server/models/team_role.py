"""Part a member plays in a team."""

from enum import Enum

from .project_permission import ProjectPermission


class TeamRole(Enum):
    """Part a member plays in a team.

    Leaders manage the team and always edit; every team has at least one.
    """

    LEADER = "leader"
    EDITOR = "editor"
    VIEWER = "viewer"

    def grant(self, link_access: ProjectPermission) -> ProjectPermission:
        """Find what a member in this role may do with a project the team is linked to.

        Parameters
        ----------
        link_access : ProjectPermission
            Access the link gives the team.

        Returns
        -------
        ProjectPermission
            Leaders get the whole access, editors up to editing, viewers viewing only.
        """
        match self:
            case TeamRole.LEADER:
                return link_access
            case TeamRole.EDITOR:
                return link_access.at_most(ProjectPermission.EDIT)
            case TeamRole.VIEWER:
                return ProjectPermission.VIEW
