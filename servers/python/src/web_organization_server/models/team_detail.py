"""Team with its members, links and requests."""

from dataclasses import dataclass

from .link_request import LinkRequest
from .member import Member
from .project import Project
from .team import Team
from .team_membership import TeamMembership
from .team_project_link import TeamProjectLink


@dataclass(frozen=True)
class TeamDetail:
    """Team with its members, links and requests.

    Parameters
    ----------
    team : Team
        The team.
    memberships : list[TeamMembership]
        Places of its members.
    members : dict[str, Member]
        Its members, by account.
    links : list[TeamProjectLink]
        Projects it works on.
    requests : list[LinkRequest]
        Links waiting for consent.
    projects : dict[str, Project]
        Projects of the links and requests, by identifier.
    """

    team: Team
    memberships: list[TeamMembership]
    members: dict[str, Member]
    links: list[TeamProjectLink]
    requests: list[LinkRequest]
    projects: dict[str, Project]
