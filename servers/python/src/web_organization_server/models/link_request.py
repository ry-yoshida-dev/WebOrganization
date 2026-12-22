"""Link between a team and a project waiting for the consent of the other side."""

from dataclasses import dataclass

from .link_side import LinkSide
from .project_permission import ProjectPermission


@dataclass(frozen=True)
class LinkRequest:
    """Link, or change of the access of one, waiting for the consent of the other side.

    Parameters
    ----------
    team_id : str
        Identifier of the team.
    project_id : str
        Identifier of the project.
    access : ProjectPermission
        Access asked for.
    requested_by : str
        Account of the member who asked.
    consented_sides : frozenset[LinkSide]
        Sides that have consented so far.
    """

    team_id: str
    project_id: str
    access: ProjectPermission
    requested_by: str
    consented_sides: frozenset[LinkSide]
