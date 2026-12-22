import pytest
from conftest import ADMINISTRATOR, CAN_MANAGE, LEADER, MANAGER, MEMBER, OrganizationFactory
from refusal import refused

from web_organization_server import (
    OrganizationErrorCode,
    OrganizationPolicy,
    WebOrganization,
)


def test_joining_is_closed_by_default(organization: WebOrganization) -> None:
    with refused(OrganizationErrorCode.JOINING_CLOSED):
        organization.members.join("eve", "Eve")


def test_joining_when_open(make_organization: OrganizationFactory) -> None:
    organization = make_organization(OrganizationPolicy(is_joining_open=True))
    member = organization.members.join("eve", "  Eve  ")
    assert member.display_name == "Eve"
    assert member.role == MEMBER
    with refused(OrganizationErrorCode.MEMBER_EXISTS):
        organization.members.join("eve", "Eve")


def test_names_are_checked(organization: WebOrganization) -> None:
    with refused(OrganizationErrorCode.INVALID_NAME):
        organization.members.enroll("eve", "   ", MEMBER)
    with refused(OrganizationErrorCode.INVALID_NAME):
        organization.members.enroll("eve", "x" * 101, MEMBER)
    with refused(OrganizationErrorCode.INVALID_NAME):
        organization.members.enroll("eve", "E\nve", MEMBER)


def test_only_administrators_add_members(organization: WebOrganization) -> None:
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.add("alice", "eve", "Eve", MEMBER)
    assert organization.members.add("admin", "eve", "Eve", MEMBER).account_id == "eve"


def test_members_rename_themselves_but_not_others(organization: WebOrganization) -> None:
    assert organization.members.update("alice", "alice", display_name="Alicia").display_name == "Alicia"
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.update("alice", "bob", display_name="Robert")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.update("alice", "alice", role=ADMINISTRATOR)


def test_the_last_administrator_stays(organization: WebOrganization) -> None:
    with refused(OrganizationErrorCode.LAST_ADMINISTRATOR):
        organization.members.update("admin", "admin", role=MEMBER)
    with refused(OrganizationErrorCode.LAST_ADMINISTRATOR):
        organization.members.remove("admin", "admin")
    organization.members.update("admin", "alice", role=ADMINISTRATOR)
    organization.members.update("alice", "admin", role=MEMBER)
    assert organization.members.find("admin").role == MEMBER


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
    organization.teams.set_member("alice", team.team_id, "carol", LEADER)
    organization.projects.set_member("bob", project.project_id, "carol", MANAGER)
    organization.members.remove("alice", "alice")
    organization.members.remove("admin", "bob")
    assert [member.account_id for member in organization.members.list("carol")] == ["admin", "carol", "dave"]
    assert organization.projects.capabilities_of("carol", project.project_id) == CAN_MANAGE


def test_members_leave_but_do_not_remove_others(organization: WebOrganization) -> None:
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.remove("alice", "bob")
    organization.members.remove("bob", "bob")
    with refused(OrganizationErrorCode.MEMBER_NOT_FOUND):
        organization.members.remove("admin", "bob")


def test_the_application_assigns_roles(organization: WebOrganization) -> None:
    joined = organization.members.assign("eve", "Eve", ADMINISTRATOR)
    assert (joined.display_name, joined.role) == ("Eve", ADMINISTRATOR)

    organization.members.assign("alice", "Someone else", ADMINISTRATOR)
    alice = organization.members.find("alice")
    assert (alice.display_name, alice.role) == ("Alice", ADMINISTRATOR)

    organization.members.assign("eve", "Eve", MEMBER)
    organization.members.assign("alice", "Alice", MEMBER)
    with refused(OrganizationErrorCode.LAST_ADMINISTRATOR):
        organization.members.assign("admin", "Admin", MEMBER)
    with refused(OrganizationErrorCode.UNKNOWN_ORGANIZATION_ROLE):
        organization.members.assign("bob", "Bob", "owner")


def test_the_application_admits_an_account_only_once(organization: WebOrganization) -> None:
    admitted = organization.members.admit("eve", "Eve")
    assert (admitted.display_name, admitted.role) == ("Eve", MEMBER)
    assert organization.members.admit("eve", "Someone").display_name == "Eve"
    assert organization.members.admit("admin", "Someone").role == ADMINISTRATOR


def test_admitting_checks_the_account_and_the_name(organization: WebOrganization) -> None:
    with pytest.raises(ValueError):
        organization.members.admit("", "Eve")
    with refused(OrganizationErrorCode.INVALID_NAME):
        organization.members.admit("eve", "   ")
    with refused(OrganizationErrorCode.INVALID_NAME):
        organization.members.admit("alice", "   ")
