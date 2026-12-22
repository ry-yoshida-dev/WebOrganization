"""Who may do what in the organization."""

from ..access_model import AccessModel
from ..models import (
    LinkSide,
    Member,
    OrganizationCapability,
    Project,
    ProjectMembership,
    Team,
    TeamMembership,
    TeamProjectLink,
)
from ..organization_error import OrganizationError
from ..organization_error_code import OrganizationErrorCode
from ..storage import OrganizationRecords


class AccessControl:
    """Who may do what in the organization, read from the records of one transaction.

    A member holds in the organization what their organization role gives, in a team what their team role gives,
    and on a project what their project role gives and what each linked team grants them. Members overseeing teams
    or projects hold everything in every one of them.

    Parameters
    ----------
    model : AccessModel
        Capabilities and the roles giving them.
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

    def organization_capabilities(self, member: Member) -> frozenset[str]:
        """Find the capabilities a member holds in the whole organization, from their organization role."""
        return self._model.organization_role_capabilities(member.role)

    def require_organization_capability(self, member: Member, needed: str) -> frozenset[str]:
        """Refuse members who do not hold a capability in the whole organization.

        Parameters
        ----------
        member : Member
            The member.
        needed : str
            Capability needed.

        Returns
        -------
        frozenset[str]
            The capabilities the member holds in the organization.

        Raises
        ------
        OrganizationError
            ``FORBIDDEN`` without the capability.
        """
        held: frozenset[str] = self.organization_capabilities(member)
        if needed not in held:
            raise OrganizationError(OrganizationErrorCode.FORBIDDEN)
        return held

    def team_capabilities(self, records: OrganizationRecords, member: Member, team_id: str) -> frozenset[str]:
        """Find the capabilities a member's place in a team gives, everything a team role may give for overseers.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        member : Member
            The member.
        team_id : str
            Identifier of the team.

        Returns
        -------
        frozenset[str]
            The capabilities, empty for members outside the team.
        """
        if OrganizationCapability.OVERSEE_TEAMS in self.organization_capabilities(member):
            return self._model.all_team_role_capabilities
        membership: TeamMembership | None = records.find_team_membership(team_id, member.account_id)
        return frozenset() if membership is None else self._model.team_role_capabilities(membership.role)

    def require_team_capability(
        self, records: OrganizationRecords, member: Member, team_id: str, needed: str
    ) -> frozenset[str]:
        """Refuse members who do not hold a capability in a team.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        member : Member
            The member.
        team_id : str
            Identifier of the team, which must exist.
        needed : str
            Capability needed.

        Returns
        -------
        frozenset[str]
            The capabilities the member's place in the team gives.

        Raises
        ------
        OrganizationError
            ``FORBIDDEN`` without the capability.
        """
        held: frozenset[str] = self.team_capabilities(records, member, team_id)
        if needed not in held:
            raise OrganizationError(OrganizationErrorCode.FORBIDDEN)
        return held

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
        if OrganizationCapability.OVERSEE_PROJECTS in self.organization_capabilities(member):
            return self._model.all_project_capabilities
        held: set[str] = set()
        direct: ProjectMembership | None = records.find_project_membership(project_id, member.account_id)
        if direct is not None:
            held |= self._model.project_role_capabilities(direct.role)
        roles: dict[str, str] = self._team_roles_of(records, member)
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
        if OrganizationCapability.OVERSEE_PROJECTS in self.organization_capabilities(member):
            everything: frozenset[str] = self._model.all_project_capabilities
            return {project.project_id: everything for project in records.list_projects()}
        held: dict[str, frozenset[str]] = {}
        for membership in records.list_project_memberships_of_member(member.account_id):
            given: frozenset[str] = self._model.project_role_capabilities(membership.role)
            if given:
                held[membership.project_id] = given
        roles: dict[str, str] = self._team_roles_of(records, member)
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
            The project when the member holds ``ANSWER_PROJECT_LINKS`` on it, and the team when the member holds
            ``ANSWER_TEAM_LINKS`` in it.
        """
        sides: set[LinkSide] = set()
        if OrganizationCapability.ANSWER_PROJECT_LINKS in self.project_capabilities(records, member, project_id):
            sides.add(LinkSide.PROJECT)
        if OrganizationCapability.ANSWER_TEAM_LINKS in self.team_capabilities(records, member, team_id):
            sides.add(LinkSide.TEAM)
        return frozenset(sides)

    @staticmethod
    def require_within(held: frozenset[str], given: frozenset[str]) -> None:
        """Refuse to give, or take from someone, more than the actor holds.

        Parameters
        ----------
        held : frozenset[str]
            Capabilities the actor holds where the role applies.
        given : frozenset[str]
            Capabilities of the role given, or of the role the member acted upon plays.

        Raises
        ------
        OrganizationError
            ``FORBIDDEN`` when the role gives something the actor does not hold.
        """
        if not given <= held:
            raise OrganizationError(OrganizationErrorCode.FORBIDDEN)

    @staticmethod
    def _team_roles_of(records: OrganizationRecords, member: Member) -> dict[str, str]:
        return {
            membership.team_id: membership.role for membership in records.list_memberships_of_member(member.account_id)
        }
