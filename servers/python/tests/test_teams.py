from dataclasses import replace

from conftest import CAN_MANAGE, EDITOR, LEADER, MANAGER, NOTHING, VIEWER, OrganizationFactory
from refusal import refused

from web_organization_server import (
    AccessModel,
    OrganizationCapability,
    OrganizationErrorCode,
    OrganizationPolicy,
    WebOrganization,
)


def test_the_creator_leads_the_team(organization: WebOrganization) -> None:
    summary = organization.teams.create("alice", "Design")
    assert summary.role == LEADER
    detail = organization.teams.get("bob", summary.team.team_id)
    assert [(m.account_id, m.role) for m in detail.memberships] == [("alice", LEADER)]
    assert detail.members["alice"].display_name == "Alice"


def test_organization_roles_can_keep_members_from_creating_teams(make_organization: OrganizationFactory) -> None:
    roles: dict[str, frozenset[str]] = {
        "administrator": AccessModel.default().organization_roles["administrator"],
        "member": frozenset(),
    }
    model = replace(AccessModel.default(), organization_roles=roles)
    assert OrganizationCapability.CREATE_TEAMS not in model.organization_roles["member"]
    organization = make_organization(OrganizationPolicy(access_model=model))
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.teams.create("alice", "Design")
    organization.teams.create("admin", "Design")


def test_leaders_manage_members(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    organization.teams.set_member("alice", team_id, "bob", EDITOR)
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.teams.set_member("bob", team_id, "carol", VIEWER)
    with refused(OrganizationErrorCode.MEMBER_NOT_FOUND):
        organization.teams.set_member("alice", team_id, "eve", VIEWER)
    organization.teams.set_member("admin", team_id, "carol", VIEWER)
    roles = {summary.team.team_id: summary.role for summary in organization.teams.list("bob")}
    assert roles == {team_id: EDITOR}


def test_a_team_always_has_a_leader(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    with refused(OrganizationErrorCode.LAST_TEAM_LEADER):
        organization.teams.set_member("alice", team_id, "alice", EDITOR)
    with refused(OrganizationErrorCode.LAST_TEAM_LEADER):
        organization.teams.remove_member("alice", team_id, "alice")
    organization.teams.set_member("alice", team_id, "bob", LEADER)
    organization.teams.set_member("bob", team_id, "alice", EDITOR)
    organization.teams.remove_member("alice", team_id, "alice")
    assert [m.account_id for m in organization.teams.get("bob", team_id).memberships] == ["bob"]


def test_members_leave_teams_by_themselves(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    organization.teams.set_member("alice", team_id, "bob", EDITOR)
    organization.teams.set_member("alice", team_id, "carol", EDITOR)
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.teams.remove_member("bob", team_id, "carol")
    organization.teams.remove_member("bob", team_id, "bob")
    with refused(OrganizationErrorCode.MEMBER_NOT_FOUND):
        organization.teams.remove_member("alice", team_id, "bob")


def test_renaming_and_deleting(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.teams.rename("bob", team_id, "Art")
    assert organization.teams.rename("alice", team_id, "Art").team.name == "Art"
    organization.teams.delete("alice", team_id)
    with refused(OrganizationErrorCode.TEAM_NOT_FOUND):
        organization.teams.get("alice", team_id)


def test_a_team_managing_a_project_alone_is_not_deleted(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    project_id = organization.projects.create("alice", "Site", owner_team_id=team_id).project.project_id
    with refused(OrganizationErrorCode.LAST_PROJECT_MANAGER):
        organization.teams.delete("alice", team_id)
    organization.projects.set_member("alice", project_id, "bob", MANAGER)
    organization.teams.delete("alice", team_id)
    assert organization.projects.capabilities_of("alice", project_id) == NOTHING
    assert organization.projects.capabilities_of("bob", project_id) == CAN_MANAGE


def test_links_of_a_team_are_shown_to_its_members_only(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    organization.projects.create("alice", "Secret", owner_team_id=team_id)
    assert len(organization.teams.get("alice", team_id).links) == 1
    assert len(organization.teams.get("admin", team_id).links) == 1
    outsider_view = organization.teams.get("bob", team_id)
    assert (outsider_view.links, outsider_view.projects) == ([], {})
