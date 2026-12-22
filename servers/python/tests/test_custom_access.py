from pathlib import Path
from typing import Annotated

import pytest
from conftest import ADMINISTRATOR, account_from_header
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from refusal import refused

from web_organization_server import (
    AccessModel,
    CapabilityScope,
    LinkState,
    Member,
    OrganizationCapability,
    OrganizationErrorCode,
    OrganizationPolicy,
    ProjectAccess,
    WebOrganization,
)

FILES_VIEW = "files.view"
FILES_EDIT = "files.edit"
FILES_DELETE = "files.delete"
FILES = frozenset({FILES_VIEW, FILES_EDIT, FILES_DELETE})
BILLING = "billing.manage"
ORGANIZATION = OrganizationCapability.of_scope(CapabilityScope.ORGANIZATION)
TEAM = OrganizationCapability.of_scope(CapabilityScope.TEAM)
PROJECT = OrganizationCapability.of_scope(CapabilityScope.PROJECT)
MANAGE_PROJECT = OrganizationCapability.MANAGE_PROJECT
MANAGE_TEAM = OrganizationCapability.MANAGE_TEAM

MODEL = AccessModel(
    project_capabilities=FILES,
    organization_capabilities=frozenset({BILLING}),
    organization_roles={
        "owner": ORGANIZATION | {BILLING},
        "people": frozenset(
            {
                OrganizationCapability.MANAGE_MEMBERS,
                OrganizationCapability.CREATE_TEAMS,
                OrganizationCapability.CREATE_PROJECTS,
            }
        ),
        "auditor": frozenset({OrganizationCapability.OVERSEE_PROJECTS}),
        "member": frozenset({OrganizationCapability.CREATE_TEAMS, OrganizationCapability.CREATE_PROJECTS}),
        "guest": frozenset(),
    },
    team_roles={
        "lead": FILES | PROJECT | TEAM,
        "recruiter": frozenset({FILES_VIEW, OrganizationCapability.MANAGE_TEAM_MEMBERS}),
        "reviewer": frozenset({FILES_VIEW, FILES_EDIT}),
        "watcher": frozenset({FILES_VIEW}),
        "cleaner": frozenset({FILES_VIEW, FILES_DELETE}),
    },
    link_accesses={
        "read": frozenset({FILES_VIEW}),
        "write": FILES,
        "own": FILES | PROJECT,
        "co-own": frozenset({FILES_VIEW}) | PROJECT,
    },
    project_roles={
        "owner": FILES | PROJECT,
        "coordinator": frozenset({FILES_VIEW}) | PROJECT,
        "guest": frozenset({FILES_VIEW}),
    },
    team_creator_role="lead",
    project_creator_role="owner",
    owner_link_access="own",
)


@pytest.fixture
def organization() -> WebOrganization:
    organization = WebOrganization.with_sqlite(None, account_from_header, OrganizationPolicy.project_led(MODEL))
    organization.members.enroll("admin", "Admin", "owner")
    organization.members.enroll("paula", "Paula", "people")
    organization.members.enroll("audrey", "Audrey", "auditor")
    for account_id in ("alice", "bob", "carol"):
        organization.members.enroll(account_id, account_id.capitalize(), "member")
    organization.members.enroll("gus", "Gus", "guest")
    return organization


def test_capabilities_need_not_be_ordered(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    assert organization.teams.list("alice")[0].role == "lead"
    organization.teams.set_member("alice", team_id, "bob", "reviewer")
    organization.teams.set_member("alice", team_id, "carol", "cleaner")
    project_id = organization.projects.create("admin", "Site").project.project_id
    organization.links.propose("admin", team_id, project_id, "write")
    assert organization.projects.capabilities_of("bob", project_id) == {FILES_VIEW, FILES_EDIT}
    assert organization.projects.capabilities_of("carol", project_id) == {FILES_VIEW, FILES_DELETE}
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.require_access("bob", project_id, FILES_DELETE)
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.require_access("carol", project_id, FILES_EDIT)
    assert organization.projects.capabilities_of("alice", project_id) == FILES


def test_unknown_names_are_refused(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    project_id = organization.projects.create("alice", "Site").project.project_id
    with refused(OrganizationErrorCode.UNKNOWN_TEAM_ROLE):
        organization.teams.set_member("alice", team_id, "bob", "editor")
    with refused(OrganizationErrorCode.UNKNOWN_LINK_ACCESS):
        organization.links.propose("alice", team_id, project_id, "edit")
    with refused(OrganizationErrorCode.UNKNOWN_PROJECT_ROLE):
        organization.projects.set_member("alice", project_id, "bob", "manager")
    with refused(OrganizationErrorCode.UNKNOWN_ORGANIZATION_ROLE):
        organization.members.add("admin", "eve", "Eve", ADMINISTRATOR)


def test_organization_roles_decide_what_members_may_create(organization: WebOrganization) -> None:
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.teams.create("gus", "Design")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.create("gus", "Site")
    organization.teams.create("paula", "People")
    organization.projects.create("paula", "Handbook")


def test_managing_members_never_reaches_beyond_what_one_holds(organization: WebOrganization) -> None:
    assert organization.members.add("paula", "eve", "Eve", "guest").role == "guest"
    assert organization.members.add("paula", "fay", "Fay").role == "member"
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.add("paula", "mal", "Mal", "owner")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.update("paula", "eve", role="auditor")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.update("paula", "paula", role="owner")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.update("paula", "admin", display_name="Boss")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.remove("paula", "audrey")
    organization.members.update("paula", "eve", role="people")
    organization.members.remove("paula", "eve")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.add("alice", "mal", "Mal", "guest")


def test_auditors_see_every_project_without_managing_the_organization(organization: WebOrganization) -> None:
    project_id = organization.projects.create("alice", "Site").project.project_id
    assert organization.projects.capabilities_of("audrey", project_id) == FILES | PROJECT
    assert [summary.project.project_id for summary in organization.projects.list("audrey")] == [project_id]
    assert organization.projects.find_held_projects("audrey") == {project_id: FILES | PROJECT}
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.members.add("audrey", "eve", "Eve", "guest")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.teams.create("audrey", "Audit")


def test_people_join_a_project_directly_without_a_team(organization: WebOrganization) -> None:
    project_id = organization.projects.create("alice", "Site").project.project_id
    organization.projects.set_member("alice", project_id, "gus", "guest")
    assert organization.projects.capabilities_of("gus", project_id) == {FILES_VIEW}
    [summary] = organization.projects.list("gus")
    assert summary.capabilities == {FILES_VIEW}
    detail = organization.projects.get("alice", project_id)
    assert [(m.account_id, m.role) for m in detail.memberships] == [("alice", "owner"), ("gus", "guest")]
    organization.projects.remove_member("gus", project_id, "gus")
    assert organization.projects.capabilities_of("gus", project_id) == frozenset()


def test_a_coordinator_manages_the_project_without_touching_files(organization: WebOrganization) -> None:
    project_id = organization.projects.create("alice", "Site").project.project_id
    organization.projects.set_member("alice", project_id, "bob", "coordinator")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.require_access("bob", project_id, FILES_DELETE)
    organization.projects.rename("bob", project_id, "Shop")
    organization.projects.set_member("bob", project_id, "carol", "guest")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.set_member("bob", project_id, "carol", "owner")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.set_member("bob", project_id, "bob", "owner")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.remove_member("bob", project_id, "alice")
    team_id = organization.teams.create("bob", "Design").team.team_id
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.links.propose("bob", team_id, project_id, "write")
    assert organization.links.propose("bob", team_id, project_id, "read") is LinkState.ACTIVE
    organization.projects.remove_member("alice", project_id, "alice")
    assert organization.projects.capabilities_of("alice", project_id) == frozenset()


def test_team_capabilities_are_held_separately(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    project_id = organization.projects.create("carol", "Site").project.project_id
    organization.teams.set_member("alice", team_id, "bob", "recruiter")
    organization.teams.set_member("bob", team_id, "carol", "watcher")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.teams.set_member("bob", team_id, "carol", "reviewer")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.teams.set_member("bob", team_id, "gus", "lead")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.teams.set_member("bob", team_id, "alice", "recruiter")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.teams.rename("bob", team_id, "Art")
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.links.remove("bob", team_id, project_id)
    with refused(OrganizationErrorCode.FORBIDDEN):
        organization.projects.create("bob", "Shop", owner_team_id=team_id)
    organization.teams.remove_member("bob", team_id, "carol")


def test_projects_created_under_a_team_use_the_owner_access(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    summary = organization.projects.create("alice", "Site", owner_team_id=team_id)
    assert summary.capabilities == FILES | PROJECT
    [link] = organization.teams.get("alice", team_id).links
    assert link.access == "own"


def test_moving_between_managing_accesses_keeps_the_project_managed(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    project_id = organization.projects.create("alice", "Site", owner_team_id=team_id).project.project_id
    organization.links.propose("alice", team_id, project_id, "co-own")
    assert organization.projects.capabilities_of("alice", project_id) == {FILES_VIEW} | PROJECT
    with refused(OrganizationErrorCode.LAST_PROJECT_MANAGER):
        organization.links.propose("alice", team_id, project_id, "read")


def test_the_application_guards_routes_with_its_own_capabilities(organization: WebOrganization) -> None:
    app = FastAPI()
    organization.install(app)
    can_delete = organization.require_capability(FILES_DELETE)
    can_bill = organization.require_organization_capability(BILLING)

    @app.delete("/files/{project_id}")
    def delete_file(access: Annotated[ProjectAccess, Depends(can_delete)]) -> str:  # pyright: ignore[reportUnusedFunction]
        return access.account_id

    @app.get("/billing")
    def read_billing(member: Annotated[Member, Depends(can_bill)]) -> str:  # pyright: ignore[reportUnusedFunction]
        return member.account_id

    team_id = organization.teams.create("alice", "Design").team.team_id
    organization.teams.set_member("alice", team_id, "bob", "reviewer")
    project_id = organization.projects.create("admin", "Site").project.project_id
    organization.links.propose("admin", team_id, project_id, "write")
    client = TestClient(app)
    assert client.delete(f"/files/{project_id}", headers={"X-Account": "alice"}).json() == "alice"
    assert client.delete(f"/files/{project_id}", headers={"X-Account": "bob"}).status_code == 403
    assert client.delete(f"/files/{project_id}", headers={"X-Account": "carol"}).status_code == 404
    assert client.get("/billing", headers={"X-Account": "admin"}).json() == "admin"
    assert client.get("/billing", headers={"X-Account": "paula"}).json() == {"error": "forbidden"}
    policy = client.get("/api/organization/policy", headers={"X-Account": "bob"}).json()
    assert policy["access_model"]["team_roles"]["reviewer"] == [FILES_EDIT, FILES_VIEW]
    assert policy["access_model"]["project_roles"]["guest"] == [FILES_VIEW]
    assert policy["access_model"]["team_creator_role"] == "lead"
    assert BILLING in policy["access_model"]["organization_capabilities"]
    assert MANAGE_TEAM in policy["access_model"]["team_capabilities"]
    me = client.get("/api/organization/me", headers={"X-Account": "paula"}).json()
    assert me["capabilities"] == ["members.manage", "projects.create", "teams.create"]


def test_undeclared_capabilities_cannot_guard_routes(organization: WebOrganization) -> None:
    with pytest.raises(ValueError, match="files.share"):
        organization.require_capability("files.share")
    with pytest.raises(ValueError, match="team.manage"):
        organization.require_capability(MANAGE_TEAM)
    with pytest.raises(ValueError, match="files.view"):
        organization.require_organization_capability(FILES_VIEW)


def test_names_the_model_no_longer_defines_are_noticed_on_start(tmp_path: Path) -> None:
    path = tmp_path / "organization.db"
    first = WebOrganization.with_sqlite(path, account_from_header)
    first.members.enroll("alice", "Alice", ADMINISTRATOR)
    team_id = first.teams.create("alice", "Design").team.team_id
    project_id = first.projects.create("alice", "Site").project.project_id
    first.links.propose("alice", team_id, project_id, "edit")
    message = (
        r"organization roles \['administrator'\], team roles \['leader'\], link accesses \['edit'\], "
        + r"project roles \['manager'\]"
    )
    with pytest.raises(ValueError, match=message):
        WebOrganization.with_sqlite(path, account_from_header, OrganizationPolicy(access_model=MODEL))
