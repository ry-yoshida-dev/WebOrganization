import pytest
from conftest import (
    CAN_EDIT,
    CAN_MANAGE,
    CAN_VIEW,
    EDIT,
    EDITOR,
    LEADER,
    MANAGE,
    MANAGER,
    NOTHING,
    PROJECT_EDIT,
    PROJECT_VIEW,
    VIEW,
    VIEWER,
    OrganizationFactory,
)
from refusal import refused

from web_organization_server import (
    LinkState,
    OrganizationErrorCode,
    OrganizationPolicy,
    WebOrganization,
)


def test_the_creator_manages_the_project(organization: WebOrganization) -> None:
    summary = organization.projects.create("alice", "Site")
    assert summary.capabilities == CAN_MANAGE
    detail = organization.projects.get("alice", summary.project.project_id)
    assert [(m.account_id, m.role) for m in detail.memberships] == [("alice", MANAGER)]


def test_a_project_created_under_a_team_is_managed_by_its_leaders(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    organization.teams.set_member("alice", team_id, "bob", EDITOR)
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.create("bob", "Site", owner_team_id=team_id)
    project_id = organization.projects.create("alice", "Site", owner_team_id=team_id).project.project_id
    assert organization.projects.get("alice", project_id).memberships == []
    assert organization.projects.capabilities_of("alice", project_id) == CAN_MANAGE
    assert organization.projects.capabilities_of("bob", project_id) == CAN_EDIT
    organization.teams.set_member("alice", team_id, "carol", LEADER)
    assert organization.projects.capabilities_of("carol", project_id) == CAN_MANAGE


def test_policy_can_require_an_owner_team(make_organization: OrganizationFactory) -> None:
    organization = make_organization(OrganizationPolicy(is_owner_team_required=True))
    with refused(OrganizationErrorCode.OWNER_TEAM_REQUIRED):
        organization.projects.create("alice", "Site")


@pytest.mark.parametrize(
    ("role", "access", "expected"),
    [
        (LEADER, MANAGE, CAN_MANAGE),
        (LEADER, EDIT, CAN_EDIT),
        (EDITOR, MANAGE, CAN_EDIT),
        (EDITOR, VIEW, CAN_VIEW),
        (VIEWER, MANAGE, CAN_VIEW),
    ],
)
def test_capabilities_follow_the_role_and_the_link(
    organization: WebOrganization, role: str, access: str, expected: frozenset[str]
) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    organization.teams.set_member("alice", team_id, "bob", role)
    if role != LEADER:
        organization.teams.set_member("alice", team_id, "alice", LEADER)
    project_id = organization.projects.create("carol", "Site").project.project_id
    assert organization.links.propose("carol", team_id, project_id, access) is LinkState.ACTIVE
    assert organization.projects.capabilities_of("bob", project_id) == expected


def test_capabilities_of_several_teams_add_up(organization: WebOrganization) -> None:
    viewers = organization.teams.create("alice", "Viewers").team.team_id
    editors = organization.teams.create("alice", "Editors").team.team_id
    organization.teams.set_member("alice", viewers, "bob", VIEWER)
    organization.teams.set_member("alice", editors, "bob", EDITOR)
    project_id = organization.projects.create("carol", "Site").project.project_id
    organization.links.propose("carol", viewers, project_id, EDIT)
    organization.links.propose("carol", editors, project_id, EDIT)
    assert organization.projects.capabilities_of("bob", project_id) == CAN_EDIT
    assert {s.project.project_id: s.capabilities for s in organization.projects.list("bob")} == {project_id: CAN_EDIT}


def test_projects_are_hidden_from_those_who_may_not_use_them(organization: WebOrganization) -> None:
    project_id = organization.projects.create("alice", "Site").project.project_id
    assert organization.projects.list("bob") == []
    with refused(OrganizationErrorCode.PROJECT_NOT_FOUND):
        organization.projects.get("bob", project_id)
    with refused(OrganizationErrorCode.PROJECT_NOT_FOUND):
        organization.projects.require_access("bob", project_id, PROJECT_VIEW)
    assert organization.projects.capabilities_of("admin", project_id) == CAN_MANAGE


def test_an_open_list_shows_every_project(make_organization: OrganizationFactory) -> None:
    organization = make_organization(OrganizationPolicy(is_project_list_open=True))
    project_id = organization.projects.create("alice", "Site").project.project_id
    [summary] = organization.projects.list("bob")
    assert summary.project.project_id == project_id
    assert summary.capabilities == NOTHING


def test_missing_capabilities_are_forbidden(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    organization.teams.set_member("alice", team_id, "bob", VIEWER)
    project_id = organization.projects.create("alice", "Site").project.project_id
    organization.links.propose("alice", team_id, project_id, EDIT)
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.require_access("bob", project_id, PROJECT_EDIT)
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.rename("bob", project_id, "Other")
    access = organization.projects.require_access("bob", project_id, PROJECT_VIEW)
    assert access.capabilities == CAN_VIEW


def test_a_project_always_has_a_manager(organization: WebOrganization) -> None:
    project_id = organization.projects.create("alice", "Site").project.project_id
    with refused(OrganizationErrorCode.LAST_PROJECT_MANAGER):
        organization.projects.remove_member("alice", project_id, "alice")
    with refused(OrganizationErrorCode.LAST_PROJECT_MANAGER):
        organization.projects.set_member("alice", project_id, "alice", EDITOR)
    with refused(OrganizationErrorCode.MEMBER_NOT_FOUND):
        organization.projects.remove_member("alice", project_id, "bob")
    organization.projects.set_member("alice", project_id, "bob", MANAGER)
    organization.projects.remove_member("alice", project_id, "alice")
    assert organization.projects.capabilities_of("alice", project_id) == NOTHING


def test_renaming_and_deleting(organization: WebOrganization) -> None:
    project_id = organization.projects.create("alice", "Site").project.project_id
    assert organization.projects.rename("alice", project_id, "Shop").project.name == "Shop"
    organization.projects.delete("alice", project_id)
    assert organization.projects.capabilities_of("alice", project_id) == NOTHING
    with refused(OrganizationErrorCode.PROJECT_NOT_FOUND):
        organization.projects.get("alice", project_id)


def test_the_application_enrolls_a_project_under_its_own_identifier(organization: WebOrganization) -> None:
    project = organization.projects.enroll("kept-1", "Site", "alice")
    assert project.project_id == "kept-1"
    assert organization.projects.exists("kept-1")
    assert not organization.projects.exists("kept-2")
    assert organization.projects.capabilities_of("alice", "kept-1") == CAN_MANAGE
    assert organization.projects.capabilities_of("bob", "kept-1") == NOTHING


def test_enrolling_refuses_a_taken_identifier_and_an_unknown_manager(organization: WebOrganization) -> None:
    organization.projects.enroll("kept-1", "Site", "alice")
    with refused(OrganizationErrorCode.PROJECT_EXISTS):
        organization.projects.enroll("kept-1", "Other", "bob")
    with refused(OrganizationErrorCode.MEMBER_NOT_FOUND):
        organization.projects.enroll("kept-2", "Site", "stranger")
    assert not organization.projects.exists("kept-2")
    with refused(OrganizationErrorCode.INVALID_NAME):
        organization.projects.enroll("kept-2", "   ", "alice")
    assert not organization.projects.exists("kept-2")
    with pytest.raises(ValueError):
        organization.projects.enroll("", "Site", "alice")


def test_enrolling_ignores_the_owner_team_requirement(make_organization: OrganizationFactory) -> None:
    organization = make_organization(OrganizationPolicy(is_owner_team_required=True))
    organization.projects.enroll("kept-1", "Site", "alice")
    assert organization.projects.capabilities_of("alice", "kept-1") == CAN_MANAGE


def test_the_application_finds_the_projects_an_account_holds(organization: WebOrganization) -> None:
    organization.projects.enroll("kept-1", "Site", "alice")
    organization.projects.enroll("kept-2", "Depot", "bob")
    organization.projects.set_member("bob", "kept-2", "alice", VIEWER)
    assert organization.projects.find_held_projects("alice") == {"kept-1": CAN_MANAGE, "kept-2": CAN_VIEW}
    assert organization.projects.find_held_projects("carol") == {}
    assert organization.projects.find_held_projects("stranger") == {}
