"""Reading and writing the organization within one transaction."""

from abc import ABC, abstractmethod
from collections.abc import Collection

from ..models import LinkRequest, Member, Project, ProjectMembership, Team, TeamMembership, TeamProjectLink


class OrganizationRecords(ABC):
    """Reading and writing the organization within one transaction.

    Implementations only keep data; the services check every rule before writing.
    """

    @abstractmethod
    def find_member(self, account_id: str) -> Member | None:
        """Find a member by account."""

    @abstractmethod
    def find_members(self, account_ids: Collection[str]) -> dict[str, Member]:
        """Find the members of several accounts, by account; accounts that are not members are left out."""

    @abstractmethod
    def list_members(self) -> list[Member]:
        """List every member, by name."""

    @abstractmethod
    def count_members_with_roles(self, roles: Collection[str]) -> int:
        """Count the members playing any of several organization roles."""

    @abstractmethod
    def list_organization_roles_in_use(self) -> set[str]:
        """List the names of the organization roles some member plays."""

    @abstractmethod
    def save_member(self, member: Member) -> None:
        """Add a member, or replace the one of the same account."""

    @abstractmethod
    def delete_member(self, account_id: str) -> None:
        """Remove a member, with their places in teams and projects."""

    @abstractmethod
    def find_team(self, team_id: str) -> Team | None:
        """Find a team by identifier."""

    @abstractmethod
    def find_teams(self, team_ids: Collection[str]) -> dict[str, Team]:
        """Find several teams, by identifier; unknown identifiers are left out."""

    @abstractmethod
    def list_teams(self) -> list[Team]:
        """List every team, by name."""

    @abstractmethod
    def save_team(self, team: Team) -> None:
        """Add a team, or replace the one of the same identifier."""

    @abstractmethod
    def delete_team(self, team_id: str) -> None:
        """Remove a team, with its memberships, links and requests."""

    @abstractmethod
    def find_team_membership(self, team_id: str, account_id: str) -> TeamMembership | None:
        """Find the place of a member in a team."""

    @abstractmethod
    def list_team_memberships(self, team_id: str) -> list[TeamMembership]:
        """List the places of the members of a team."""

    @abstractmethod
    def list_memberships_of_member(self, account_id: str) -> list[TeamMembership]:
        """List the places of a member in every team."""

    @abstractmethod
    def save_team_membership(self, membership: TeamMembership) -> None:
        """Add a member to a team, or replace their role."""

    @abstractmethod
    def delete_team_membership(self, team_id: str, account_id: str) -> None:
        """Remove a member from a team."""

    @abstractmethod
    def find_project(self, project_id: str) -> Project | None:
        """Find a project by identifier."""

    @abstractmethod
    def find_projects(self, project_ids: Collection[str]) -> dict[str, Project]:
        """Find several projects, by identifier; unknown identifiers are left out."""

    @abstractmethod
    def list_projects(self) -> list[Project]:
        """List every project, by name."""

    @abstractmethod
    def save_project(self, project: Project) -> None:
        """Add a project, or replace the one of the same identifier."""

    @abstractmethod
    def delete_project(self, project_id: str) -> None:
        """Remove a project, with its memberships, links and requests."""

    @abstractmethod
    def find_project_membership(self, project_id: str, account_id: str) -> ProjectMembership | None:
        """Find the place of a member in a project."""

    @abstractmethod
    def list_project_memberships(self, project_id: str) -> list[ProjectMembership]:
        """List the places of the members of a project."""

    @abstractmethod
    def list_project_memberships_of_member(self, account_id: str) -> list[ProjectMembership]:
        """List the places of a member in every project."""

    @abstractmethod
    def save_project_membership(self, membership: ProjectMembership) -> None:
        """Add a member to a project, or replace their role."""

    @abstractmethod
    def delete_project_membership(self, project_id: str, account_id: str) -> None:
        """Remove a member from a project."""

    @abstractmethod
    def list_project_roles_in_use(self) -> set[str]:
        """List the names of the project roles some member plays."""

    @abstractmethod
    def list_team_roles_in_use(self) -> set[str]:
        """List the names of the team roles some member plays."""

    @abstractmethod
    def find_link(self, team_id: str, project_id: str) -> TeamProjectLink | None:
        """Find the link between a team and a project."""

    @abstractmethod
    def list_links_of_project(self, project_id: str) -> list[TeamProjectLink]:
        """List the links of a project."""

    @abstractmethod
    def list_links_of_teams(self, team_ids: Collection[str]) -> list[TeamProjectLink]:
        """List the links of several teams."""

    @abstractmethod
    def save_link(self, link: TeamProjectLink) -> None:
        """Add a link, or replace the access of the one between the same team and project."""

    @abstractmethod
    def delete_link(self, team_id: str, project_id: str) -> None:
        """Remove the link between a team and a project."""

    @abstractmethod
    def list_link_accesses_in_use(self) -> set[str]:
        """List the names of the link accesses some link gives or some request asks for."""

    @abstractmethod
    def find_link_request(self, team_id: str, project_id: str) -> LinkRequest | None:
        """Find the request waiting between a team and a project."""

    @abstractmethod
    def list_link_requests_of_project(self, project_id: str) -> list[LinkRequest]:
        """List the requests waiting on a project."""

    @abstractmethod
    def list_link_requests_of_team(self, team_id: str) -> list[LinkRequest]:
        """List the requests waiting on a team."""

    @abstractmethod
    def save_link_request(self, request: LinkRequest) -> None:
        """Add a request, or replace the one between the same team and project."""

    @abstractmethod
    def delete_link_request(self, team_id: str, project_id: str) -> None:
        """Remove the request waiting between a team and a project."""
