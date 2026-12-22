"""Joining and leaving the organization, and the standing of members."""

from ..models import Member, MemberRole
from ..organization_error import OrganizationError
from ..organization_error_code import OrganizationErrorCode
from ..organization_policy import OrganizationPolicy
from ..storage import OrganizationRecords, OrganizationStore
from .access_control import AccessControl
from .name_rule import NameRule
from .organization_rules import OrganizationRules


class MemberService:
    """Joining and leaving the organization, and the standing of members.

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

    def enroll(self, account_id: str, display_name: str, role: MemberRole) -> Member:
        """Add a member on behalf of the application, without asking who acts; the way to add the first administrator.

        Parameters
        ----------
        account_id : str
            Account of the person.
        display_name : str
            Name shown to the other members.
        role : MemberRole
            Standing in the organization.

        Returns
        -------
        Member
            The member added.

        Raises
        ------
        ValueError
            If ``account_id`` is empty.
        OrganizationError
            ``INVALID_NAME`` for an unusable name, and ``MEMBER_EXISTS`` when the account has joined already.
        """
        member: Member = self._new_member(account_id, display_name, role)
        with self._store.transaction() as records:
            self._insert(records, member)
        return member

    def join(self, account_id: str, display_name: str) -> Member:
        """Join the organization as a member, when the policy lets anyone signed in do so.

        Parameters
        ----------
        account_id : str
            Account joining.
        display_name : str
            Name shown to the other members.

        Returns
        -------
        Member
            The new member.

        Raises
        ------
        OrganizationError
            ``JOINING_CLOSED`` when members are only added by administrators, ``INVALID_NAME`` for an unusable name,
            and ``MEMBER_EXISTS`` when the account has joined already.
        """
        if not self._policy.is_joining_open:
            raise OrganizationError(OrganizationErrorCode.JOINING_CLOSED)
        return self.enroll(account_id, display_name, MemberRole.MEMBER)

    def add(self, actor_id: str, account_id: str, display_name: str, role: MemberRole) -> Member:
        """Add a member, as an administrator.

        Parameters
        ----------
        actor_id : str
            Account acting.
        account_id : str
            Account of the person added.
        display_name : str
            Name shown to the other members.
        role : MemberRole
            Standing in the organization.

        Returns
        -------
        Member
            The member added.

        Raises
        ------
        OrganizationError
            ``FORBIDDEN`` when the actor is not an administrator, ``INVALID_NAME`` for an unusable name, and
            ``MEMBER_EXISTS`` when the account has joined already.
        """
        member: Member = self._new_member(account_id, display_name, role)
        with self._store.transaction() as records:
            self._access.require_administrator(self._access.require_member(records, actor_id))
            self._insert(records, member)
        return member

    def find(self, account_id: str) -> Member:
        """Find the member an account belongs to.

        Raises
        ------
        OrganizationError
            ``NOT_A_MEMBER`` when the account has not joined.
        """
        with self._store.transaction() as records:
            return self._access.require_member(records, account_id)

    def list(self, actor_id: str) -> list[Member]:
        """List every member, by name.

        Raises
        ------
        OrganizationError
            ``NOT_A_MEMBER`` when the actor has not joined.
        """
        with self._store.transaction() as records:
            self._access.require_member(records, actor_id)
            return records.list_members()

    def update(
        self, actor_id: str, account_id: str, display_name: str | None = None, role: MemberRole | None = None
    ) -> Member:
        """Change the name or the standing of a member.

        Members change their own name; administrators change anyone's name and standing.

        Parameters
        ----------
        actor_id : str
            Account acting.
        account_id : str
            Account of the member changed.
        display_name : str | None
            New name, or None to keep it.
        role : MemberRole | None
            New standing, or None to keep it.

        Returns
        -------
        Member
            The member changed.

        Raises
        ------
        OrganizationError
            ``FORBIDDEN`` when the actor may not make the change, ``MEMBER_NOT_FOUND`` for an unknown member,
            ``INVALID_NAME`` for an unusable name, and ``LAST_ADMINISTRATOR`` when the last administrator would step
            down.
        """
        name: str | None = None if display_name is None else self._names.normalize(display_name)
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            if role is not None or actor_id != account_id:
                self._access.require_administrator(actor)
            member: Member = self._access.require_other_member(records, account_id)
            if role is not None and role is not MemberRole.ADMINISTRATOR:
                self._rules.ensure_administrator_remains(records, member.role)
            changed: Member = Member(
                account_id, member.display_name if name is None else name, member.role if role is None else role
            )
            records.save_member(changed)
            return changed

    def remove(self, actor_id: str, account_id: str) -> None:
        """Take a member out of the organization, with their places in teams and as managers of projects.

        Members leave by themselves; administrators remove anyone.

        Parameters
        ----------
        actor_id : str
            Account acting.
        account_id : str
            Account of the member removed.

        Raises
        ------
        OrganizationError
            ``FORBIDDEN`` when the actor may not remove the member, ``MEMBER_NOT_FOUND`` for an unknown member, and
            ``LAST_ADMINISTRATOR``, ``LAST_TEAM_LEADER`` or ``LAST_PROJECT_MANAGER`` when the member is the last one
            holding the organization, a team or a project.
        """
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            if actor_id != account_id:
                self._access.require_administrator(actor)
            member: Member = self._access.require_other_member(records, account_id)
            self._rules.ensure_administrator_remains(records, member.role)
            for membership in records.list_memberships_of_member(account_id):
                if self._policy.access_model.is_leading_role(membership.role):
                    self._rules.ensure_leader_remains(records, membership.team_id, account_id)
            for project_id in records.list_projects_managed_by(account_id):
                self._rules.ensure_manager_remains(records, project_id, without_manager=account_id)
            records.delete_member(account_id)

    def _new_member(self, account_id: str, display_name: str, role: MemberRole) -> Member:
        if not account_id:
            raise ValueError("account_id must not be empty")
        return Member(account_id, self._names.normalize(display_name), role)

    @staticmethod
    def _insert(records: OrganizationRecords, member: Member) -> None:
        if records.find_member(member.account_id) is not None:
            raise OrganizationError(OrganizationErrorCode.MEMBER_EXISTS)
        records.save_member(member)
