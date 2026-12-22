"""Project in a list, with what the member reading it may do."""

from dataclasses import dataclass

from .project import Project
from .project_permission import ProjectPermission


@dataclass(frozen=True)
class ProjectSummary:
    """Project in a list, with what the member reading it may do.

    Parameters
    ----------
    project : Project
        The project.
    permission : ProjectPermission | None
        What the member may do, or None when the list shows every project and the member may do nothing.
    """

    project: Project
    permission: ProjectPermission | None
