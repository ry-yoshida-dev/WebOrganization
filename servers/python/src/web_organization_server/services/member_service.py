"""Joining and leaving the organization, and the organization roles of members."""

from ..access_model import AccessModel
from ..models import Member, OrganizationCapability
from ..organization_error import OrganizationError
from ..organization_error_code import OrganizationErrorCode
from ..organization_policy import OrganizationPolicy
from ..storage import OrganizationRecords, OrganizationStore
from .access_control import AccessControl
from .name_normalizer import NameNormalizer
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

    def enroll(self, account_id: str, display_name: str, role: str) -> Member:
        """Add a member on behalf of the application, without asking who acts; the way to add the first administrator.

        Parameters
        ----------
        account_id : str
            Account of the person.
        display_name : str
            Name shown to the other members.
        role : str
            Name of the organization role the member plays.

        Returns
        -------
        Member
            The member added.

        Raises
        ------
        ValueError
            If ``account_id`` is empty.
        OrganizationError
            ``UNKNOWN_ORGANIZATION_ROLE`` for a role the access model does not define, ``INVALID_NAME`` for an
            unusable name, and ``MEMBER_EXISTS`` when the account has joined already.
        """
        member: Member = self._new_member(account_id, display_name, role)
        with self._store.transaction() as records:
            self._insert(records, member)
        return member

    def assign(self, account_id: str, display_name: str, role: str) -> Member:
        """Make an account play an organization role on behalf of the application, adding it when it has not joined.

        The way to keep roles the application decides itself, such as administrators named in its settings, since
        ``update`` changes roles only for a member allowed to. A member who has joined keeps their name.

        Parameters
        ----------
        account_id : str
            Account of the person.
        display_name : str
            Name shown to the other members, when the account joins now. Checked even when it has joined before.
        role : str
            Name of the organization role the member plays from now on.

        Returns
        -------
        Member
            The member, in the role.

        Raises
        ------
        ValueError
            If ``account_id`` is empty.
        OrganizationError
            ``UNKNOWN_ORGANIZATION_ROLE`` for a role the access model does not define, ``INVALID_NAME`` for an
            unusable name, and ``LAST_ADMINISTRATOR`` when the last administrator would step down.
        """
        joining: Member = self._new_member(account_id, display_name, role)
        with self._store.transaction() as records:
            present: Member | None = records.find_member(account_id)
            if present is None:
                records.save_member(joining)
                return joining
            if not self._policy.access_model.is_administrative_role(role):
                self._rules.ensure_administrator_remains(records, present)
            assigned: Member = Member(account_id, present.display_name, role)
            records.save_member(assigned)
            return assigned

    def admit(self, account_id: str, display_name: str) -> Member:
        """Add an account in the default organization role on behalf of the application, unless it has joined.

        The way to give people a place in projects the application keeps for them, whatever the policy says of
        joining. A member who has joined keeps their name and role, though the name given is still checked.

        Parameters
        ----------
        account_id : str
            Account of the person.
        display_name : str
            Name shown to the other members, when the account joins now. Checked even when it has joined before.

        Returns
        -------
        Member
            The member, as added now or as joined before.

        Raises
        ------
        ValueError
            If ``account_id`` is empty.
        OrganizationError
            ``INVALID_NAME`` for an unusable name.
        """
        joining: Member = self._new_member(
            account_id, display_name, self._policy.access_model.default_organization_role
        )
        with self._store.transaction() as records:
            present: Member | None = records.find_member(account_id)
            if present is not None:
                return present
            records.save_member(joining)
            return joining

    def join(self, account_id: str, display_name: str) -> Member:
        """Join the organization in the default organization role, when the policy lets anyone signed in do so.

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
            ``JOINING_CLOSED`` when members are only added by others, ``INVALID_NAME`` for an unusable name, and
            ``MEMBER_EXISTS`` when the account has joined already.
        """
        if not self._policy.is_joining_open:
            raise OrganizationError(OrganizationErrorCode.JOINING_CLOSED)
        return self.enroll(account_id, display_name, self._policy.access_model.default_organization_role)

    def add(self, actor_id: str, account_id: str, display_name: str, role: str | None = None) -> Member:
        """Add a member, as a member holding ``MANAGE_MEMBERS``, in a role giving no more than the actor holds.

        Parameters
        ----------
        actor_id : str
            Account acting.
        account_id : str
            Account of the person added.
        display_name : str
            Name shown to the other members.
        role : str | None
            Name of the organization role the member plays, or None for the default one.

        Returns
        -------
        Member
            The member added.

        Raises
        ------
        OrganizationError
            ``UNKNOWN_ORGANIZATION_ROLE`` for a role the access model does not define, ``FORBIDDEN`` when the actor
            does not hold ``MANAGE_MEMBERS`` or the role gives more than the actor holds, ``INVALID_NAME`` for an
            unusable name, and ``MEMBER_EXISTS`` when the account has joined already.
        """
        model: AccessModel = self._policy.access_model
        member: Member = self._new_member(
            account_id, display_name, model.default_organization_role if role is None else role
        )
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            held: frozenset[str] = self._access.require_organization_capability(
                actor, OrganizationCapability.MANAGE_MEMBERS
            )
            self._access.require_within(held, model.organization_role_capabilities(member.role))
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
        self, actor_id: str, account_id: str, display_name: str | None = None, role: str | None = None
    ) -> Member:
        """Change the name or the organization role of a member.

        Members rename themselves. Members holding ``MANAGE_MEMBERS`` rename others and set roles, for members whose
        role gives no more than they hold, and to roles giving no more than they hold.

        Parameters
        ----------
        actor_id : str
            Account acting.
        account_id : str
            Account of the member changed.
        display_name : str | None
            New name, or None to keep it.
        role : str | None
            Name of the new organization role, or None to keep it.

        Returns
        -------
        Member
            The member changed.

        Raises
        ------
        OrganizationError
            ``UNKNOWN_ORGANIZATION_ROLE`` for a role the access model does not define, ``FORBIDDEN`` when the actor
            may not make the change, ``MEMBER_NOT_FOUND`` for an unknown member, ``INVALID_NAME`` for an unusable
            name, and ``LAST_ADMINISTRATOR`` when the last administrator would step down.
        """
        model: AccessModel = self._policy.access_model
        if role is not None and not model.is_organization_role(role):
            raise OrganizationError(OrganizationErrorCode.UNKNOWN_ORGANIZATION_ROLE)
        name: str | None = None if display_name is None else self._names.normalize(display_name)
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            member: Member
            if role is None and actor_id == account_id:
                member = actor
            else:
                held: frozenset[str] = self._access.require_organization_capability(
                    actor, OrganizationCapability.MANAGE_MEMBERS
                )
                member = self._access.require_other_member(records, account_id)
                self._access.require_within(held, model.organization_role_capabilities(member.role))
                if role is not None:
                    self._access.require_within(held, model.organization_role_capabilities(role))
                    if not model.is_administrative_role(role):
                        self._rules.ensure_administrator_remains(records, member)
            changed: Member = Member(
                account_id, member.display_name if name is None else name, member.role if role is None else role
            )
            records.save_member(changed)
            return changed

    def remove(self, actor_id: str, account_id: str) -> None:
        """Take a member out of the organization, with their places in teams and projects.

        Members leave by themselves; members holding ``MANAGE_MEMBERS`` remove those whose role gives no more than
        they hold.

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
        model: AccessModel = self._policy.access_model
        with self._store.transaction() as records:
            actor: Member = self._access.require_member(records, actor_id)
            member: Member = actor
            if actor_id != account_id:
                held: frozenset[str] = self._access.require_organization_capability(
                    actor, OrganizationCapability.MANAGE_MEMBERS
                )
                member = self._access.require_other_member(records, account_id)
                self._access.require_within(held, model.organization_role_capabilities(member.role))
            self._rules.ensure_administrator_remains(records, member)
            for membership in records.list_memberships_of_member(account_id):
                if model.is_leading_role(membership.role):
                    self._rules.ensure_leader_remains(records, membership.team_id, account_id)
            for project_membership in records.list_project_memberships_of_member(account_id):
                if model.is_managing_project_role(project_membership.role):
                    self._rules.ensure_manager_remains(
                        records, project_membership.project_id, without_member=account_id
                    )
            records.delete_member(account_id)

    def capabilities_of(self, account_id: str) -> frozenset[str]:
        """Find the capabilities an account holds in the whole organization, for the application's own checks.

        Parameters
        ----------
        account_id : str
            Account asking.

        Returns
        -------
        frozenset[str]
            The capabilities, empty when the account has not joined.
        """
        with self._store.transaction() as records:
            member: Member | None = records.find_member(account_id)
        return frozenset() if member is None else self._access.organization_capabilities(member)

    def require_capability(self, account_id: str, needed: str) -> Member:
        """Refuse an account that does not hold a capability in the whole organization.

        Parameters
        ----------
        account_id : str
            Account asking.
        needed : str
            Capability needed.

        Returns
        -------
        Member
            The member the account belongs to.

        Raises
        ------
        OrganizationError
            ``NOT_A_MEMBER`` when the account has not joined, and ``FORBIDDEN`` without the capability.
        """
        with self._store.transaction() as records:
            member: Member = self._access.require_member(records, account_id)
        self._access.require_organization_capability(member, needed)
        return member

    def _new_member(self, account_id: str, display_name: str, role: str) -> Member:
        if not account_id:
            raise ValueError("account_id must not be empty")
        if not self._policy.access_model.is_organization_role(role):
            raise OrganizationError(OrganizationErrorCode.UNKNOWN_ORGANIZATION_ROLE)
        return Member(account_id, self._names.normalize(display_name), role)

    @staticmethod
    def _insert(records: OrganizationRecords, member: Member) -> None:
        if records.find_member(member.account_id) is not None:
            raise OrganizationError(OrganizationErrorCode.MEMBER_EXISTS)
        records.save_member(member)
