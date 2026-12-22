"""Projects, their managers, and what members may do with them."""

from uuid import uuid4

from ..models import (
    LinkRequest,
    Member,
    OrganizationCapability,
    Project,
    ProjectAccess,
    ProjectDetail,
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

    Every project keeps someone to manage it: a member named as its manager, or a team linked with an access giving
    ``MANAGE_PROJECT``.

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
            Team to create it under, linked with the access model's ``owner_link_access``, or None to name the actor
            as its manager.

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
            else:
                owner_access: str = self._policy.access_model.owner_link_access
                self._access.require_team(records, owner_team_id)
                self._access.require_team_leader(records, actor, owner_team_id)
                self._rules.check_link_limits(records, owner_team_id, project.project_id, owner_access, None)
                records.save_project(project)
                records.save_link(TeamProjectLink(owner_team_id, project.project_id, owner_access))
            return ProjectSummary(project, self._access.project_capabilities(records, actor, project.project_id))

    def list(self, actor_id: str) -> list[ProjectSummary]:
        """List the projects the actor may use, by name, or every project when the policy opens the list.

        Raises
        ------
        OrganizationError
            ``NOT_A_MEMBER`` when the actor has not joined.
        """
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            held: dict[str, frozenset[str]] = self._access.projects_capabilities(records, actor)
            projects: list[Project] = records.list_projects()
        summaries: list[ProjectSummary] = [
            ProjectSummary(project, held.get(project.project_id, frozenset())) for project in projects
        ]
        if self._policy.is_project_list_open:
            return summaries
        return [summary for summary in summaries if summary.capabilities]

    def get(self, actor_id: str, project_id: str) -> ProjectDetail:
        """Read a project with its managers, links and requests, as a member holding some capability on it.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may do nothing with it.
        """
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            project: Project = self._access.require_project(records, project_id)
            held: frozenset[str] = self._access.require_visible_project(records, actor, project_id)
            managers: dict[str, Member] = records.find_members(records.list_project_managers(project_id))
            links: list[TeamProjectLink] = records.list_links_of_project(project_id)
            requests: list[LinkRequest] = records.list_link_requests_of_project(project_id)
            team_ids: set[str] = {link.team_id for link in links} | {request.team_id for request in requests}
            return ProjectDetail(project, held, list(managers.values()), links, requests, records.find_teams(team_ids))

    def rename(self, actor_id: str, project_id: str, name: str) -> ProjectSummary:
        """Rename a project, as one of its managers.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may do nothing with it, ``FORBIDDEN``
            when the actor does not manage it, and ``INVALID_NAME`` for an unusable name.
        """
        renamed: Project = Project(project_id, self._names.normalize(name))
        with self._store.transaction() as records:
            held: frozenset[str] = self._require_manager(records, actor_id, project_id)
            records.save_project(renamed)
        return ProjectSummary(renamed, held)

    def delete(self, actor_id: str, project_id: str) -> None:
        """Delete a project, as one of its managers, with its managers, links and requests.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may do nothing with it, and
            ``FORBIDDEN`` when the actor does not manage it.
        """
        with self._store.transaction() as records:
            self._require_manager(records, actor_id, project_id)
            records.delete_project(project_id)

    def add_manager(self, actor_id: str, project_id: str, account_id: str) -> None:
        """Name a member as a manager of a project, as one of its managers.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may do nothing with it, ``FORBIDDEN``
            when the actor does not manage it, and ``MEMBER_NOT_FOUND`` when the account has not joined.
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
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may do nothing with it, ``FORBIDDEN``
            when the actor may not remove the manager, ``MEMBER_NOT_FOUND`` when the member is not named as a
            manager, and ``LAST_PROJECT_MANAGER`` when nobody else would manage it.
        """
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            self._access.require_project(records, project_id)
            if actor_id == account_id:
                self._access.require_visible_project(records, actor, project_id)
            else:
                self._access.require_project_capability(
                    records, actor, project_id, OrganizationCapability.MANAGE_PROJECT
                )
            if account_id not in records.list_project_managers(project_id):
                raise OrganizationError(OrganizationErrorCode.MEMBER_NOT_FOUND)
            self._rules.ensure_manager_remains(records, project_id, without_manager=account_id)
            records.delete_project_manager(project_id, account_id)

    def capabilities_of(self, account_id: str, project_id: str) -> frozenset[str]:
        """Find the capabilities an account holds on a project, for the application's own checks.

        Parameters
        ----------
        account_id : str
            Account asking.
        project_id : str
            Identifier of the project.

        Returns
        -------
        frozenset[str]
            The capabilities, empty when the account may do nothing, has not joined, or there is no such project.
        """
        with self._store.transaction() as records:
            member: Member | None = records.find_member(account_id)
            if member is None or records.find_project(project_id) is None:
                return frozenset()
            return self._access.project_capabilities(records, member, project_id)

    def require_access(self, account_id: str, project_id: str, needed: str) -> ProjectAccess:
        """Refuse an account that does not hold a capability on a project.

        Parameters
        ----------
        account_id : str
            Account asking.
        project_id : str
            Identifier of the project.
        needed : str
            Capability needed.

        Returns
        -------
        ProjectAccess
            The capabilities the account holds.

        Raises
        ------
        OrganizationError
            ``NOT_A_MEMBER`` when the account has not joined, ``PROJECT_NOT_FOUND`` when there is no such project or
            the account may do nothing with it, and ``FORBIDDEN`` without the capability.
        """
        with self._store.transaction() as records:
            member: Member = self._access.require_member(records, account_id)
            self._access.require_project(records, project_id)
            held: frozenset[str] = self._access.require_project_capability(records, member, project_id, needed)
        return ProjectAccess(account_id, project_id, held)

    def _require_manager(self, records: OrganizationRecords, actor_id: str, project_id: str) -> frozenset[str]:
        actor: Member = self._access.require_member(records, actor_id)
        self._access.require_project(records, project_id)
        return self._access.require_project_capability(
            records, actor, project_id, OrganizationCapability.MANAGE_PROJECT
        )
