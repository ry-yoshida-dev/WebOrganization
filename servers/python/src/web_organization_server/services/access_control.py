"""Who may do what in the organization."""

from ..access_model import AccessModel
from ..models import (
    LinkSide,
    Member,
    MemberRole,
    OrganizationCapability,
    Project,
    Team,
    TeamMembership,
    TeamProjectLink,
)
from ..organization_error import OrganizationError
from ..organization_error_code import OrganizationErrorCode
from ..storage import OrganizationRecords


class AccessControl:
    """Who may do what in the organization, read from the records of one transaction.

    Administrators may do everything. Members named as managers of a project hold every capability on it; other
    members hold what the access model grants them through the teams linked to it. A team is answered for by the
    members whose role gives ``MANAGE_TEAM``.

    Parameters
    ----------
    model : AccessModel
        Capabilities, team roles and link accesses.
    """

    def __init__(self, model: AccessModel) -> None:
        self._model: AccessModel = model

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
        """Tell whether a member answers for a team: one whose role gives ``MANAGE_TEAM``, or an administrator."""
        if member.role is MemberRole.ADMINISTRATOR:
            return True
        membership: TeamMembership | None = records.find_team_membership(team_id, member.account_id)
        return membership is not None and self._model.is_leading_role(membership.role)

    def require_team_leader(self, records: OrganizationRecords, member: Member, team_id: str) -> None:
        """Refuse members who do not answer for a team.

        Raises
        ------
        OrganizationError
            ``FORBIDDEN`` when the member neither has a role giving ``MANAGE_TEAM`` in it nor is an administrator.
        """
        if not self.is_team_leader(records, member, team_id):
            raise OrganizationError(OrganizationErrorCode.FORBIDDEN)

    def project_capabilities(self, records: OrganizationRecords, member: Member, project_id: str) -> frozenset[str]:
        """Find the capabilities a member holds on a project.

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
        frozenset[str]
            The capabilities, empty when the member may do nothing with it.
        """
        if member.role is MemberRole.ADMINISTRATOR or member.account_id in records.list_project_managers(project_id):
            return self._model.project_capabilities
        roles: dict[str, str] = self._roles_of(records, member)
        held: set[str] = set()
        for link in records.list_links_of_project(project_id):
            role: str | None = roles.get(link.team_id)
            if role is not None:
                held |= self._model.grant(role, link.access)
        return frozenset(held)

    def projects_capabilities(self, records: OrganizationRecords, member: Member) -> dict[str, frozenset[str]]:
        """Find every project a member may use, with the capabilities held on each.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        member : Member
            The member.

        Returns
        -------
        dict[str, frozenset[str]]
            The capabilities, never empty, by project.
        """
        everything: frozenset[str] = self._model.project_capabilities
        if member.role is MemberRole.ADMINISTRATOR:
            return {project.project_id: everything for project in records.list_projects()}
        held: dict[str, frozenset[str]] = {
            project_id: everything for project_id in records.list_projects_managed_by(member.account_id)
        }
        roles: dict[str, str] = self._roles_of(records, member)
        links: list[TeamProjectLink] = records.list_links_of_teams(roles.keys())
        for link in links:
            granted: frozenset[str] = self._model.grant(roles[link.team_id], link.access)
            if granted:
                held[link.project_id] = held.get(link.project_id, frozenset()) | granted
        return held

    def require_visible_project(self, records: OrganizationRecords, member: Member, project_id: str) -> frozenset[str]:
        """Refuse members who may do nothing with a project, telling them it does not exist.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        member : Member
            The member.
        project_id : str
            Identifier of the project, which must exist.

        Returns
        -------
        frozenset[str]
            The capabilities the member holds on it, never empty.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when the member holds no capability on it.
        """
        held: frozenset[str] = self.project_capabilities(records, member, project_id)
        if not held:
            raise OrganizationError(OrganizationErrorCode.PROJECT_NOT_FOUND)
        return held

    def require_project_capability(
        self, records: OrganizationRecords, member: Member, project_id: str, needed: str
    ) -> frozenset[str]:
        """Refuse members who do not hold a capability on a project.

        A member who may do nothing with it is told it does not exist, so that its existence is not given away.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        member : Member
            The member.
        project_id : str
            Identifier of the project, which must exist.
        needed : str
            Capability needed.

        Returns
        -------
        frozenset[str]
            The capabilities the member holds on it.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when the member may do nothing with it, and ``FORBIDDEN`` without the capability.
        """
        held: frozenset[str] = self.require_visible_project(records, member, project_id)
        if needed not in held:
            raise OrganizationError(OrganizationErrorCode.FORBIDDEN)
        return held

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
        if OrganizationCapability.MANAGE_PROJECT in self.project_capabilities(records, member, project_id):
            sides.add(LinkSide.PROJECT)
        if self.is_team_leader(records, member, team_id):
            sides.add(LinkSide.TEAM)
        return frozenset(sides)

    @staticmethod
    def _roles_of(records: OrganizationRecords, member: Member) -> dict[str, str]:
        return {
            membership.team_id: membership.role for membership in records.list_memberships_of_member(member.account_id)
        }
