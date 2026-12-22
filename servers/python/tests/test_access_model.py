from collections.abc import Callable

import pytest

from web_organization_server import AccessModel, OrganizationCapability

MANAGE_PROJECT = OrganizationCapability.MANAGE_PROJECT
MANAGE_TEAM = OrganizationCapability.MANAGE_TEAM


def build(
    capabilities: frozenset[str] = frozenset({"files.view"}),
    team_roles: dict[str, frozenset[str]] | None = None,
    link_accesses: dict[str, frozenset[str]] | None = None,
    creator_role: str = "lead",
    owner_link_access: str = "own",
) -> AccessModel:
    return AccessModel(
        capabilities=capabilities,
        team_roles=team_roles or {"lead": frozenset({"files.view", MANAGE_PROJECT, MANAGE_TEAM})},
        link_accesses=link_accesses or {"own": frozenset({"files.view", MANAGE_PROJECT})},
        creator_role=creator_role,
        owner_link_access=owner_link_access,
    )


def test_a_role_and_a_link_grant_what_both_give() -> None:
    model = AccessModel.default()
    assert model.grant("leader", "edit") == {"project.view", "project.edit"}
    assert model.grant("editor", "manage") == {"project.view", "project.edit"}
    assert model.grant("viewer", "manage") == {"project.view"}
    assert model.grant("leader", "manage") == {"project.view", "project.edit", MANAGE_PROJECT}
    assert model.grant("ghost", "manage") == frozenset()


def test_definitions_cannot_be_changed_afterwards() -> None:
    roles = {"lead": frozenset({"files.view", MANAGE_PROJECT, MANAGE_TEAM})}
    model = build(team_roles=roles)
    roles["extra"] = frozenset()
    assert not model.is_team_role("extra")


@pytest.mark.parametrize(
    ("message", "make"),
    [
        ("non-empty", lambda: build(capabilities=frozenset({""}))),
        ("those of the organization", lambda: build(capabilities=frozenset({MANAGE_PROJECT}))),
        (
            "undeclared",
            lambda: build(team_roles={"lead": frozenset({"files.delete", MANAGE_PROJECT, MANAGE_TEAM})}),
        ),
        ("undeclared", lambda: build(link_accesses={"own": frozenset({"files.delete", MANAGE_PROJECT})})),
        ("only team roles", lambda: build(link_accesses={"own": frozenset({MANAGE_PROJECT, MANAGE_TEAM})})),
        ("must also give MANAGE_PROJECT", lambda: build(team_roles={"lead": frozenset({MANAGE_TEAM})})),
        ("creator_role", lambda: build(creator_role="ghost")),
        (
            "creator_role",
            lambda: build(
                team_roles={"lead": frozenset({MANAGE_PROJECT, MANAGE_TEAM}), "guest": frozenset()},
                creator_role="guest",
            ),
        ),
        ("owner_link_access", lambda: build(owner_link_access="ghost")),
        (
            "owner_link_access",
            lambda: build(
                link_accesses={"own": frozenset({MANAGE_PROJECT}), "read": frozenset({"files.view"})},
                owner_link_access="read",
            ),
        ),
    ],
)
def test_inconsistent_definitions_are_refused(message: str, make: Callable[[], AccessModel]) -> None:
    with pytest.raises(ValueError, match=message):
        make()
