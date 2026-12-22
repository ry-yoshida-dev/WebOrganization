from conftest import OrganizationFactory
from refusal import refused

from web_organization_server import (
    MemberRole,
    OrganizationErrorCode,
    OrganizationPolicy,
    ProjectPermission,
    TeamRole,
    WebOrganization,
)


def test_joining_is_closed_by_default(organization: WebOrganization) -> None:
    with refused(OrganizationErrorCode.JOINING_CLOSED):
        organization.members.join("eve", "Eve")


def test_joining_when_open(make_organization: OrganizationFactory) -> None:
    organization = make_organization(OrganizationPolicy(is_joining_open=True))
    member = organization.members.join("eve", "  Eve  ")
    assert member.display_name == "Eve"
    assert member.role is MemberRole.MEMBER
    with refused(OrganizationErrorCode.MEMBER_EXISTS):
        organization.members.join("eve", "Eve")


def test_names_are_checked(organization: WebOrganization) -> None:
    with refused(OrganizationErrorCode.INVALID_NAME):
        organization.members.enroll("eve", "   ", MemberRole.MEMBER)
    with refused(OrganizationErrorCode.INVALID_NAME):
        organization.members.enroll("eve", "x" * 101, MemberRole.MEMBER)
    with refused(OrganizationErrorCode.INVALID_NAME):
        organization.members.enroll("eve", "E\nve", MemberRole.MEMBER)


def test_only_administrators_add_members(organization: WebOrganization) -> None:
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.add("alice", "eve", "Eve", MemberRole.MEMBER)
    assert organization.members.add("admin", "eve", "Eve", MemberRole.MEMBER).account_id == "eve"


def test_members_rename_themselves_but_not_others(organization: WebOrganization) -> None:
    assert organization.members.update("alice", "alice", display_name="Alicia").display_name == "Alicia"
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.update("alice", "bob", display_name="Robert")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.update("alice", "alice", role=MemberRole.ADMINISTRATOR)


def test_the_last_administrator_stays(organization: WebOrganization) -> None:
    with refused(OrganizationErrorCode.LAST_ADMINISTRATOR):
        organization.members.update("admin", "admin", role=MemberRole.MEMBER)
    with refused(OrganizationErrorCode.LAST_ADMINISTRATOR):
        organization.members.remove("admin", "admin")
    organization.members.update("admin", "alice", role=MemberRole.ADMINISTRATOR)
    organization.members.update("alice", "admin", role=MemberRole.MEMBER)
    assert organization.members.find("admin").role is MemberRole.MEMBER


def test_strangers_are_not_members(organization: WebOrganization) -> None:
    with refused(OrganizationErrorCode.NOT_A_MEMBER):
        organization.members.list("eve")


def test_leaving_keeps_teams_and_projects_held(organization: WebOrganization) -> None:
    team = organization.teams.create("alice", "Design").team
    project = organization.projects.create("bob", "Site").project
    with refused(OrganizationErrorCode.LAST_TEAM_LEADER):
        organization.members.remove("alice", "alice")
    with refused(OrganizationErrorCode.LAST_PROJECT_MANAGER):
        organization.members.remove("admin", "bob")
    organization.teams.set_member("alice", team.team_id, "carol", TeamRole.LEADER)
    organization.projects.add_manager("bob", project.project_id, "carol")
    organization.members.remove("alice", "alice")
    organization.members.remove("admin", "bob")
    assert [member.account_id for member in organization.members.list("carol")] == ["admin", "carol", "dave"]
    assert organization.projects.permission_of("carol", project.project_id) is ProjectPermission.MANAGE


def test_members_leave_but_do_not_remove_others(organization: WebOrganization) -> None:
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.remove("alice", "bob")
    organization.members.remove("bob", "bob")
    with refused(OrganizationErrorCode.MEMBER_NOT_FOUND):
        organization.members.remove("admin", "bob")
