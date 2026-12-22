"""Teams and their members."""

from uuid import uuid4

from ..models import (
    LinkRequest,
    Member,
    MemberRole,
    Team,
    TeamDetail,
    TeamMembership,
    TeamProjectLink,
    TeamSummary,
)
from ..organization_error import OrganizationError
from ..organization_error_code import OrganizationErrorCode
from ..organization_policy import OrganizationPolicy
from ..storage import OrganizationStore
from .access_control import AccessControl
from .name_rule import NameRule
from .organization_rules import OrganizationRules


class TeamService:
    """Teams and their members. Every team has at least one leader, a member whose role gives ``MANAGE_TEAM``.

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

    def create(self, actor_id: str, name: str) -> TeamSummary:
        """Create a team, led by the member creating it in the access model's ``creator_role``.

        Parameters
        ----------
        actor_id : str
            Account acting, who becomes a leader.
        name : str
            Name of the team.

        Returns
        -------
        TeamSummary
            The team created, which the actor leads.

        Raises
        ------
        OrganizationError
            ``FORBIDDEN`` when the policy keeps the actor from creating teams, and ``INVALID_NAME`` for an unusable
            name.
        """
        team: Team = Team(uuid4().hex, self._names.normalize(name))
        creator_role: str = self._policy.access_model.creator_role
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            if not actor.role.includes(self._policy.team_creator_role):
                raise OrganizationError(OrganizationErrorCode.FORBIDDEN)
            records.save_team(team)
            records.save_team_membership(TeamMembership(team.team_id, actor_id, creator_role))
        return TeamSummary(team, creator_role)

    def list(self, actor_id: str) -> list[TeamSummary]:
        """List every team, by name, with the part the actor plays in each.

        Raises
        ------
        OrganizationError
            ``NOT_A_MEMBER`` when the actor has not joined.
        """
        with self._store.transaction() as records:
            self._access.require_member(records, actor_id)
            roles: dict[str, str] = {
                membership.team_id: membership.role for membership in records.list_memberships_of_member(actor_id)
            }
            return [TeamSummary(team, roles.get(team.team_id)) for team in records.list_teams()]

    def get(self, actor_id: str, team_id: str) -> TeamDetail:
        """Read a team with its members, links and requests.

        Every member reads the team and its members; only its own members and administrators see its links and
        requests, which name projects others may not know of.

        Raises
        ------
        OrganizationError
            ``NOT_A_MEMBER`` when the actor has not joined, and ``TEAM_NOT_FOUND`` for an unknown team.
        """
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            team: Team = self._access.require_team(records, team_id)
            memberships: list[TeamMembership] = records.list_team_memberships(team_id)
            is_insider: bool = actor.role is MemberRole.ADMINISTRATOR or any(
                membership.account_id == actor_id for membership in memberships
            )
            links: list[TeamProjectLink] = records.list_links_of_teams([team_id]) if is_insider else []
            requests: list[LinkRequest] = records.list_link_requests_of_team(team_id) if is_insider else []
            project_ids: set[str] = {link.project_id for link in links} | {request.project_id for request in requests}
            return TeamDetail(
                team,
                memberships,
                records.find_members([membership.account_id for membership in memberships]),
                links,
                requests,
                records.find_projects(project_ids),
            )

    def rename(self, actor_id: str, team_id: str, name: str) -> TeamSummary:
        """Rename a team, as one of its leaders, answering with the part the actor plays in it.

        Raises
        ------
        OrganizationError
            ``TEAM_NOT_FOUND`` for an unknown team, ``FORBIDDEN`` when the actor does not lead it, and
            ``INVALID_NAME`` for an unusable name.
        """
        renamed: Team = Team(team_id, self._names.normalize(name))
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            self._access.require_team(records, team_id)
            self._access.require_team_leader(records, actor, team_id)
            records.save_team(renamed)
            membership: TeamMembership | None = records.find_team_membership(team_id, actor_id)
        return TeamSummary(renamed, None if membership is None else membership.role)

    def delete(self, actor_id: str, team_id: str) -> None:
        """Delete a team, as one of its leaders, with its memberships, links and requests.

        Raises
        ------
        OrganizationError
            ``TEAM_NOT_FOUND`` for an unknown team, ``FORBIDDEN`` when the actor does not lead it, and
            ``LAST_PROJECT_MANAGER`` when it is all that manages a project.
        """
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            self._access.require_team(records, team_id)
            self._access.require_team_leader(records, actor, team_id)
            for link in records.list_links_of_teams([team_id]):
                if self._policy.access_model.is_managing_access(link.access):
                    self._rules.ensure_manager_remains(records, link.project_id, without_teams=[team_id])
            records.delete_team(team_id)

    def set_member(self, actor_id: str, team_id: str, account_id: str, role: str) -> TeamMembership:
        """Add a member to a team, or change their role, as one of its leaders.

        Parameters
        ----------
        actor_id : str
            Account acting.
        team_id : str
            Identifier of the team.
        account_id : str
            Account of the member.
        role : str
            Name of the team role the member plays.

        Returns
        -------
        TeamMembership
            The member's place in the team.

        Raises
        ------
        OrganizationError
            ``UNKNOWN_TEAM_ROLE`` for a role the access model does not define, ``TEAM_NOT_FOUND`` for an unknown
            team, ``FORBIDDEN`` when the actor does not lead it, ``MEMBER_NOT_FOUND`` when the account has not joined
            the organization, and ``LAST_TEAM_LEADER`` when the last leader would step down.
        """
        if not self._policy.access_model.is_team_role(role):
            raise OrganizationError(OrganizationErrorCode.UNKNOWN_TEAM_ROLE)
        membership: TeamMembership = TeamMembership(team_id, account_id, role)
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            self._access.require_team(records, team_id)
            self._access.require_team_leader(records, actor, team_id)
            self._access.require_other_member(records, account_id)
            if not self._policy.access_model.is_leading_role(role):
                self._rules.ensure_leader_remains(records, team_id, account_id)
            records.save_team_membership(membership)
        return membership

    def remove_member(self, actor_id: str, team_id: str, account_id: str) -> None:
        """Take a member out of a team: leaders remove anyone, and members leave by themselves.

        Raises
        ------
        OrganizationError
            ``TEAM_NOT_FOUND`` for an unknown team, ``FORBIDDEN`` when the actor may not remove the member,
            ``MEMBER_NOT_FOUND`` when the member is not in the team, and ``LAST_TEAM_LEADER`` for its last leader.
        """
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            self._access.require_team(records, team_id)
            if actor_id != account_id:
                self._access.require_team_leader(records, actor, team_id)
            membership: TeamMembership | None = records.find_team_membership(team_id, account_id)
            if membership is None:
                raise OrganizationError(OrganizationErrorCode.MEMBER_NOT_FOUND)
            if self._policy.access_model.is_leading_role(membership.role):
                self._rules.ensure_leader_remains(records, team_id, account_id)
            records.delete_team_membership(team_id, account_id)
