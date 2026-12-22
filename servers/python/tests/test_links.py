from conftest import OrganizationFactory
from refusal import refused

from web_organization_server import (
    LinkSide,
    LinkState,
    OrganizationErrorCode,
    OrganizationPolicy,
    ProjectPermission,
    WebOrganization,
)


def test_project_led_managers_link_teams_at_once(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    project_id = organization.projects.create("bob", "Site").project.project_id
    with refused(OrganizationErrorCode.LINK_SIDE_NOT_ALLOWED):
        organization.links.propose("alice", team_id, project_id, ProjectPermission.EDIT)
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.links.propose("carol", team_id, project_id, ProjectPermission.EDIT)
    assert organization.links.propose("bob", team_id, project_id, ProjectPermission.EDIT) is LinkState.ACTIVE
    assert organization.projects.permission_of("alice", project_id) is ProjectPermission.EDIT


def test_mutual_links_wait_for_the_other_side(make_organization: OrganizationFactory) -> None:
    organization = make_organization(OrganizationPolicy.mutual())
    team_id = organization.teams.create("alice", "Design").team.team_id
    project_id = organization.projects.create("bob", "Site").project.project_id
    assert organization.links.propose("alice", team_id, project_id, ProjectPermission.EDIT) is LinkState.PENDING
    [request] = organization.projects.get("bob", project_id).requests
    assert request.requested_by == "alice"
    assert request.consented_sides == {LinkSide.TEAM}
    assert organization.projects.permission_of("alice", project_id) is None
    assert organization.links.propose("bob", team_id, project_id, ProjectPermission.EDIT) is LinkState.ACTIVE
    assert organization.projects.permission_of("alice", project_id) is ProjectPermission.EDIT
    assert organization.teams.get("alice", team_id).requests == []


def test_a_different_access_is_a_counter_proposal(make_organization: OrganizationFactory) -> None:
    organization = make_organization(OrganizationPolicy.mutual())
    team_id = organization.teams.create("alice", "Design").team.team_id
    project_id = organization.projects.create("bob", "Site").project.project_id
    organization.links.propose("alice", team_id, project_id, ProjectPermission.EDIT)
    assert organization.links.propose("bob", team_id, project_id, ProjectPermission.VIEW) is LinkState.PENDING
    [request] = organization.teams.get("alice", team_id).requests
    assert (request.access, request.consented_sides) == (ProjectPermission.VIEW, frozenset({LinkSide.PROJECT}))
    assert organization.links.propose("alice", team_id, project_id, ProjectPermission.VIEW) is LinkState.ACTIVE


def test_changing_access_keeps_the_old_one_meanwhile(make_organization: OrganizationFactory) -> None:
    organization = make_organization(OrganizationPolicy.mutual())
    team_id = organization.teams.create("alice", "Design").team.team_id
    project_id = organization.projects.create("bob", "Site").project.project_id
    organization.links.propose("alice", team_id, project_id, ProjectPermission.VIEW)
    organization.links.propose("bob", team_id, project_id, ProjectPermission.VIEW)
    assert organization.links.propose("alice", team_id, project_id, ProjectPermission.EDIT) is LinkState.PENDING
    assert organization.projects.permission_of("alice", project_id) is ProjectPermission.VIEW
    organization.links.withdraw_request("bob", team_id, project_id)
    assert organization.projects.get("bob", project_id).requests == []
    assert organization.projects.permission_of("alice", project_id) is ProjectPermission.VIEW


def test_team_led_teams_ask_to_join_projects_of_other_teams(make_organization: OrganizationFactory) -> None:
    organization = make_organization(OrganizationPolicy.team_led())
    owners = organization.teams.create("alice", "Owners").team.team_id
    guests = organization.teams.create("bob", "Guests").team.team_id
    project_id = organization.projects.create("alice", "Site", owner_team_id=owners).project.project_id
    with refused(OrganizationErrorCode.LINK_SIDE_NOT_ALLOWED):
        organization.links.propose("alice", guests, project_id, ProjectPermission.EDIT)
    assert organization.links.propose("bob", guests, project_id, ProjectPermission.EDIT) is LinkState.PENDING
    assert organization.links.propose("alice", guests, project_id, ProjectPermission.EDIT) is LinkState.ACTIVE
    with refused(OrganizationErrorCode.LINK_LIMIT_REACHED):
        organization.links.propose("admin", guests, project_id, ProjectPermission.MANAGE)


def test_administrators_stand_for_both_sides(make_organization: OrganizationFactory) -> None:
    organization = make_organization(OrganizationPolicy.mutual())
    team_id = organization.teams.create("alice", "Design").team.team_id
    project_id = organization.projects.create("bob", "Site").project.project_id
    assert organization.links.propose("admin", team_id, project_id, ProjectPermission.EDIT) is LinkState.ACTIVE


def test_limits_per_project_and_per_team(make_organization: OrganizationFactory) -> None:
    organization = make_organization(OrganizationPolicy(max_teams_per_project=1, max_projects_per_team=1))
    first = organization.teams.create("alice", "First").team.team_id
    second = organization.teams.create("alice", "Second").team.team_id
    site = organization.projects.create("bob", "Site").project.project_id
    shop = organization.projects.create("bob", "Shop").project.project_id
    organization.links.propose("bob", first, site, ProjectPermission.EDIT)
    with refused(OrganizationErrorCode.LINK_LIMIT_REACHED):
        organization.links.propose("bob", second, site, ProjectPermission.EDIT)
    with refused(OrganizationErrorCode.LINK_LIMIT_REACHED):
        organization.links.propose("bob", first, shop, ProjectPermission.EDIT)
    assert organization.links.propose("bob", first, site, ProjectPermission.VIEW) is LinkState.ACTIVE


def test_the_last_managing_link_stays(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    project_id = organization.projects.create("alice", "Site", owner_team_id=team_id).project.project_id
    with refused(OrganizationErrorCode.LAST_PROJECT_MANAGER):
        organization.links.propose("alice", team_id, project_id, ProjectPermission.EDIT)
    with refused(OrganizationErrorCode.LAST_PROJECT_MANAGER):
        organization.links.remove("alice", team_id, project_id)
    organization.projects.add_manager("alice", project_id, "bob")
    organization.links.remove("alice", team_id, project_id)
    with refused(OrganizationErrorCode.LINK_NOT_FOUND):
        organization.links.remove("bob", team_id, project_id)


def test_either_side_ends_a_link(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    project_id = organization.projects.create("bob", "Site").project.project_id
    organization.links.propose("bob", team_id, project_id, ProjectPermission.EDIT)
    organization.links.remove("alice", team_id, project_id)
    assert organization.projects.permission_of("alice", project_id) is None
