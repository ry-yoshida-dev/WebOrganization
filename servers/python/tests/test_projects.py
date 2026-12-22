import pytest
from conftest import OrganizationFactory
from refusal import refused

from web_organization_server import (
    LinkState,
    OrganizationErrorCode,
    OrganizationPolicy,
    ProjectPermission,
    TeamRole,
    WebOrganization,
)


def test_the_creator_manages_the_project(organization: WebOrganization) -> None:
    summary = organization.projects.create("alice", "Site")
    assert summary.permission is ProjectPermission.MANAGE
    detail = organization.projects.get("alice", summary.project.project_id)
    assert [manager.account_id for manager in detail.managers] == ["alice"]


def test_a_project_created_under_a_team_is_managed_by_its_leaders(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    organization.teams.set_member("alice", team_id, "bob", TeamRole.EDITOR)
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.create("bob", "Site", owner_team_id=team_id)
    project_id = organization.projects.create("alice", "Site", owner_team_id=team_id).project.project_id
    assert organization.projects.get("alice", project_id).managers == []
    assert organization.projects.permission_of("alice", project_id) is ProjectPermission.MANAGE
    assert organization.projects.permission_of("bob", project_id) is ProjectPermission.EDIT
    organization.teams.set_member("alice", team_id, "carol", TeamRole.LEADER)
    assert organization.projects.permission_of("carol", project_id) is ProjectPermission.MANAGE


def test_policy_can_require_an_owner_team(make_organization: OrganizationFactory) -> None:
    organization = make_organization(OrganizationPolicy(is_owner_team_required=True))
    with refused(OrganizationErrorCode.OWNER_TEAM_REQUIRED):
        organization.projects.create("alice", "Site")


@pytest.mark.parametrize(
    ("role", "access", "expected"),
    [
        (TeamRole.LEADER, ProjectPermission.MANAGE, ProjectPermission.MANAGE),
        (TeamRole.LEADER, ProjectPermission.EDIT, ProjectPermission.EDIT),
        (TeamRole.EDITOR, ProjectPermission.MANAGE, ProjectPermission.EDIT),
        (TeamRole.EDITOR, ProjectPermission.VIEW, ProjectPermission.VIEW),
        (TeamRole.VIEWER, ProjectPermission.MANAGE, ProjectPermission.VIEW),
    ],
)
def test_permission_follows_the_role_and_the_link(
    organization: WebOrganization, role: TeamRole, access: ProjectPermission, expected: ProjectPermission
) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    organization.teams.set_member("alice", team_id, "bob", role)
    if role is not TeamRole.LEADER:
        organization.teams.set_member("alice", team_id, "alice", TeamRole.LEADER)
    project_id = organization.projects.create("carol", "Site").project.project_id
    assert organization.links.propose("carol", team_id, project_id, access) is LinkState.ACTIVE
    assert organization.projects.permission_of("bob", project_id) is expected


def test_the_highest_permission_wins(organization: WebOrganization) -> None:
    viewers = organization.teams.create("alice", "Viewers").team.team_id
    editors = organization.teams.create("alice", "Editors").team.team_id
    organization.teams.set_member("alice", viewers, "bob", TeamRole.VIEWER)
    organization.teams.set_member("alice", editors, "bob", TeamRole.EDITOR)
    project_id = organization.projects.create("carol", "Site").project.project_id
    organization.links.propose("carol", viewers, project_id, ProjectPermission.EDIT)
    organization.links.propose("carol", editors, project_id, ProjectPermission.EDIT)
    assert organization.projects.permission_of("bob", project_id) is ProjectPermission.EDIT
    assert {s.project.project_id: s.permission for s in organization.projects.list("bob")} == {
        project_id: ProjectPermission.EDIT
    }


def test_projects_are_hidden_from_those_who_may_not_use_them(organization: WebOrganization) -> None:
    project_id = organization.projects.create("alice", "Site").project.project_id
    assert organization.projects.list("bob") == []
    with refused(OrganizationErrorCode.PROJECT_NOT_FOUND):
        organization.projects.get("bob", project_id)
    with refused(OrganizationErrorCode.PROJECT_NOT_FOUND):
        organization.projects.require_access("bob", project_id, ProjectPermission.VIEW)
    assert organization.projects.permission_of("admin", project_id) is ProjectPermission.MANAGE


def test_an_open_list_shows_every_project(make_organization: OrganizationFactory) -> None:
    organization = make_organization(OrganizationPolicy(is_project_list_open=True))
    project_id = organization.projects.create("alice", "Site").project.project_id
    [summary] = organization.projects.list("bob")
    assert summary.project.project_id == project_id
    assert summary.permission is None


def test_too_little_permission_is_forbidden(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    organization.teams.set_member("alice", team_id, "bob", TeamRole.VIEWER)
    project_id = organization.projects.create("alice", "Site").project.project_id
    organization.links.propose("alice", team_id, project_id, ProjectPermission.EDIT)
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.require_access("bob", project_id, ProjectPermission.EDIT)
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.rename("bob", project_id, "Other")
    access = organization.projects.require_access("bob", project_id, ProjectPermission.VIEW)
    assert access.permission is ProjectPermission.VIEW


def test_a_project_always_has_a_manager(organization: WebOrganization) -> None:
    project_id = organization.projects.create("alice", "Site").project.project_id
    with refused(OrganizationErrorCode.LAST_PROJECT_MANAGER):
        organization.projects.remove_manager("alice", project_id, "alice")
    with refused(OrganizationErrorCode.MEMBER_NOT_FOUND):
        organization.projects.remove_manager("alice", project_id, "bob")
    organization.projects.add_manager("alice", project_id, "bob")
    organization.projects.remove_manager("alice", project_id, "alice")
    assert organization.projects.permission_of("alice", project_id) is None


def test_renaming_and_deleting(organization: WebOrganization) -> None:
    project_id = organization.projects.create("alice", "Site").project.project_id
    assert organization.projects.rename("alice", project_id, "Shop").project.name == "Shop"
    organization.projects.delete("alice", project_id)
    assert organization.projects.permission_of("alice", project_id) is None
    with refused(OrganizationErrorCode.PROJECT_NOT_FOUND):
        organization.projects.get("alice", project_id)
