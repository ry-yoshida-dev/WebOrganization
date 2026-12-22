"""Capabilities and the roles giving them: what members may do in the organization, its teams and projects."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Self

from .models import CapabilityScope, OrganizationCapability

_ORGANIZATION: frozenset[str] = OrganizationCapability.of_scope(CapabilityScope.ORGANIZATION)
_TEAM: frozenset[str] = OrganizationCapability.of_scope(CapabilityScope.TEAM)
_PROJECT: frozenset[str] = OrganizationCapability.of_scope(CapabilityScope.PROJECT)


def _standard_organization_roles() -> dict[str, frozenset[str]]:
    return {
        "administrator": _ORGANIZATION,
        "member": frozenset({OrganizationCapability.CREATE_TEAMS, OrganizationCapability.CREATE_PROJECTS}),
    }


@dataclass(frozen=True)
class AccessModel:
    """Capabilities and the roles giving them: what members may do in the organization, its teams and projects.

    A capability is a name for something that may be done, such as ``"files.delete"``, held in the whole
    organization, in one team, or on one project. The application declares its own for projects and for the
    organization; the organization adds those of ``OrganizationCapability``.

    Every member plays an organization role. A member of a team plays a team role in it, and holds on each project
    the team is linked to what both the role and the link access give. A member may also play a project role in a
    project directly, holding what it gives. Through several of these, a member holds what any of them gives.

    Nobody gives a role holding more than they hold themselves, nor changes the role of someone holding more, so
    that no capability can be taken without being given. Three kinds of role keep each thing in hand, and the
    organization refuses to lose the last member playing one:

    - An administrative organization role gives every organization capability.
    - A leading team role gives every team capability of ``OrganizationCapability``, and every project capability of
      it too, so that a team linked with a managing access always has someone managing the project.
    - A managing project role, or link access, gives every project capability of ``OrganizationCapability``.

    Roles and link accesses are kept by name, so a changed definition applies to existing members and links.

    Parameters
    ----------
    project_capabilities : frozenset[str]
        Capabilities on projects the application declares, beside those of the organization.
    team_roles : Mapping[str, frozenset[str]]
        Capabilities each team role gives, by name: team capabilities, and project capabilities on the projects the
        team is linked to, as far as the link access gives them.
    link_accesses : Mapping[str, frozenset[str]]
        Project capabilities each link access gives the team, by name.
    project_roles : Mapping[str, frozenset[str]]
        Project capabilities each project role gives, by name.
    team_creator_role : str
        Team role given to the member creating a team; it must be leading.
    project_creator_role : str
        Project role given to the member creating a project not under a team; it must be managing.
    owner_link_access : str
        Link access given to the team a project is created under; it must be managing.
    organization_capabilities : frozenset[str]
        Capabilities in the whole organization the application declares, beside those of the organization.
    organization_roles : Mapping[str, frozenset[str]]
        Organization capabilities each organization role gives, by name. Some role must be administrative. By
        default, ``administrator`` gives every capability of the organization, and ``member`` creating teams and
        projects.
    default_organization_role : str
        Organization role of members joining by themselves or added without one.

    Raises
    ------
    ValueError
        If a name is empty, a declared capability is one of the organization or declared for both scopes, a role or
        access gives a capability it may not, no organization role is administrative, or a default or creator role
        or the owner access is unknown or does not give what it must.
    """

    project_capabilities: frozenset[str]
    team_roles: Mapping[str, frozenset[str]]
    link_accesses: Mapping[str, frozenset[str]]
    project_roles: Mapping[str, frozenset[str]]
    team_creator_role: str
    project_creator_role: str
    owner_link_access: str
    organization_capabilities: frozenset[str] = frozenset()
    organization_roles: Mapping[str, frozenset[str]] = field(default_factory=_standard_organization_roles)
    default_organization_role: str = "member"

    def __post_init__(self) -> None:
        """Check the definitions, and keep them from being changed afterwards."""
        self._check_names()
        self._check_given("organization role", self.organization_roles, self.all_organization_capabilities)
        self._check_given("team role", self.team_roles, self.all_team_role_capabilities)
        self._check_given("link access", self.link_accesses, self.all_project_capabilities)
        self._check_given("project role", self.project_roles, self.all_project_capabilities)
        if not any(self.is_administrative_role(role) for role in self.organization_roles):
            raise ValueError("some organization role must give every organization capability")
        if not self.is_organization_role(self.default_organization_role):
            raise ValueError(f"default_organization_role {self.default_organization_role!r} is not defined")
        for role, given in self.team_roles.items():
            if _TEAM <= given and not _PROJECT <= given:
                raise ValueError(f"team role {role!r} gives every team capability, so it must give {sorted(_PROJECT)}")
        if not self.is_leading_role(self.team_creator_role):
            raise ValueError(f"team_creator_role {self.team_creator_role!r} must be a team role giving {sorted(_TEAM)}")
        if not self.is_managing_project_role(self.project_creator_role):
            raise ValueError(
                f"project_creator_role {self.project_creator_role!r} must be a project role giving {sorted(_PROJECT)}"
            )
        if not self.is_managing_access(self.owner_link_access):
            raise ValueError(
                f"owner_link_access {self.owner_link_access!r} must be a link access giving {sorted(_PROJECT)}"
            )
        for name in ("organization_roles", "team_roles", "link_accesses", "project_roles"):
            object.__setattr__(self, name, MappingProxyType(dict(getattr(self, name))))

    @classmethod
    def default(cls) -> Self:
        """Build the model of viewing and editing projects, with the standard organization roles.

        The capabilities are ``project.view`` and ``project.edit``. The team roles are ``leader``, ``editor`` and
        ``viewer``, the link accesses ``manage``, ``edit`` and ``view``, and the project roles ``manager``,
        ``editor`` and ``viewer``.

        Returns
        -------
        Self
            The access model.
        """
        view: str = "project.view"
        edit: str = "project.edit"
        return cls(
            project_capabilities=frozenset({view, edit}),
            team_roles={
                "leader": frozenset({view, edit}) | _PROJECT | _TEAM,
                "editor": frozenset({view, edit}),
                "viewer": frozenset({view}),
            },
            link_accesses={
                "view": frozenset({view}),
                "edit": frozenset({view, edit}),
                "manage": frozenset({view, edit}) | _PROJECT,
            },
            project_roles={
                "manager": frozenset({view, edit}) | _PROJECT,
                "editor": frozenset({view, edit}),
                "viewer": frozenset({view}),
            },
            team_creator_role="leader",
            project_creator_role="manager",
            owner_link_access="manage",
        )

    @property
    def all_organization_capabilities(self) -> frozenset[str]:
        """Every capability held in the whole organization: the application's and the organization's."""
        return self.organization_capabilities | _ORGANIZATION

    @property
    def all_project_capabilities(self) -> frozenset[str]:
        """Every capability held on a project: the application's and the organization's."""
        return self.project_capabilities | _PROJECT

    @property
    def all_team_role_capabilities(self) -> frozenset[str]:
        """Every capability a team role may give: those held in a team and those held on a project."""
        return self.all_project_capabilities | _TEAM

    def is_organization_role(self, role: str) -> bool:
        """Tell whether an organization role is defined."""
        return role in self.organization_roles

    def is_team_role(self, role: str) -> bool:
        """Tell whether a team role is defined."""
        return role in self.team_roles

    def is_link_access(self, access: str) -> bool:
        """Tell whether a link access is defined."""
        return access in self.link_accesses

    def is_project_role(self, role: str) -> bool:
        """Tell whether a project role is defined."""
        return role in self.project_roles

    def organization_role_capabilities(self, role: str) -> frozenset[str]:
        """Find what an organization role gives; unknown roles give nothing."""
        return self.organization_roles.get(role, frozenset())

    def team_role_capabilities(self, role: str) -> frozenset[str]:
        """Find what a team role gives; unknown roles give nothing."""
        return self.team_roles.get(role, frozenset())

    def project_role_capabilities(self, role: str) -> frozenset[str]:
        """Find what a project role gives; unknown roles give nothing."""
        return self.project_roles.get(role, frozenset())

    def is_administrative_role(self, role: str) -> bool:
        """Tell whether an organization role gives every organization capability; unknown roles do not."""
        return self.is_organization_role(role) and self.all_organization_capabilities <= self.organization_roles[role]

    def is_leading_role(self, role: str) -> bool:
        """Tell whether a team role gives every team capability of the organization; unknown roles do not."""
        return _TEAM <= self.team_role_capabilities(role)

    def is_managing_access(self, access: str) -> bool:
        """Tell whether a link access gives every project capability of the organization; unknown ones do not."""
        return _PROJECT <= self.link_accesses.get(access, frozenset())

    def is_managing_project_role(self, role: str) -> bool:
        """Tell whether a project role gives every project capability of the organization; unknown roles do not."""
        return _PROJECT <= self.project_role_capabilities(role)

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
        return self.team_role_capabilities(role) & self.link_accesses.get(access, frozenset())

    def _check_names(self) -> None:
        names: list[str] = [
            *self.organization_capabilities,
            *self.project_capabilities,
            *self.organization_roles,
            *self.team_roles,
            *self.link_accesses,
            *self.project_roles,
        ]
        if any(not name for name in names):
            raise ValueError("capabilities, roles and link accesses must have non-empty names")
        reserved: frozenset[str] = frozenset(OrganizationCapability)
        declared: frozenset[str] = self.organization_capabilities | self.project_capabilities
        if declared & reserved:
            raise ValueError(f"capabilities must not declare those of the organization: {sorted(declared & reserved)}")
        both: frozenset[str] = self.organization_capabilities & self.project_capabilities
        if both:
            raise ValueError(
                f"capabilities must not be declared for both the organization and projects: {sorted(both)}"
            )

    @staticmethod
    def _check_given(kind: str, definitions: Mapping[str, frozenset[str]], allowed: frozenset[str]) -> None:
        for name, given in definitions.items():
            if not given <= allowed:
                raise ValueError(f"{kind} {name!r} gives capabilities it may not: {sorted(given - allowed)}")
