"""Place of a member in a project, given to them directly."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ProjectMembership:
    """Place of a member in a project, given to them directly rather than through a team.

    Parameters
    ----------
    project_id : str
        Identifier of the project.
    account_id : str
        Account of the member.
    role : str
        Name of the project role the member plays, as the access model defines it.
    """

    project_id: str
    account_id: str
    role: str
