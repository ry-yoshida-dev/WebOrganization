from pathlib import Path
from typing import Annotated

import pytest
from conftest import account_from_header
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from refusal import refused

from web_organization_server import (
    AccessModel,
    MemberRole,
    OrganizationCapability,
    OrganizationErrorCode,
    OrganizationPolicy,
    ProjectAccess,
    WebOrganization,
)

FILES_VIEW = "files.view"
FILES_EDIT = "files.edit"
FILES_DELETE = "files.delete"
MANAGE_PROJECT = OrganizationCapability.MANAGE_PROJECT
MANAGE_TEAM = OrganizationCapability.MANAGE_TEAM

MODEL = AccessModel(
    capabilities=frozenset({FILES_VIEW, FILES_EDIT, FILES_DELETE}),
    team_roles={
        "lead": frozenset({FILES_VIEW, FILES_EDIT, FILES_DELETE, MANAGE_PROJECT, MANAGE_TEAM}),
        "reviewer": frozenset({FILES_VIEW, FILES_EDIT}),
        "cleaner": frozenset({FILES_VIEW, FILES_DELETE}),
    },
    link_accesses={
        "read": frozenset({FILES_VIEW}),
        "write": frozenset({FILES_VIEW, FILES_EDIT, FILES_DELETE}),
        "own": frozenset({FILES_VIEW, FILES_EDIT, FILES_DELETE, MANAGE_PROJECT}),
        "co-own": frozenset({FILES_VIEW, MANAGE_PROJECT}),
    },
    creator_role="lead",
    owner_link_access="own",
)


@pytest.fixture
def organization() -> WebOrganization:
    organization = WebOrganization.with_sqlite(None, account_from_header, OrganizationPolicy.project_led(MODEL))
    organization.members.enroll("admin", "Admin", MemberRole.ADMINISTRATOR)
    for account_id in ("alice", "bob", "carol"):
        organization.members.enroll(account_id, account_id.capitalize(), MemberRole.MEMBER)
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
    assert organization.projects.capabilities_of("alice", project_id) == {FILES_VIEW, FILES_EDIT, FILES_DELETE}


def test_unknown_names_are_refused(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    project_id = organization.projects.create("alice", "Site").project.project_id
    with refused(OrganizationErrorCode.UNKNOWN_TEAM_ROLE):
        organization.teams.set_member("alice", team_id, "bob", "editor")
    with refused(OrganizationErrorCode.UNKNOWN_LINK_ACCESS):
        organization.links.propose("alice", team_id, project_id, "edit")


def test_projects_created_under_a_team_use_the_owner_access(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    summary = organization.projects.create("alice", "Site", owner_team_id=team_id)
    assert summary.capabilities == {FILES_VIEW, FILES_EDIT, FILES_DELETE, MANAGE_PROJECT}
    [link] = organization.teams.get("alice", team_id).links
    assert link.access == "own"


def test_moving_between_managing_accesses_keeps_the_project_managed(organization: WebOrganization) -> None:
    team_id = organization.teams.create("alice", "Design").team.team_id
    project_id = organization.projects.create("alice", "Site", owner_team_id=team_id).project.project_id
    organization.links.propose("alice", team_id, project_id, "co-own")
    assert organization.projects.capabilities_of("alice", project_id) == {FILES_VIEW, MANAGE_PROJECT}
    with refused(OrganizationErrorCode.LAST_PROJECT_MANAGER):
        organization.links.propose("alice", team_id, project_id, "read")


def test_the_application_guards_routes_with_its_own_capabilities(organization: WebOrganization) -> None:
    app = FastAPI()
    organization.install(app)
    can_delete = organization.require_capability(FILES_DELETE)

    @app.delete("/files/{project_id}")
    def delete_file(access: Annotated[ProjectAccess, Depends(can_delete)]) -> str:  # pyright: ignore[reportUnusedFunction]
        return access.account_id

    team_id = organization.teams.create("alice", "Design").team.team_id
    organization.teams.set_member("alice", team_id, "bob", "reviewer")
    project_id = organization.projects.create("admin", "Site").project.project_id
    organization.links.propose("admin", team_id, project_id, "write")
    client = TestClient(app)
    assert client.delete(f"/files/{project_id}", headers={"X-Account": "alice"}).json() == "alice"
    assert client.delete(f"/files/{project_id}", headers={"X-Account": "bob"}).status_code == 403
    assert client.delete(f"/files/{project_id}", headers={"X-Account": "carol"}).status_code == 404
    policy = client.get("/api/organization/policy", headers={"X-Account": "bob"}).json()
    assert policy["access_model"]["team_roles"]["reviewer"] == [FILES_EDIT, FILES_VIEW]
    assert policy["access_model"]["creator_role"] == "lead"
    assert MANAGE_TEAM in policy["access_model"]["capabilities"]


def test_undeclared_capabilities_cannot_guard_routes(organization: WebOrganization) -> None:
    with pytest.raises(ValueError, match="files.share"):
        organization.require_capability("files.share")
    with pytest.raises(ValueError, match="team.manage"):
        organization.require_capability(MANAGE_TEAM)


def test_names_the_model_no_longer_defines_are_noticed_on_start(tmp_path: Path) -> None:
    path = tmp_path / "organization.db"
    first = WebOrganization.with_sqlite(path, account_from_header)
    first.members.enroll("alice", "Alice", MemberRole.ADMINISTRATOR)
    team_id = first.teams.create("alice", "Design").team.team_id
    project_id = first.projects.create("alice", "Site").project.project_id
    first.links.propose("alice", team_id, project_id, "edit")
    with pytest.raises(ValueError, match=r"team roles \['leader'\], link accesses \['edit'\]"):
        WebOrganization.with_sqlite(path, account_from_header, OrganizationPolicy(access_model=MODEL))
