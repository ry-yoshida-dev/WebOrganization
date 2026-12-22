"""Team working on a project."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TeamProjectLink:
    """Team working on a project, in effect.

    Parameters
    ----------
    team_id : str
        Identifier of the team.
    project_id : str
        Identifier of the project.
    access : str
        Name of the link access, as the access model defines it: the most the team's members may do with the project.
    """

    team_id: str
    project_id: str
    access: str
