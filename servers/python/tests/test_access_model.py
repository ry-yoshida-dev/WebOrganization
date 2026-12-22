from collections.abc import Callable

import pytest

from web_organization_server import AccessModel, CapabilityScope, OrganizationCapability

PROJECT = OrganizationCapability.of_scope(CapabilityScope.PROJECT)
TEAM = OrganizationCapability.of_scope(CapabilityScope.TEAM)
ORGANIZATION = OrganizationCapability.of_scope(CapabilityScope.ORGANIZATION)
VIEW = "files.view"


def build(
    project_capabilities: frozenset[str] = frozenset({VIEW}),
    team_roles: dict[str, frozenset[str]] | None = None,
    link_accesses: dict[str, frozenset[str]] | None = None,
    project_roles: dict[str, frozenset[str]] | None = None,
    team_creator_role: str = "lead",
    project_creator_role: str = "owner",
    owner_link_access: str = "own",
    organization_capabilities: frozenset[str] = frozenset(),
    organization_roles: dict[str, frozenset[str]] | None = None,
    default_organization_role: str = "member",
) -> AccessModel:
    return AccessModel(
        project_capabilities=project_capabilities,
        team_roles=team_roles or {"lead": frozenset({VIEW}) | PROJECT | TEAM},
        link_accesses=link_accesses or {"own": frozenset({VIEW}) | PROJECT},
        project_roles=project_roles or {"owner": frozenset({VIEW}) | PROJECT},
        team_creator_role=team_creator_role,
        project_creator_role=project_creator_role,
        owner_link_access=owner_link_access,
        organization_capabilities=organization_capabilities,
        organization_roles=organization_roles or {"administrator": ORGANIZATION, "member": frozenset()},
        default_organization_role=default_organization_role,
    )


def test_every_capability_of_the_organization_has_a_scope() -> None:
    assert ORGANIZATION | TEAM | PROJECT == frozenset(OrganizationCapability)
    assert OrganizationCapability.MANAGE_TEAM_MEMBERS.scope is CapabilityScope.TEAM


def test_a_role_and_a_link_grant_what_both_give() -> None:
    model = AccessModel.default()
    assert model.grant("leader", "edit") == {"project.view", "project.edit"}
    assert model.grant("editor", "manage") == {"project.view", "project.edit"}
    assert model.grant("viewer", "manage") == {"project.view"}
    assert model.grant("leader", "manage") == {"project.view", "project.edit"} | PROJECT
    assert model.grant("ghost", "manage") == frozenset()


def test_the_default_organization_roles() -> None:
    model = AccessModel.default()
    assert model.is_administrative_role("administrator")
    assert model.organization_roles["member"] == {
        OrganizationCapability.CREATE_TEAMS,
        OrganizationCapability.CREATE_PROJECTS,
    }
    assert model.default_organization_role == "member"


def test_application_capabilities_of_the_organization_make_a_role_administrative() -> None:
    roles: dict[str, frozenset[str]] = {"administrator": ORGANIZATION | {"billing.manage"}, "member": frozenset()}
    model = build(organization_capabilities=frozenset({"billing.manage"}), organization_roles=roles)
    assert model.is_administrative_role("administrator")
    with pytest.raises(ValueError, match="every organization capability"):
        build(organization_capabilities=frozenset({"billing.manage"}))


def test_definitions_cannot_be_changed_afterwards() -> None:
    roles = {"lead": frozenset({VIEW}) | PROJECT | TEAM}
    model = build(team_roles=roles)
    roles["extra"] = frozenset()
    assert not model.is_team_role("extra")


@pytest.mark.parametrize(
    ("message", "make"),
    [
        ("non-empty", lambda: build(project_capabilities=frozenset({""}))),
        ("those of the organization", lambda: build(project_capabilities=frozenset({"project.manage"}))),
        (
            "both",
            lambda: build(organization_capabilities=frozenset({VIEW})),
        ),
        ("team role 'lead' gives", lambda: build(team_roles={"lead": frozenset({"files.edit"}) | PROJECT | TEAM})),
        ("link access 'own' gives", lambda: build(link_accesses={"own": PROJECT | {"team.manage"}})),
        ("project role 'owner' gives", lambda: build(project_roles={"owner": PROJECT | {"team.links"}})),
        (
            "organization role 'member' gives",
            lambda: build(organization_roles={"administrator": ORGANIZATION, "member": frozenset({VIEW})}),
        ),
        ("must give", lambda: build(team_roles={"lead": TEAM})),
        ("default_organization_role", lambda: build(default_organization_role="ghost")),
        ("team_creator_role", lambda: build(team_creator_role="ghost")),
        (
            "team_creator_role",
            lambda: build(team_roles={"lead": PROJECT | TEAM, "guest": frozenset()}, team_creator_role="guest"),
        ),
        ("project_creator_role", lambda: build(project_creator_role="ghost")),
        (
            "project_creator_role",
            lambda: build(project_roles={"owner": PROJECT, "reader": frozenset({VIEW})}, project_creator_role="reader"),
        ),
        ("owner_link_access", lambda: build(owner_link_access="ghost")),
        (
            "owner_link_access",
            lambda: build(link_accesses={"own": PROJECT, "read": frozenset({VIEW})}, owner_link_access="read"),
        ),
    ],
)
def test_inconsistent_definitions_are_refused(message: str, make: Callable[[], AccessModel]) -> None:
    with pytest.raises(ValueError, match=message):
        make()
