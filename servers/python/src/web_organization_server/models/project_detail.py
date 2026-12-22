"""Project with its managers, links and requests."""

from dataclasses import dataclass

from .link_request import LinkRequest
from .member import Member
from .project import Project
from .team import Team
from .team_project_link import TeamProjectLink


@dataclass(frozen=True)
class ProjectDetail:
    """Project with its managers, links and requests.

    Parameters
    ----------
    project : Project
        The project.
    capabilities : frozenset[str]
        Capabilities the member reading it holds on it.
    managers : list[Member]
        Members named as its managers.
    links : list[TeamProjectLink]
        Teams working on it.
    requests : list[LinkRequest]
        Links waiting for consent.
    teams : dict[str, Team]
        Teams of the links and requests, by identifier.
    """

    project: Project
    capabilities: frozenset[str]
    managers: list[Member]
    links: list[TeamProjectLink]
    requests: list[LinkRequest]
    teams: dict[str, Team]
