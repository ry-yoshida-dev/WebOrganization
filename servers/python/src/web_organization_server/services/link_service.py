"""Links between teams and projects, made as the policy says."""

from ..models import LinkRequest, LinkSide, LinkState, Member, TeamProjectLink
from ..organization_error import OrganizationError
from ..organization_error_code import OrganizationErrorCode
from ..organization_policy import OrganizationPolicy
from ..storage import OrganizationRecords, OrganizationStore
from .access_control import AccessControl
from .organization_rules import OrganizationRules


class LinkService:
    """Links between teams and projects, made as the policy says.

    Proposing a link and consenting to one are the same act: someone answering for one side asks for a link with
    some access. It holds once every side the policy needs has asked for the same access; until then it waits as a
    request. Changing the access of a link works the same way, the old access staying in effect meanwhile. Either
    side may end a link or a request at any time.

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
    """

    def __init__(
        self, store: OrganizationStore, policy: OrganizationPolicy, access: AccessControl, rules: OrganizationRules
    ) -> None:
        self._store: OrganizationStore = store
        self._policy: OrganizationPolicy = policy
        self._access: AccessControl = access
        self._rules: OrganizationRules = rules

    def propose(self, actor_id: str, team_id: str, project_id: str, access: str) -> LinkState:
        """Propose a link with some access, or consent to the one the other side proposed.

        Answering for the project gives the team what the access gives, so it needs every capability of the access
        on the project.

        Parameters
        ----------
        actor_id : str
            Account acting, holding ``ANSWER_PROJECT_LINKS`` on the project or ``ANSWER_TEAM_LINKS`` in the team.
        team_id : str
            Identifier of the team.
        project_id : str
            Identifier of the project.
        access : str
            Name of the link access the link gives the team.

        Returns
        -------
        LinkState
            ``ACTIVE`` when the link holds with that access, and ``PENDING`` when it waits for the other side.

        Raises
        ------
        OrganizationError
            ``UNKNOWN_LINK_ACCESS`` for an access the access model does not define, ``TEAM_NOT_FOUND`` or
            ``PROJECT_NOT_FOUND`` for an unknown team or project, ``FORBIDDEN`` when the actor answers for neither
            side or, answering for the project, does not hold everything the access gives,
            ``LINK_SIDE_NOT_ALLOWED`` when the policy keeps the actor's side from proposing, ``LINK_LIMIT_REACHED``
            when a limit would be passed, and ``LAST_PROJECT_MANAGER`` when leaving a managing access would leave the
            project with nobody to manage it.
        """
        if not self._policy.access_model.is_link_access(access):
            raise OrganizationError(OrganizationErrorCode.UNKNOWN_LINK_ACCESS)
        with self._store.transaction() as records:
            sides: frozenset[LinkSide] = self._require_sides(records, actor_id, team_id, project_id)
            existing: TeamProjectLink | None = records.find_link(team_id, project_id)
            if existing is not None and existing.access == access:
                return LinkState.ACTIVE
            if LinkSide.PROJECT in sides:
                actor: Member = self._access.require_member(records, actor_id)
                held: frozenset[str] = self._access.project_capabilities(records, actor, project_id)
                self._access.require_within(held, self._policy.access_model.link_accesses[access])
            request: LinkRequest | None = records.find_link_request(team_id, project_id)
            if request is not None and request.access == access:
                request = LinkRequest(
                    team_id, project_id, access, request.requested_by, request.consented_sides | sides
                )
            else:
                if not sides & self._policy.proposing_sides:
                    raise OrganizationError(OrganizationErrorCode.LINK_SIDE_NOT_ALLOWED)
                request = LinkRequest(team_id, project_id, access, actor_id, sides)
            self._rules.check_link_limits(records, team_id, project_id, access, existing)
            if not self._policy.consenting_sides <= request.consented_sides:
                records.save_link_request(request)
                return LinkState.PENDING
            is_losing_management: bool = (
                existing is not None
                and self._policy.access_model.is_managing_access(existing.access)
                and not self._policy.access_model.is_managing_access(access)
            )
            if is_losing_management:
                self._rules.ensure_manager_remains(records, project_id, without_teams=[team_id])
            records.save_link(TeamProjectLink(team_id, project_id, access))
            records.delete_link_request(team_id, project_id)
            return LinkState.ACTIVE

    def remove(self, actor_id: str, team_id: str, project_id: str) -> None:
        """End a link, with any request waiting on it, as someone answering for either side.

        Raises
        ------
        OrganizationError
            ``TEAM_NOT_FOUND`` or ``PROJECT_NOT_FOUND`` for an unknown team or project, ``FORBIDDEN`` when the actor
            answers for neither side, ``LINK_NOT_FOUND`` when there is no link, and ``LAST_PROJECT_MANAGER`` when
            the team is all that manages the project.
        """
        with self._store.transaction() as records:
            self._require_sides(records, actor_id, team_id, project_id)
            link: TeamProjectLink | None = records.find_link(team_id, project_id)
            if link is None:
                raise OrganizationError(OrganizationErrorCode.LINK_NOT_FOUND)
            if self._policy.access_model.is_managing_access(link.access):
                self._rules.ensure_manager_remains(records, project_id, without_teams=[team_id])
            records.delete_link(team_id, project_id)
            records.delete_link_request(team_id, project_id)

    def withdraw_request(self, actor_id: str, team_id: str, project_id: str) -> None:
        """Withdraw or decline the request waiting between a team and a project, leaving any link as it is.

        Raises
        ------
        OrganizationError
            ``TEAM_NOT_FOUND`` or ``PROJECT_NOT_FOUND`` for an unknown team or project, ``FORBIDDEN`` when the actor
            answers for neither side, and ``LINK_NOT_FOUND`` when no request waits.
        """
        with self._store.transaction() as records:
            self._require_sides(records, actor_id, team_id, project_id)
            if records.find_link_request(team_id, project_id) is None:
                raise OrganizationError(OrganizationErrorCode.LINK_NOT_FOUND)
            records.delete_link_request(team_id, project_id)

    def _require_sides(
        self, records: OrganizationRecords, actor_id: str, team_id: str, project_id: str
    ) -> frozenset[LinkSide]:
        actor: Member = self._access.require_member(records, actor_id)
        self._access.require_team(records, team_id)
        self._access.require_project(records, project_id)
        sides: frozenset[LinkSide] = self._access.sides_of(records, actor, team_id, project_id)
        if not sides:
            raise OrganizationError(OrganizationErrorCode.FORBIDDEN)
        return sides
