"""Rules every change to the organization must keep."""

from collections.abc import Collection

from ..access_model import AccessModel
from ..models import Member, TeamProjectLink
from ..organization_error import OrganizationError
from ..organization_error_code import OrganizationErrorCode
from ..organization_policy import OrganizationPolicy
from ..storage import OrganizationRecords


class OrganizationRules:
    """Rules every change to the organization must keep, checked before the change is written.

    The organization keeps a member in an administrative role, every team a member in a leading role, and every
    project a member in a managing role or a team linked with a managing access; links stay within the limits of
    the policy.

    Parameters
    ----------
    policy : OrganizationPolicy
        How the organization is run.
    """

    def __init__(self, policy: OrganizationPolicy) -> None:
        self._policy: OrganizationPolicy = policy

    def ensure_leader_remains(self, records: OrganizationRecords, team_id: str, account_id: str) -> None:
        """Refuse to take away the last member of a team playing a leading role.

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
        without_member: str | None = None,
        without_teams: Collection[str] = (),
    ) -> None:
        """Refuse to leave a project with nobody to manage it.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        project_id : str
            Identifier of the project.
        without_member : str | None
            Account that would stop playing a managing project role in it, if any.
        without_teams : Collection[str]
            Teams that would stop being linked to it with a managing access.

        Raises
        ------
        OrganizationError
            ``LAST_PROJECT_MANAGER`` when neither a member in a managing role nor a managing team would be left.
        """
        model: AccessModel = self._policy.access_model
        for membership in records.list_project_memberships(project_id):
            if membership.account_id != without_member and model.is_managing_project_role(membership.role):
                return
        for link in records.list_links_of_project(project_id):
            if model.is_managing_access(link.access) and link.team_id not in without_teams:
                return
        raise OrganizationError(OrganizationErrorCode.LAST_PROJECT_MANAGER)

    def ensure_administrator_remains(self, records: OrganizationRecords, member: Member) -> None:
        """Refuse to take away the last member playing an administrative organization role.

        Parameters
        ----------
        records : OrganizationRecords
            Records to read.
        member : Member
            Member who would stop playing their present role.

        Raises
        ------
        OrganizationError
            ``LAST_ADMINISTRATOR`` when the member is the only one in an administrative role.
        """
        model: AccessModel = self._policy.access_model
        if not model.is_administrative_role(member.role):
            return
        administrative: list[str] = [role for role in model.organization_roles if model.is_administrative_role(role)]
        if records.count_members_with_roles(administrative) <= 1:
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
