"""Who may do what in the organization."""

from ..models import (
    LinkSide,
    Member,
    MemberRole,
    Project,
    ProjectPermission,
    Team,
    TeamMembership,
    TeamProjectLink,
    TeamRole,
)
from ..organization_error import OrganizationError
from ..organization_error_code import OrganizationErrorCode
from ..storage import OrganizationRecords


class AccessControl:
    """Who may do what in the organization, read from the records of one transaction.

    Administrators may do everything. A project is managed by the members named as its managers and by the leaders
    of the teams linked to it with ``MANAGE``; other members of linked teams get what their role allows of the
    link's access. A team is answered for by its leaders.
    """

    def require_member(self, records: OrganizationRecords, account_id: str) -> Member:
        """Find the member an account belongs to.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        account_id : str
            Account acting.

        Returns
        -------
        Member
            The member.

        Raises
        ------
        OrganizationError
            ``NOT_A_MEMBER`` when the account has not joined.
        """
        member: Member | None = records.find_member(account_id)
        if member is None:
            raise OrganizationError(OrganizationErrorCode.NOT_A_MEMBER)
        return member

    def require_other_member(self, records: OrganizationRecords, account_id: str) -> Member:
        """Find a member acted upon.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        account_id : str
            Account of the member.

        Returns
        -------
        Member
            The member.

        Raises
        ------
        OrganizationError
            ``MEMBER_NOT_FOUND`` when the account has not joined.
        """
        member: Member | None = records.find_member(account_id)
        if member is None:
            raise OrganizationError(OrganizationErrorCode.MEMBER_NOT_FOUND)
        return member

    def require_team(self, records: OrganizationRecords, team_id: str) -> Team:
        """Find a team.

        Raises
        ------
        OrganizationError
            ``TEAM_NOT_FOUND`` when there is none.
        """
        team: Team | None = records.find_team(team_id)
        if team is None:
            raise OrganizationError(OrganizationErrorCode.TEAM_NOT_FOUND)
        return team

    def require_project(self, records: OrganizationRecords, project_id: str) -> Project:
        """Find a project.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is none.
        """
        project: Project | None = records.find_project(project_id)
        if project is None:
            raise OrganizationError(OrganizationErrorCode.PROJECT_NOT_FOUND)
        return project

    def require_administrator(self, member: Member) -> None:
        """Refuse members other than administrators.

        Raises
        ------
        OrganizationError
            ``FORBIDDEN`` when the member is not an administrator.
        """
        if member.role is not MemberRole.ADMINISTRATOR:
            raise OrganizationError(OrganizationErrorCode.FORBIDDEN)

    def is_team_leader(self, records: OrganizationRecords, member: Member, team_id: str) -> bool:
        """Tell whether a member answers for a team: one of its leaders, or an administrator."""
        if member.role is MemberRole.ADMINISTRATOR:
            return True
        membership: TeamMembership | None = records.find_team_membership(team_id, member.account_id)
        return membership is not None and membership.role is TeamRole.LEADER

    def require_team_leader(self, records: OrganizationRecords, member: Member, team_id: str) -> None:
        """Refuse members who do not answer for a team.

        Raises
        ------
        OrganizationError
            ``FORBIDDEN`` when the member is neither one of its leaders nor an administrator.
        """
        if not self.is_team_leader(records, member, team_id):
            raise OrganizationError(OrganizationErrorCode.FORBIDDEN)

    def project_permission(
        self, records: OrganizationRecords, member: Member, project_id: str
    ) -> ProjectPermission | None:
        """Find what a member may do with a project.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        member : Member
            The member.
        project_id : str
            Identifier of the project.

        Returns
        -------
        ProjectPermission | None
            The most the member may do, or None when nothing.
        """
        if member.role is MemberRole.ADMINISTRATOR or member.account_id in records.list_project_managers(project_id):
            return ProjectPermission.MANAGE
        roles: dict[str, TeamRole] = {
            membership.team_id: membership.role for membership in records.list_memberships_of_member(member.account_id)
        }
        return self._highest_granted(roles, records.list_links_of_project(project_id))

    def project_permissions(self, records: OrganizationRecords, member: Member) -> dict[str, ProjectPermission]:
        """Find every project a member may use.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        member : Member
            The member.

        Returns
        -------
        dict[str, ProjectPermission]
            The most the member may do with each, by project.
        """
        if member.role is MemberRole.ADMINISTRATOR:
            return {project.project_id: ProjectPermission.MANAGE for project in records.list_projects()}
        permissions: dict[str, ProjectPermission] = {
            project_id: ProjectPermission.MANAGE for project_id in records.list_projects_managed_by(member.account_id)
        }
        roles: dict[str, TeamRole] = {
            membership.team_id: membership.role for membership in records.list_memberships_of_member(member.account_id)
        }
        for link in records.list_links_of_teams(roles.keys()):
            permissions[link.project_id] = self._higher(
                permissions.get(link.project_id), roles[link.team_id].grant(link.access)
            )
        return permissions

    def require_project_permission(
        self, records: OrganizationRecords, member: Member, project_id: str, needed: ProjectPermission
    ) -> ProjectPermission:
        """Refuse members who may not do enough with a project.

        A member who may do nothing with it is told it does not exist, so that its existence is not given away.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        member : Member
            The member.
        project_id : str
            Identifier of the project, which must exist.
        needed : ProjectPermission
            Least needed.

        Returns
        -------
        ProjectPermission
            The most the member may do.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when the member may do nothing with it, and ``FORBIDDEN`` when not enough.
        """
        permission: ProjectPermission | None = self.project_permission(records, member, project_id)
        if permission is None:
            raise OrganizationError(OrganizationErrorCode.PROJECT_NOT_FOUND)
        if not permission.includes(needed):
            raise OrganizationError(OrganizationErrorCode.FORBIDDEN)
        return permission

    def sides_of(
        self, records: OrganizationRecords, member: Member, team_id: str, project_id: str
    ) -> frozenset[LinkSide]:
        """Find the sides of a link a member answers for.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        member : Member
            The member.
        team_id : str
            Identifier of the team.
        project_id : str
            Identifier of the project.

        Returns
        -------
        frozenset[LinkSide]
            The project when the member manages it, and the team when the member leads it.
        """
        sides: set[LinkSide] = set()
        if self.project_permission(records, member, project_id) is ProjectPermission.MANAGE:
            sides.add(LinkSide.PROJECT)
        if self.is_team_leader(records, member, team_id):
            sides.add(LinkSide.TEAM)
        return frozenset(sides)

    def _highest_granted(self, roles: dict[str, TeamRole], links: list[TeamProjectLink]) -> ProjectPermission | None:
        highest: ProjectPermission | None = None
        for link in links:
            role: TeamRole | None = roles.get(link.team_id)
            if role is not None:
                highest = self._higher(highest, role.grant(link.access))
        return highest

    @staticmethod
    def _higher(current: ProjectPermission | None, candidate: ProjectPermission) -> ProjectPermission:
        return candidate if current is None or candidate.includes(current) else current
