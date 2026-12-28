"""Projects, their members, and what members may do with them."""

from uuid import uuid4

from ..access_model import AccessModel
from ..models import (
    LinkRequest,
    Member,
    OrganizationCapability,
    Project,
    ProjectAccess,
    ProjectDetail,
    ProjectMembership,
    ProjectSummary,
    TeamProjectLink,
)
from ..organization_error import OrganizationError
from ..organization_error_code import OrganizationErrorCode
from ..organization_policy import OrganizationPolicy
from ..storage import OrganizationRecords, OrganizationStore
from .access_control import AccessControl
from .name_normalizer import NameNormalizer
from .organization_rules import OrganizationRules


class ProjectService:
    """Projects, their members, and what members may do with them.

    Members take part in a project through the teams linked to it, or directly in a project role. Every project keeps
    someone to manage it: a member in a managing project role, or a team linked with a managing access. Nobody gives
    a project role holding more than they hold on the project, nor changes the role of a member holding more.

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
    names : NameNormalizer
        Checking of names.
    """

    def __init__(
        self,
        store: OrganizationStore,
        policy: OrganizationPolicy,
        access: AccessControl,
        rules: OrganizationRules,
        names: NameNormalizer,
    ) -> None:
        self._store: OrganizationStore = store
        self._policy: OrganizationPolicy = policy
        self._access: AccessControl = access
        self._rules: OrganizationRules = rules
        self._names: NameNormalizer = names

    def create(self, actor_id: str, name: str, owner_team_id: str | None = None) -> ProjectSummary:
        """Create a project, as a member holding ``CREATE_PROJECTS``, managed by them or by a team.

        Parameters
        ----------
        actor_id : str
            Account acting.
        name : str
            Name of the project.
        owner_team_id : str | None
            Team to create it under, linked with the access model's ``owner_link_access``, which needs
            ``ANSWER_TEAM_LINKS`` in it; or None to give the actor the access model's ``project_creator_role``.

        Returns
        -------
        ProjectSummary
            The project created, with what the actor may do with it.

        Raises
        ------
        OrganizationError
            ``FORBIDDEN`` when the actor does not hold ``CREATE_PROJECTS``, or ``ANSWER_TEAM_LINKS`` in the team,
            ``OWNER_TEAM_REQUIRED`` when the policy needs a team, ``TEAM_NOT_FOUND`` for an unknown team,
            ``LINK_LIMIT_REACHED`` when the team may not take another project, and ``INVALID_NAME`` for an unusable
            name.
        """
        project: Project = Project(uuid4().hex, self._names.normalize(name))
        if owner_team_id is None and self._policy.is_owner_team_required:
            raise OrganizationError(OrganizationErrorCode.OWNER_TEAM_REQUIRED)
        model: AccessModel = self._policy.access_model
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            self._access.require_organization_capability(actor, OrganizationCapability.CREATE_PROJECTS)
            if owner_team_id is None:
                records.save_project(project)
                records.save_project_membership(
                    ProjectMembership(project.project_id, actor_id, model.project_creator_role)
                )
            else:
                owner_access: str = model.owner_link_access
                self._access.require_team(records, owner_team_id)
                self._access.require_team_capability(
                    records, actor, owner_team_id, OrganizationCapability.ANSWER_TEAM_LINKS
                )
                self._rules.check_link_limits(records, owner_team_id, project.project_id, owner_access, None)
                records.save_project(project)
                records.save_link(TeamProjectLink(owner_team_id, project.project_id, owner_access))
            return ProjectSummary(project, self._access.project_capabilities(records, actor, project.project_id))

    def enroll(self, project_id: str, name: str, manager_id: str) -> Project:
        """Keep a project on behalf of the application, under its own identifier, without asking who acts.

        The way to bring in projects the application kept before, and those it creates itself after checking that
        the member asking holds ``CREATE_PROJECTS``, so that both name the project alike. The manager plays the
        access model's ``project_creator_role``. The policy's owner team requirement does not apply, since no team
        owns the project.

        Parameters
        ----------
        project_id : str
            Identifier the application names the project by.
        name : str
            Name of the project.
        manager_id : str
            Account of the member managing it.

        Returns
        -------
        Project
            The project kept.

        Raises
        ------
        ValueError
            If ``project_id`` is empty.
        OrganizationError
            ``INVALID_NAME`` for an unusable name, ``MEMBER_NOT_FOUND`` when the manager has not joined, and
            ``PROJECT_EXISTS`` when a project has the identifier already.
        """
        if not project_id:
            raise ValueError("project_id must not be empty")
        project: Project = Project(project_id, self._names.normalize(name))
        role: str = self._policy.access_model.project_creator_role
        with self._store.transaction() as records:
            self._access.require_other_member(records, manager_id)
            if records.find_project(project_id) is not None:
                raise OrganizationError(OrganizationErrorCode.PROJECT_EXISTS)
            records.save_project(project)
            records.save_project_membership(ProjectMembership(project_id, manager_id, role))
        return project

    def exists(self, project_id: str) -> bool:
        """Tell whether a project exists, for the application bringing in its own projects.

        Parameters
        ----------
        project_id : str
            Identifier of the project.

        Returns
        -------
        bool
            Whether the organization has a project of the identifier.
        """
        with self._store.transaction() as records:
            return records.find_project(project_id) is not None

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
        """Read a project with its members, links and requests, as a member holding some capability on it.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may do nothing with it.
        """
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            project: Project = self._access.require_project(records, project_id)
            held: frozenset[str] = self._access.require_visible_project(records, actor, project_id)
            memberships: list[ProjectMembership] = records.list_project_memberships(project_id)
            members: dict[str, Member] = records.find_members([membership.account_id for membership in memberships])
            links: list[TeamProjectLink] = records.list_links_of_project(project_id)
            requests: list[LinkRequest] = records.list_link_requests_of_project(project_id)
            team_ids: set[str] = {link.team_id for link in links} | {request.team_id for request in requests}
            return ProjectDetail(project, held, memberships, members, links, requests, records.find_teams(team_ids))

    def rename(self, actor_id: str, project_id: str, name: str) -> ProjectSummary:
        """Rename a project, as a member holding ``MANAGE_PROJECT`` on it.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may do nothing with it, ``FORBIDDEN``
            without ``MANAGE_PROJECT``, and ``INVALID_NAME`` for an unusable name.
        """
        renamed: Project = Project(project_id, self._names.normalize(name))
        with self._store.transaction() as records:
            held: frozenset[str] = self._require(records, actor_id, project_id, OrganizationCapability.MANAGE_PROJECT)
            records.save_project(renamed)
        return ProjectSummary(renamed, held)

    def delete(self, actor_id: str, project_id: str) -> None:
        """Delete a project, as a member holding ``MANAGE_PROJECT`` on it, with its members, links and requests.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may do nothing with it, and
            ``FORBIDDEN`` without ``MANAGE_PROJECT``.
        """
        with self._store.transaction() as records:
            self._require(records, actor_id, project_id, OrganizationCapability.MANAGE_PROJECT)
            records.delete_project(project_id)

    def set_member(self, actor_id: str, project_id: str, account_id: str, role: str) -> ProjectMembership:
        """Add a member to a project directly, or change their role, as a member holding ``MANAGE_PROJECT_MEMBERS``.

        Parameters
        ----------
        actor_id : str
            Account acting.
        project_id : str
            Identifier of the project.
        account_id : str
            Account of the member.
        role : str
            Name of the project role the member plays.

        Returns
        -------
        ProjectMembership
            The member's place in the project.

        Raises
        ------
        OrganizationError
            ``UNKNOWN_PROJECT_ROLE`` for a role the access model does not define, ``PROJECT_NOT_FOUND`` when there is
            no such project or the actor may do nothing with it, ``FORBIDDEN`` without ``MANAGE_PROJECT_MEMBERS`` or
            when the new or present role gives more than the actor holds on it, ``MEMBER_NOT_FOUND`` when the
            account has not joined the organization, and ``LAST_PROJECT_MANAGER`` when nobody else would manage it.
        """
        model: AccessModel = self._policy.access_model
        if not model.is_project_role(role):
            raise OrganizationError(OrganizationErrorCode.UNKNOWN_PROJECT_ROLE)
        membership: ProjectMembership = ProjectMembership(project_id, account_id, role)
        with self._store.transaction() as records:
            held: frozenset[str] = self._require(
                records, actor_id, project_id, OrganizationCapability.MANAGE_PROJECT_MEMBERS
            )
            self._access.require_other_member(records, account_id)
            self._access.require_within(held, model.project_role_capabilities(role))
            present: ProjectMembership | None = records.find_project_membership(project_id, account_id)
            if present is not None:
                self._access.require_within(held, model.project_role_capabilities(present.role))
                if model.is_managing_project_role(present.role) and not model.is_managing_project_role(role):
                    self._rules.ensure_manager_remains(records, project_id, without_member=account_id)
            records.save_project_membership(membership)
        return membership

    def remove_member(self, actor_id: str, project_id: str, account_id: str) -> None:
        """Take a member's direct place in a project away, leaving what their teams give.

        Members leave by themselves; members holding ``MANAGE_PROJECT_MEMBERS`` remove those whose role gives no
        more than they hold on the project.

        Raises
        ------
        OrganizationError
            ``PROJECT_NOT_FOUND`` when there is no such project or the actor may do nothing with it, ``FORBIDDEN``
            when the actor may not remove the member, ``MEMBER_NOT_FOUND`` when the member has no place in it, and
            ``LAST_PROJECT_MANAGER`` when nobody else would manage it.
        """
        model: AccessModel = self._policy.access_model
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            self._access.require_project(records, project_id)
            held: frozenset[str] = self._access.require_visible_project(records, actor, project_id)
            if actor_id != account_id and OrganizationCapability.MANAGE_PROJECT_MEMBERS not in held:
                raise OrganizationError(OrganizationErrorCode.FORBIDDEN)
            membership: ProjectMembership | None = records.find_project_membership(project_id, account_id)
            if membership is None:
                raise OrganizationError(OrganizationErrorCode.MEMBER_NOT_FOUND)
            if actor_id != account_id:
                self._access.require_within(held, model.project_role_capabilities(membership.role))
            if model.is_managing_project_role(membership.role):
                self._rules.ensure_manager_remains(records, project_id, without_member=account_id)
            records.delete_project_membership(project_id, account_id)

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

    def find_held_projects(self, account_id: str) -> dict[str, frozenset[str]]:
        """Find every project an account may use, for the application's own lists.

        Parameters
        ----------
        account_id : str
            Account asking.

        Returns
        -------
        dict[str, frozenset[str]]
            The capabilities, never empty, by project; empty when the account has not joined.
        """
        with self._store.transaction() as records:
            member: Member | None = records.find_member(account_id)
            if member is None:
                return {}
            return self._access.projects_capabilities(records, member)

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

    def _require(self, records: OrganizationRecords, actor_id: str, project_id: str, needed: str) -> frozenset[str]:
        actor: Member = self._access.require_member(records, actor_id)
        self._access.require_project(records, project_id)
        return self._access.require_project_capability(records, actor, project_id, needed)
