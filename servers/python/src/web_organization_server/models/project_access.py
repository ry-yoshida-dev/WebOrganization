"""What a member may do with a project."""

from dataclasses import dataclass

from .project_permission import ProjectPermission


@dataclass(frozen=True)
class ProjectAccess:
    """What a member may do with a project, as found for a request.

    Parameters
    ----------
    account_id : str
        Account of the member.
    project_id : str
        Identifier of the project.
    permission : ProjectPermission
        What the member may do.
    """

    account_id: str
    project_id: str
    permission: ProjectPermission
