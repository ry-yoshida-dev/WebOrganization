"""Projects, their managers, and what members may do with them."""

from uuid import uuid4

from ..models import (
    LinkRequest,
    Member,
    Project,
    ProjectAccess,
    ProjectDetail,
    ProjectPermission,
    ProjectSummary,
    TeamProjectLink,
)
from ..organization_error import OrganizationError
from ..organization_error_code import OrganizationErrorCode
from ..organization_policy import OrganizationPolicy
from ..storage import OrganizationRecords, OrganizationStore
from .access_control import AccessControl
from .name_rule import NameRule
from .organization_rules import OrganizationRules


class ProjectService:
    """Projects, their managers, and what members may do with them.

    Every project keeps someone to manage it: a member named as its manager, or a team linked with ``MANAGE``.

    Parameters
    ----------
    store : OrganizationStore
        Where the organization is kept.
    policy : OrganizationPolicy
        How the organization is run.
    access : AccessControl
        Who may do what.
    rules : OrganizationRules
        Rules every change must keep.
    names : NameRule
        Checking of names.
    """

    def __init__(
        self,
        store: OrganizationStore,
        policy: OrganizationPolicy,
        access: AccessControl,
        rules: OrganizationRules,
        names: NameRule,
    ) -> None:
        self._store: OrganizationStore = store
        self._policy: OrganizationPolicy = policy
        self._access: AccessControl = access
        self._rules: OrganizationRules = rules
        self._names: NameRule = names

    def create(self, actor_id: str, name: str, owner_team_id: str | None = None) -> ProjectSummary:
        """Create a project, managed by the member creating it or by a team the member leads.

        Parameters
        ----------
        actor_id : str
            Account acting.
        name : str
            Name of the project.
        owner_team_id : str | None
            Team to create it under, linked with ``MANAGE``, or None to name the actor as its manager.

        Returns
        -------
        ProjectSummary
            The project created, with what the actor may do with it.

        Raises
        ------
        OrganizationError
            ``FORBIDDEN`` when the policy keeps the actor from creating projects or the actor does not lead the
            team, ``OWNER_TEAM_REQUIRED`` when the policy needs a team, ``TEAM_NOT_FOUND`` for an unknown team,
            ``LINK_LIMIT_REACHED`` when the team may not take another project, and ``INVALID_NAME`` for an unusable
            name.
        """
        project: Project = Project(uuid4().hex, self._names.normalize(name))
        if owner_team_id is None and self._policy.is_owner_team_required:
            raise OrganizationError(OrganizationErrorCode.OWNER_TEAM_REQUIRED)
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            if not actor.role.includes(self._policy.project_creator_role):
                raise OrganizationError(OrganizationErrorCode.FORBIDDEN)
            if owner_team_id is None:
                records.save_project(project)
                records.add_project_manager(project.project_id, actor_id)
                return ProjectSummary(project, ProjectPermission.MANAGE)
            self._access.require_team(records, owner_team_id)
            self._access.require_team_leader(records, actor, owner_team_id)
            self._rules.check_link_limits(records, owner_team_id, project.project_id, ProjectPermission.MANAGE, None)
            records.save_project(project)
            records.save_link(TeamProjectLink(owner_team_id, project.project_id, ProjectPermission.MANAGE))
        return ProjectSummary(project, ProjectPermission.MANAGE)

    def list(self, actor_id: str) -> list[ProjectSummary]:
        """List the projects the actor may use, by name, or every project when the policy opens the list.

        Raises
        ------
        OrganizationError
            ``NOT_A_MEMBER`` when the actor has not joined.
        """
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            permissions: dict[str, ProjectPermission] = self._access.project_permissions(records, actor)
            projects: list[Project] = records.list_projects()
        summaries: list[ProjectSummary] = [
            ProjectSummary(project, permissions.get(project.project_id)) for project in projects
        ]
        if self._policy.is_project_list_open:
            return summaries
        return [summary for summary in summaries if summary.permission is not None]

    def get(self, actor_id: str, project_id: str) -> ProjectDetail:
        """Read a project with its managers, links and requests, as a member who may view it.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may not view it.
        """
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            project: Project = self._access.require_project(records, project_id)
            permission: ProjectPermission = self._access.require_project_permission(
                records, actor, project_id, ProjectPermission.VIEW
            )
            managers: dict[str, Member] = records.find_members(records.list_project_managers(project_id))
            links: list[TeamProjectLink] = records.list_links_of_project(project_id)
            requests: list[LinkRequest] = records.list_link_requests_of_project(project_id)
            team_ids: set[str] = {link.team_id for link in links} | {request.team_id for request in requests}
            return ProjectDetail(
                project, permission, list(managers.values()), links, requests, records.find_teams(team_ids)
            )

    def rename(self, actor_id: str, project_id: str, name: str) -> ProjectSummary:
        """Rename a project, as one of its managers.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may not view it, ``FORBIDDEN`` when the
            actor does not manage it, and ``INVALID_NAME`` for an unusable name.
        """
        renamed: Project = Project(project_id, self._names.normalize(name))
        with self._store.transaction() as records:
            self._require_manager(records, actor_id, project_id)
            records.save_project(renamed)
        return ProjectSummary(renamed, ProjectPermission.MANAGE)

    def delete(self, actor_id: str, project_id: str) -> None:
        """Delete a project, as one of its managers, with its managers, links and requests.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may not view it, and ``FORBIDDEN`` when
            the actor does not manage it.
        """
        with self._store.transaction() as records:
            self._require_manager(records, actor_id, project_id)
            records.delete_project(project_id)

    def add_manager(self, actor_id: str, project_id: str, account_id: str) -> None:
        """Name a member as a manager of a project, as one of its managers.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may not view it, ``FORBIDDEN`` when the
            actor does not manage it, and ``MEMBER_NOT_FOUND`` when the account has not joined.
        """
        with self._store.transaction() as records:
            self._require_manager(records, actor_id, project_id)
            self._access.require_other_member(records, account_id)
            records.add_project_manager(project_id, account_id)

    def remove_manager(self, actor_id: str, project_id: str, account_id: str) -> None:
        """Stop naming a member as a manager: managers remove anyone, and members step down by themselves.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may not view it, ``FORBIDDEN`` when the
            actor may not remove the manager, ``MEMBER_NOT_FOUND`` when the member is not named as a manager, and
            ``LAST_PROJECT_MANAGER`` when nobody else would manage it.
        """
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            self._access.require_project(records, project_id)
            needed: ProjectPermission = ProjectPermission.VIEW if actor_id == account_id else ProjectPermission.MANAGE
            self._access.require_project_permission(records, actor, project_id, needed)
            if account_id not in records.list_project_managers(project_id):
                raise OrganizationError(OrganizationErrorCode.MEMBER_NOT_FOUND)
            self._rules.ensure_manager_remains(records, project_id, without_manager=account_id)
            records.delete_project_manager(project_id, account_id)

    def permission_of(self, account_id: str, project_id: str) -> ProjectPermission | None:
        """Find what an account may do with a project, for the application's own checks.

        Parameters
        ----------
        account_id : str
            Account asking.
        project_id : str
            Identifier of the project.

        Returns
        -------
        ProjectPermission | None
            The most the account may do, or None when nothing, it has not joined, or there is no such project.
        """
        with self._store.transaction() as records:
            member: Member | None = records.find_member(account_id)
            if member is None or records.find_project(project_id) is None:
                return None
            return self._access.project_permission(records, member, project_id)

    def require_access(self, account_id: str, project_id: str, needed: ProjectPermission) -> ProjectAccess:
        """Refuse an account that may not do enough with a project.

        Parameters
        ----------
        account_id : str
            Account asking.
        project_id : str
            Identifier of the project.
        needed : ProjectPermission
            Least needed.

        Returns
        -------
        ProjectAccess
            What the account may do.

        Raises
        ------
        OrganizationError
            ``NOT_A_MEMBER`` when the account has not joined, ``PROJECT_NOT_FOUND`` when there is no such project or
            the account may do nothing with it, and ``FORBIDDEN`` when it may not do enough.
        """
        with self._store.transaction() as records:
            member: Member = self._access.require_member(records, account_id)
            self._access.require_project(records, project_id)
            permission: ProjectPermission = self._access.require_project_permission(records, member, project_id, needed)
        return ProjectAccess(account_id, project_id, permission)

    def _require_manager(self, records: OrganizationRecords, actor_id: str, project_id: str) -> None:
        actor: Member = self._access.require_member(records, actor_id)
        self._access.require_project(records, project_id)
        self._access.require_project_permission(records, actor, project_id, ProjectPermission.MANAGE)
