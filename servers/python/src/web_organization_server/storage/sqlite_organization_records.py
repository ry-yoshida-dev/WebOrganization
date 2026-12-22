"""Reading and writing the organization in SQLite."""

import sqlite3
from collections.abc import Collection

from ..models import (
    LinkRequest,
    LinkSide,
    Member,
    Project,
    ProjectMembership,
    Team,
    TeamMembership,
    TeamProjectLink,
)
from .organization_records import OrganizationRecords

type _Row = tuple[str, ...]


class SqliteOrganizationRecords(OrganizationRecords):
    """Reading and writing the organization in SQLite, on a connection whose transaction is already open.

    Parameters
    ----------
    connection : sqlite3.Connection
        Connection in a transaction.
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection: sqlite3.Connection = connection

    def find_member(self, account_id: str) -> Member | None:
        """Find a member by account."""
        row: _Row | None = self._connection.execute(
            "SELECT account_id, display_name, role FROM members WHERE account_id = ?", (account_id,)
        ).fetchone()
        return None if row is None else self._member(row)

    def find_members(self, account_ids: Collection[str]) -> dict[str, Member]:
        """Find the members of several accounts, by account; accounts that are not members are left out."""
        rows: list[_Row] = self._select_in(
            "SELECT account_id, display_name, role FROM members WHERE account_id IN ({})", account_ids
        )
        return {row[0]: self._member(row) for row in rows}

    def list_members(self) -> list[Member]:
        """List every member, by name."""
        rows: list[_Row] = self._connection.execute(
            "SELECT account_id, display_name, role FROM members ORDER BY display_name, account_id"
        ).fetchall()
        return [self._member(row) for row in rows]

    def count_members_with_roles(self, roles: Collection[str]) -> int:
        """Count the members playing any of several organization roles."""
        if not roles:
            return 0
        placeholders: str = ", ".join("?" for _ in roles)
        row: tuple[int] = self._connection.execute(
            f"SELECT COUNT(*) FROM members WHERE role IN ({placeholders})", tuple(roles)
        ).fetchone()
        return row[0]

    def list_organization_roles_in_use(self) -> set[str]:
        """List the names of the organization roles some member plays."""
        rows: list[_Row] = self._connection.execute("SELECT DISTINCT role FROM members").fetchall()
        return {row[0] for row in rows}

    def save_member(self, member: Member) -> None:
        """Add a member, or replace the one of the same account."""
        self._connection.execute(
            "INSERT INTO members (account_id, display_name, role) VALUES (?, ?, ?) "
            + "ON CONFLICT (account_id) DO UPDATE SET display_name = excluded.display_name, role = excluded.role",
            (member.account_id, member.display_name, member.role),
        )

    def delete_member(self, account_id: str) -> None:
        """Remove a member, with their places in teams and projects."""
        self._connection.execute("DELETE FROM members WHERE account_id = ?", (account_id,))

    def find_team(self, team_id: str) -> Team | None:
        """Find a team by identifier."""
        row: _Row | None = self._connection.execute(
            "SELECT team_id, name FROM teams WHERE team_id = ?", (team_id,)
        ).fetchone()
        return None if row is None else Team(row[0], row[1])

    def find_teams(self, team_ids: Collection[str]) -> dict[str, Team]:
        """Find several teams, by identifier; unknown identifiers are left out."""
        rows: list[_Row] = self._select_in("SELECT team_id, name FROM teams WHERE team_id IN ({})", team_ids)
        return {row[0]: Team(row[0], row[1]) for row in rows}

    def list_teams(self) -> list[Team]:
        """List every team, by name."""
        rows: list[_Row] = self._connection.execute("SELECT team_id, name FROM teams ORDER BY name, team_id").fetchall()
        return [Team(row[0], row[1]) for row in rows]

    def save_team(self, team: Team) -> None:
        """Add a team, or replace the one of the same identifier."""
        self._connection.execute(
            "INSERT INTO teams (team_id, name) VALUES (?, ?) ON CONFLICT (team_id) DO UPDATE SET name = excluded.name",
            (team.team_id, team.name),
        )

    def delete_team(self, team_id: str) -> None:
        """Remove a team, with its memberships, links and requests."""
        self._connection.execute("DELETE FROM teams WHERE team_id = ?", (team_id,))

    def find_team_membership(self, team_id: str, account_id: str) -> TeamMembership | None:
        """Find the place of a member in a team."""
        row: _Row | None = self._connection.execute(
            "SELECT team_id, account_id, role FROM team_memberships WHERE team_id = ? AND account_id = ?",
            (team_id, account_id),
        ).fetchone()
        return None if row is None else self._membership(row)

    def list_team_memberships(self, team_id: str) -> list[TeamMembership]:
        """List the places of the members of a team."""
        rows: list[_Row] = self._connection.execute(
            "SELECT team_id, account_id, role FROM team_memberships WHERE team_id = ? ORDER BY account_id", (team_id,)
        ).fetchall()
        return [self._membership(row) for row in rows]

    def list_memberships_of_member(self, account_id: str) -> list[TeamMembership]:
        """List the places of a member in every team."""
        rows: list[_Row] = self._connection.execute(
            "SELECT team_id, account_id, role FROM team_memberships WHERE account_id = ? ORDER BY team_id",
            (account_id,),
        ).fetchall()
        return [self._membership(row) for row in rows]

    def save_team_membership(self, membership: TeamMembership) -> None:
        """Add a member to a team, or replace their role."""
        self._connection.execute(
            "INSERT INTO team_memberships (team_id, account_id, role) VALUES (?, ?, ?) "
            + "ON CONFLICT (team_id, account_id) DO UPDATE SET role = excluded.role",
            (membership.team_id, membership.account_id, membership.role),
        )

    def delete_team_membership(self, team_id: str, account_id: str) -> None:
        """Remove a member from a team."""
        self._connection.execute(
            "DELETE FROM team_memberships WHERE team_id = ? AND account_id = ?", (team_id, account_id)
        )

    def find_project(self, project_id: str) -> Project | None:
        """Find a project by identifier."""
        row: _Row | None = self._connection.execute(
            "SELECT project_id, name FROM projects WHERE project_id = ?", (project_id,)
        ).fetchone()
        return None if row is None else Project(row[0], row[1])

    def find_projects(self, project_ids: Collection[str]) -> dict[str, Project]:
        """Find several projects, by identifier; unknown identifiers are left out."""
        rows: list[_Row] = self._select_in(
            "SELECT project_id, name FROM projects WHERE project_id IN ({})", project_ids
        )
        return {row[0]: Project(row[0], row[1]) for row in rows}

    def list_projects(self) -> list[Project]:
        """List every project, by name."""
        rows: list[_Row] = self._connection.execute(
            "SELECT project_id, name FROM projects ORDER BY name, project_id"
        ).fetchall()
        return [Project(row[0], row[1]) for row in rows]

    def save_project(self, project: Project) -> None:
        """Add a project, or replace the one of the same identifier."""
        self._connection.execute(
            "INSERT INTO projects (project_id, name) VALUES (?, ?) "
            + "ON CONFLICT (project_id) DO UPDATE SET name = excluded.name",
            (project.project_id, project.name),
        )

    def delete_project(self, project_id: str) -> None:
        """Remove a project, with its memberships, links and requests."""
        self._connection.execute("DELETE FROM projects WHERE project_id = ?", (project_id,))

    def find_project_membership(self, project_id: str, account_id: str) -> ProjectMembership | None:
        """Find the place of a member in a project."""
        row: _Row | None = self._connection.execute(
            "SELECT project_id, account_id, role FROM project_memberships WHERE project_id = ? AND account_id = ?",
            (project_id, account_id),
        ).fetchone()
        return None if row is None else self._project_membership(row)

    def list_project_memberships(self, project_id: str) -> list[ProjectMembership]:
        """List the places of the members of a project."""
        rows: list[_Row] = self._connection.execute(
            "SELECT project_id, account_id, role FROM project_memberships WHERE project_id = ? ORDER BY account_id",
            (project_id,),
        ).fetchall()
        return [self._project_membership(row) for row in rows]

    def list_project_memberships_of_member(self, account_id: str) -> list[ProjectMembership]:
        """List the places of a member in every project."""
        rows: list[_Row] = self._connection.execute(
            "SELECT project_id, account_id, role FROM project_memberships WHERE account_id = ? ORDER BY project_id",
            (account_id,),
        ).fetchall()
        return [self._project_membership(row) for row in rows]

    def save_project_membership(self, membership: ProjectMembership) -> None:
        """Add a member to a project, or replace their role."""
        self._connection.execute(
            "INSERT INTO project_memberships (project_id, account_id, role) VALUES (?, ?, ?) "
            + "ON CONFLICT (project_id, account_id) DO UPDATE SET role = excluded.role",
            (membership.project_id, membership.account_id, membership.role),
        )

    def delete_project_membership(self, project_id: str, account_id: str) -> None:
        """Remove a member from a project."""
        self._connection.execute(
            "DELETE FROM project_memberships WHERE project_id = ? AND account_id = ?", (project_id, account_id)
        )

    def list_project_roles_in_use(self) -> set[str]:
        """List the names of the project roles some member plays."""
        rows: list[_Row] = self._connection.execute("SELECT DISTINCT role FROM project_memberships").fetchall()
        return {row[0] for row in rows}

    def list_team_roles_in_use(self) -> set[str]:
        """List the names of the team roles some member plays."""
        rows: list[_Row] = self._connection.execute("SELECT DISTINCT role FROM team_memberships").fetchall()
        return {row[0] for row in rows}

    def find_link(self, team_id: str, project_id: str) -> TeamProjectLink | None:
        """Find the link between a team and a project."""
        row: _Row | None = self._connection.execute(
            "SELECT team_id, project_id, access FROM team_project_links WHERE team_id = ? AND project_id = ?",
            (team_id, project_id),
        ).fetchone()
        return None if row is None else self._link(row)

    def list_links_of_project(self, project_id: str) -> list[TeamProjectLink]:
        """List the links of a project."""
        rows: list[_Row] = self._connection.execute(
            "SELECT team_id, project_id, access FROM team_project_links WHERE project_id = ? ORDER BY team_id",
            (project_id,),
        ).fetchall()
        return [self._link(row) for row in rows]

    def list_links_of_teams(self, team_ids: Collection[str]) -> list[TeamProjectLink]:
        """List the links of several teams."""
        rows: list[_Row] = self._select_in(
            "SELECT team_id, project_id, access FROM team_project_links WHERE team_id IN ({}) "
            + "ORDER BY team_id, project_id",
            team_ids,
        )
        return [self._link(row) for row in rows]

    def save_link(self, link: TeamProjectLink) -> None:
        """Add a link, or replace the access of the one between the same team and project."""
        self._connection.execute(
            "INSERT INTO team_project_links (team_id, project_id, access) VALUES (?, ?, ?) "
            + "ON CONFLICT (team_id, project_id) DO UPDATE SET access = excluded.access",
            (link.team_id, link.project_id, link.access),
        )

    def delete_link(self, team_id: str, project_id: str) -> None:
        """Remove the link between a team and a project."""
        self._connection.execute(
            "DELETE FROM team_project_links WHERE team_id = ? AND project_id = ?", (team_id, project_id)
        )

    def list_link_accesses_in_use(self) -> set[str]:
        """List the names of the link accesses some link gives or some request asks for."""
        rows: list[_Row] = self._connection.execute(
            "SELECT access FROM team_project_links UNION SELECT access FROM link_requests"
        ).fetchall()
        return {row[0] for row in rows}

    def find_link_request(self, team_id: str, project_id: str) -> LinkRequest | None:
        """Find the request waiting between a team and a project."""
        row: tuple[str, str, str, str, int, int] | None = self._connection.execute(
            "SELECT team_id, project_id, access, requested_by, is_project_consented, is_team_consented "
            + "FROM link_requests WHERE team_id = ? AND project_id = ?",
            (team_id, project_id),
        ).fetchone()
        return None if row is None else self._request(row)

    def list_link_requests_of_project(self, project_id: str) -> list[LinkRequest]:
        """List the requests waiting on a project."""
        rows: list[tuple[str, str, str, str, int, int]] = self._connection.execute(
            "SELECT team_id, project_id, access, requested_by, is_project_consented, is_team_consented "
            + "FROM link_requests WHERE project_id = ? ORDER BY team_id",
            (project_id,),
        ).fetchall()
        return [self._request(row) for row in rows]

    def list_link_requests_of_team(self, team_id: str) -> list[LinkRequest]:
        """List the requests waiting on a team."""
        rows: list[tuple[str, str, str, str, int, int]] = self._connection.execute(
            "SELECT team_id, project_id, access, requested_by, is_project_consented, is_team_consented "
            + "FROM link_requests WHERE team_id = ? ORDER BY project_id",
            (team_id,),
        ).fetchall()
        return [self._request(row) for row in rows]

    def save_link_request(self, request: LinkRequest) -> None:
        """Add a request, or replace the one between the same team and project."""
        self._connection.execute(
            "INSERT INTO link_requests "
            + "(team_id, project_id, access, requested_by, is_project_consented, is_team_consented) "
            + "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (team_id, project_id) DO UPDATE SET "
            + "access = excluded.access, requested_by = excluded.requested_by, "
            + "is_project_consented = excluded.is_project_consented, is_team_consented = excluded.is_team_consented",
            (
                request.team_id,
                request.project_id,
                request.access,
                request.requested_by,
                int(LinkSide.PROJECT in request.consented_sides),
                int(LinkSide.TEAM in request.consented_sides),
            ),
        )

    def delete_link_request(self, team_id: str, project_id: str) -> None:
        """Remove the request waiting between a team and a project."""
        self._connection.execute(
            "DELETE FROM link_requests WHERE team_id = ? AND project_id = ?", (team_id, project_id)
        )

    def _select_in(self, query: str, values: Collection[str]) -> list[_Row]:
        if not values:
            return []
        placeholders: str = ", ".join("?" for _ in values)
        return self._connection.execute(query.format(placeholders), tuple(values)).fetchall()

    @staticmethod
    def _member(row: _Row) -> Member:
        return Member(row[0], row[1], row[2])

    @staticmethod
    def _membership(row: _Row) -> TeamMembership:
        return TeamMembership(row[0], row[1], row[2])

    @staticmethod
    def _project_membership(row: _Row) -> ProjectMembership:
        return ProjectMembership(row[0], row[1], row[2])

    @staticmethod
    def _link(row: _Row) -> TeamProjectLink:
        return TeamProjectLink(row[0], row[1], row[2])

    @staticmethod
    def _request(row: tuple[str, str, str, str, int, int]) -> LinkRequest:
        sides: set[LinkSide] = set()
        if row[4]:
            sides.add(LinkSide.PROJECT)
        if row[5]:
            sides.add(LinkSide.TEAM)
        return LinkRequest(row[0], row[1], row[2], row[3], frozenset(sides))
