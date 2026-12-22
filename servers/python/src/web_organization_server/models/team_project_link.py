"""Team working on a project."""

from dataclasses import dataclass

from .project_permission import ProjectPermission


@dataclass(frozen=True)
class TeamProjectLink:
    """Team working on a project, in effect.

    Parameters
    ----------
    team_id : str
        Identifier of the team.
    project_id : str
        Identifier of the project.
    access : ProjectPermission
        Most the team's members may do with the project; with ``MANAGE`` the team's leaders manage it.
    """

    team_id: str
    project_id: str
    access: ProjectPermission
