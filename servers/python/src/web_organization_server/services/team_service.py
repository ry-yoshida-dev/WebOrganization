"""Teams and their members."""

from uuid import uuid4

from ..access_model import AccessModel
from ..models import (
    LinkRequest,
    Member,
    OrganizationCapability,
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
from .name_normalizer import NameNormalizer
from .organization_rules import OrganizationRules


class TeamService:
    """Teams and their members. Every team has at least one leader, a member playing a leading team role.

    Nobody gives a team role holding more than their own place in the team gives, nor changes the place of a member
    holding more.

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

    def create(self, actor_id: str, name: str) -> TeamSummary:
        """Create a team, as a member holding ``CREATE_TEAMS``, led by them in the access model's ``team_creator_role``.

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
            ``FORBIDDEN`` when the actor does not hold ``CREATE_TEAMS``, and ``INVALID_NAME`` for an unusable name.
        """
        team: Team = Team(uuid4().hex, self._names.normalize(name))
        creator_role: str = self._policy.access_model.team_creator_role
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            self._access.require_organization_capability(actor, OrganizationCapability.CREATE_TEAMS)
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

        Every member reads the team and its members; only its own members and those overseeing teams see its links
        and requests, which name projects others may not know of.

        Raises
        ------
        OrganizationError
            ``NOT_A_MEMBER`` when the actor has not joined, and ``TEAM_NOT_FOUND`` for an unknown team.
        """
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            team: Team = self._access.require_team(records, team_id)
            memberships: list[TeamMembership] = records.list_team_memberships(team_id)
            is_insider: bool = OrganizationCapability.OVERSEE_TEAMS in self._access.organization_capabilities(
                actor
            ) or any(membership.account_id == actor_id for membership in memberships)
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
        """Rename a team, as a member holding ``MANAGE_TEAM`` in it, answering with the part the actor plays in it.

        Raises
        ------
        OrganizationError
            ``TEAM_NOT_FOUND`` for an unknown team, ``FORBIDDEN`` when the actor does not hold ``MANAGE_TEAM``, and
            ``INVALID_NAME`` for an unusable name.
        """
        renamed: Team = Team(team_id, self._names.normalize(name))
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            self._access.require_team(records, team_id)
            self._access.require_team_capability(records, actor, team_id, OrganizationCapability.MANAGE_TEAM)
            records.save_team(renamed)
            membership: TeamMembership | None = records.find_team_membership(team_id, actor_id)
        return TeamSummary(renamed, None if membership is None else membership.role)

    def delete(self, actor_id: str, team_id: str) -> None:
        """Delete a team, as a member holding ``MANAGE_TEAM`` in it, with its memberships, links and requests.

        Raises
        ------
        OrganizationError
            ``TEAM_NOT_FOUND`` for an unknown team, ``FORBIDDEN`` when the actor does not hold ``MANAGE_TEAM``, and
            ``LAST_PROJECT_MANAGER`` when it is all that manages a project.
        """
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            self._access.require_team(records, team_id)
            self._access.require_team_capability(records, actor, team_id, OrganizationCapability.MANAGE_TEAM)
            for link in records.list_links_of_teams([team_id]):
                if self._policy.access_model.is_managing_access(link.access):
                    self._rules.ensure_manager_remains(records, link.project_id, without_teams=[team_id])
            records.delete_team(team_id)

    def set_member(self, actor_id: str, team_id: str, account_id: str, role: str) -> TeamMembership:
        """Add a member to a team, or change their role, as a member holding ``MANAGE_TEAM_MEMBERS`` in it.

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
            team, ``FORBIDDEN`` when the actor does not hold ``MANAGE_TEAM_MEMBERS`` or the new or present role gives
            more than the actor's place, ``MEMBER_NOT_FOUND`` when the account has not joined the organization, and
            ``LAST_TEAM_LEADER`` when the last leader would step down.
        """
        model: AccessModel = self._policy.access_model
        if not model.is_team_role(role):
            raise OrganizationError(OrganizationErrorCode.UNKNOWN_TEAM_ROLE)
        membership: TeamMembership = TeamMembership(team_id, account_id, role)
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            self._access.require_team(records, team_id)
            held: frozenset[str] = self._access.require_team_capability(
                records, actor, team_id, OrganizationCapability.MANAGE_TEAM_MEMBERS
            )
            self._access.require_other_member(records, account_id)
            self._access.require_within(held, model.team_role_capabilities(role))
            present: TeamMembership | None = records.find_team_membership(team_id, account_id)
            if present is not None:
                self._access.require_within(held, model.team_role_capabilities(present.role))
                if model.is_leading_role(present.role) and not model.is_leading_role(role):
                    self._rules.ensure_leader_remains(records, team_id, account_id)
            records.save_team_membership(membership)
        return membership

    def remove_member(self, actor_id: str, team_id: str, account_id: str) -> None:
        """Take a member out of a team.

        Members leave by themselves; members holding ``MANAGE_TEAM_MEMBERS`` remove those whose role gives no more
        than their own place.

        Raises
        ------
        OrganizationError
            ``TEAM_NOT_FOUND`` for an unknown team, ``FORBIDDEN`` when the actor may not remove the member,
            ``MEMBER_NOT_FOUND`` when the member is not in the team, and ``LAST_TEAM_LEADER`` for its last leader.
        """
        model: AccessModel = self._policy.access_model
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            self._access.require_team(records, team_id)
            held: frozenset[str] = frozenset()
            if actor_id != account_id:
                held = self._access.require_team_capability(
                    records, actor, team_id, OrganizationCapability.MANAGE_TEAM_MEMBERS
                )
            membership: TeamMembership | None = records.find_team_membership(team_id, account_id)
            if membership is None:
                raise OrganizationError(OrganizationErrorCode.MEMBER_NOT_FOUND)
            if actor_id != account_id:
                self._access.require_within(held, model.team_role_capabilities(membership.role))
            if model.is_leading_role(membership.role):
                self._rules.ensure_leader_remains(records, team_id, account_id)
            records.delete_team_membership(team_id, account_id)
