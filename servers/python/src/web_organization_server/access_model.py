"""Capabilities, team roles and link accesses: what members may do with projects."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Self

from .models import OrganizationCapability


@dataclass(frozen=True)
class AccessModel:
    """Capabilities, team roles and link accesses: what members may do with projects.

    A capability is a name for something that may be done, such as ``"files.delete"``. The application declares its
    own; the organization adds ``OrganizationCapability.MANAGE_PROJECT`` and ``OrganizationCapability.MANAGE_TEAM``.
    A team role and a link access each name a set of capabilities. A member of a linked team holds, on the project,
    the capabilities both their role and the link give; through several teams, those of any of them. Administrators
    and members named as managers of a project hold every capability on it.

    Every team has a member whose role gives ``MANAGE_TEAM``, and such a role must also give ``MANAGE_PROJECT``, so
    that a link giving ``MANAGE_PROJECT`` always leaves someone to manage the project.

    Team roles and link accesses are kept by name, so a changed definition applies to existing memberships and links.

    Parameters
    ----------
    capabilities : frozenset[str]
        Capabilities the application declares, beside those of the organization.
    team_roles : Mapping[str, frozenset[str]]
        Capabilities each team role gives, by name.
    link_accesses : Mapping[str, frozenset[str]]
        Capabilities each link access gives the team, by name. ``MANAGE_TEAM`` has no place in them.
    creator_role : str
        Team role given to the member creating a team; it must give ``MANAGE_TEAM``.
    owner_link_access : str
        Link access given to the team a project is created under; it must give ``MANAGE_PROJECT``.

    Raises
    ------
    ValueError
        If a name is empty, a capability of the organization is declared, a role or access gives a capability not
        declared, a link access gives ``MANAGE_TEAM``, a role giving ``MANAGE_TEAM`` does not give ``MANAGE_PROJECT``,
        or ``creator_role`` or ``owner_link_access`` is unknown or does not give what it must.
    """

    capabilities: frozenset[str]
    team_roles: Mapping[str, frozenset[str]]
    link_accesses: Mapping[str, frozenset[str]]
    creator_role: str
    owner_link_access: str

    def __post_init__(self) -> None:
        """Check the definitions, and keep them from being changed afterwards."""
        reserved: frozenset[str] = frozenset(OrganizationCapability)
        names: list[str] = [*self.capabilities, *self.team_roles, *self.link_accesses]
        if any(not name for name in names):
            raise ValueError("capabilities, team roles and link accesses must have non-empty names")
        if self.capabilities & reserved:
            raise ValueError(f"capabilities must not declare those of the organization: {sorted(reserved)}")
        known: frozenset[str] = self.capabilities | reserved
        for role, given in self.team_roles.items():
            if not given <= known:
                raise ValueError(f"team role {role!r} gives undeclared capabilities: {sorted(given - known)}")
            if OrganizationCapability.MANAGE_TEAM in given and OrganizationCapability.MANAGE_PROJECT not in given:
                raise ValueError(f"team role {role!r} gives MANAGE_TEAM, so it must also give MANAGE_PROJECT")
        for access, given in self.link_accesses.items():
            if not given <= known:
                raise ValueError(f"link access {access!r} gives undeclared capabilities: {sorted(given - known)}")
            if OrganizationCapability.MANAGE_TEAM in given:
                raise ValueError(f"link access {access!r} must not give MANAGE_TEAM, which only team roles give")
        if OrganizationCapability.MANAGE_TEAM not in self.team_roles.get(self.creator_role, frozenset()):
            raise ValueError(f"creator_role {self.creator_role!r} must be a team role giving MANAGE_TEAM")
        if OrganizationCapability.MANAGE_PROJECT not in self.link_accesses.get(self.owner_link_access, frozenset()):
            raise ValueError(
                f"owner_link_access {self.owner_link_access!r} must be a link access giving MANAGE_PROJECT"
            )
        object.__setattr__(self, "team_roles", MappingProxyType(dict(self.team_roles)))
        object.__setattr__(self, "link_accesses", MappingProxyType(dict(self.link_accesses)))

    @classmethod
    def default(cls) -> Self:
        """Build the model of viewing and editing, with ``view``, ``edit`` and ``manage`` links and three team roles.

        The capabilities are ``project.view`` and ``project.edit``. Leaders get whatever the link gives, editors up to
        editing, and viewers viewing only.

        Returns
        -------
        Self
            The access model.
        """
        view: str = "project.view"
        edit: str = "project.edit"
        manage_project: str = OrganizationCapability.MANAGE_PROJECT
        return cls(
            capabilities=frozenset({view, edit}),
            team_roles={
                "leader": frozenset({view, edit, manage_project, OrganizationCapability.MANAGE_TEAM}),
                "editor": frozenset({view, edit}),
                "viewer": frozenset({view}),
            },
            link_accesses={
                "view": frozenset({view}),
                "edit": frozenset({view, edit}),
                "manage": frozenset({view, edit, manage_project}),
            },
            creator_role="leader",
            owner_link_access="manage",
        )

    @property
    def all_capabilities(self) -> frozenset[str]:
        """Every capability: those the application declares and those of the organization."""
        return self.capabilities | frozenset(OrganizationCapability)

    @property
    def project_capabilities(self) -> frozenset[str]:
        """Every capability that may be held on a project: all but ``MANAGE_TEAM``."""
        return self.all_capabilities - {OrganizationCapability.MANAGE_TEAM}

    def is_team_role(self, role: str) -> bool:
        """Tell whether a team role is defined."""
        return role in self.team_roles

    def is_link_access(self, access: str) -> bool:
        """Tell whether a link access is defined."""
        return access in self.link_accesses

    def is_leading_role(self, role: str) -> bool:
        """Tell whether a team role gives ``MANAGE_TEAM``; unknown roles give nothing."""
        return OrganizationCapability.MANAGE_TEAM in self.team_roles.get(role, frozenset())

    def is_managing_access(self, access: str) -> bool:
        """Tell whether a link access gives ``MANAGE_PROJECT``; unknown accesses give nothing."""
        return OrganizationCapability.MANAGE_PROJECT in self.link_accesses.get(access, frozenset())

    def grant(self, role: str, access: str) -> frozenset[str]:
        """Find the capabilities a member in a team role holds on a project the team is linked to.

        Parameters
        ----------
        role : str
            Team role of the member.
        access : str
            Link access of the team.

        Returns
        -------
        frozenset[str]
            The capabilities both give; unknown names give nothing.
        """
        return self.team_roles.get(role, frozenset()) & self.link_accesses.get(access, frozenset())
