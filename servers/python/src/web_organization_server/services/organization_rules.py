"""Rules every change to the organization must keep."""

from collections.abc import Collection

from ..models import MemberRole, TeamProjectLink
from ..organization_error import OrganizationError
from ..organization_error_code import OrganizationErrorCode
from ..organization_policy import OrganizationPolicy
from ..storage import OrganizationRecords


class OrganizationRules:
    """Rules every change to the organization must keep, checked before the change is written.

    Every team keeps a member whose role gives ``MANAGE_TEAM``, every project keeps someone to manage it, the
    organization keeps an administrator, and links stay within the limits of the policy.

    Parameters
    ----------
    policy : OrganizationPolicy
        How the organization is run.
    """

    def __init__(self, policy: OrganizationPolicy) -> None:
        self._policy: OrganizationPolicy = policy

    def ensure_leader_remains(self, records: OrganizationRecords, team_id: str, account_id: str) -> None:
        """Refuse to take away the last member of a team whose role gives ``MANAGE_TEAM``.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        team_id : str
            Identifier of the team.
        account_id : str
            Leader who would stop leading it.

        Raises
        ------
        OrganizationError
            ``LAST_TEAM_LEADER`` when no other member leads it.
        """
        leaders: list[str] = [
            membership.account_id
            for membership in records.list_team_memberships(team_id)
            if self._policy.access_model.is_leading_role(membership.role)
        ]
        if leaders == [account_id]:
            raise OrganizationError(OrganizationErrorCode.LAST_TEAM_LEADER)

    def ensure_manager_remains(
        self,
        records: OrganizationRecords,
        project_id: str,
        without_manager: str | None = None,
        without_teams: Collection[str] = (),
    ) -> None:
        """Refuse to leave a project with nobody to manage it.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        project_id : str
            Identifier of the project.
        without_manager : str | None
            Account that would stop being named as its manager, if any.
        without_teams : Collection[str]
            Teams that would stop managing it.

        Raises
        ------
        OrganizationError
            ``LAST_PROJECT_MANAGER`` when neither a named manager nor a managing team would be left.
        """
        managers: set[str] = set(records.list_project_managers(project_id))
        if without_manager is not None:
            managers.discard(without_manager)
        if managers:
            return
        for link in records.list_links_of_project(project_id):
            if self._policy.access_model.is_managing_access(link.access) and link.team_id not in without_teams:
                return
        raise OrganizationError(OrganizationErrorCode.LAST_PROJECT_MANAGER)

    def ensure_administrator_remains(self, records: OrganizationRecords, role: MemberRole) -> None:
        """Refuse to take away the last administrator.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        role : MemberRole
            Present role of the member who would stop being an administrator.

        Raises
        ------
        OrganizationError
            ``LAST_ADMINISTRATOR`` when the member is the only administrator.
        """
        if role is MemberRole.ADMINISTRATOR and records.count_members_with_role(MemberRole.ADMINISTRATOR) <= 1:
            raise OrganizationError(OrganizationErrorCode.LAST_ADMINISTRATOR)

    def check_link_limits(
        self,
        records: OrganizationRecords,
        team_id: str,
        project_id: str,
        access: str,
        existing: TeamProjectLink | None,
    ) -> None:
        """Refuse a link the limits of the policy do not leave room for.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        team_id : str
            Identifier of the team.
        project_id : str
            Identifier of the project.
        access : str
            Link access the link would give.
        existing : TeamProjectLink | None
            Link already between them, if any.

        Raises
        ------
        OrganizationError
            ``LINK_LIMIT_REACHED`` when either side, or the managing teams of the project, would go over a limit.
        """
        project_links: list[TeamProjectLink] = records.list_links_of_project(project_id)
        if existing is None:
            max_teams: int | None = self._policy.max_teams_per_project
            max_projects: int | None = self._policy.max_projects_per_team
            if max_teams is not None and len(project_links) >= max_teams:
                raise OrganizationError(OrganizationErrorCode.LINK_LIMIT_REACHED)
            if max_projects is not None and len(records.list_links_of_teams([team_id])) >= max_projects:
                raise OrganizationError(OrganizationErrorCode.LINK_LIMIT_REACHED)
        max_managing: int | None = self._policy.max_managing_teams_per_project
        is_managing: bool = self._policy.access_model.is_managing_access(access)
        is_new_manager: bool = existing is None or not self._policy.access_model.is_managing_access(existing.access)
        if is_managing and is_new_manager and max_managing is not None:
            managing: int = sum(
                1 for link in project_links if self._policy.access_model.is_managing_access(link.access)
            )
            if managing >= max_managing:
                raise OrganizationError(OrganizationErrorCode.LINK_LIMIT_REACHED)
