from typing import Annotated

import pytest
from conftest import ADMINISTRATOR, account_from_header
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from web_organization_server import OrganizationPolicy, ProjectAccess, WebOrganization


@pytest.fixture
def organization() -> WebOrganization:
    organization = WebOrganization.with_sqlite(None, account_from_header, OrganizationPolicy.mutual())
    organization.members.enroll("admin", "Admin", ADMINISTRATOR)
    return organization


@pytest.fixture
def client(organization: WebOrganization) -> TestClient:
    app = FastAPI()
    organization.install(app)
    edit = organization.require_capability("project.edit")

    @app.put("/files/{project_id}")
    def save_file(access: Annotated[ProjectAccess, Depends(edit)]) -> str:  # pyright: ignore[reportUnusedFunction]
        return ",".join(sorted(access.capabilities))

    return TestClient(app)


def as_account(account_id: str) -> dict[str, str]:
    return {"X-Account": account_id}


def test_signed_out_visitors_are_refused_by_the_application(client: TestClient) -> None:
    assert client.get("/api/organization/me").status_code == 401


def test_strangers_are_told_to_join(client: TestClient) -> None:
    response = client.get("/api/organization/me", headers=as_account("alice"))
    assert response.status_code == 403
    assert response.json() == {"error": "not_a_member"}


def test_policy_is_readable(client: TestClient) -> None:
    policy = client.get("/api/organization/policy", headers=as_account("alice")).json()
    assert policy["proposing_sides"] == ["project", "team"]
    assert policy["is_joining_open"] is False


def test_a_team_joins_a_project_by_mutual_consent(client: TestClient) -> None:
    prefix = "/api/organization"
    for account_id in ("alice", "bob"):
        body = {"account_id": account_id, "display_name": account_id.capitalize()}
        assert client.post(f"{prefix}/members", json=body, headers=as_account("admin")).status_code == 201
    team = client.post(f"{prefix}/teams", json={"name": "Design"}, headers=as_account("alice")).json()
    assert team["role"] == "leader"
    project = client.post(f"{prefix}/projects", json={"name": "Site"}, headers=as_account("bob")).json()
    assert project["capabilities"] == [
        "project.edit",
        "project.links",
        "project.manage",
        "project.members",
        "project.view",
    ]
    link_path = f"{prefix}/projects/{project['project_id']}/teams/{team['team_id']}"

    asked = client.put(link_path, json={"access": "edit"}, headers=as_account("alice"))
    assert asked.json() == {"state": "pending"}
    detail = client.get(f"{prefix}/teams/{team['team_id']}", headers=as_account("alice")).json()
    assert detail["requests"][0]["project_name"] == "Site"
    assert detail["requests"][0]["consented_sides"] == ["team"]
    assert client.put(f"/files/{project['project_id']}", headers=as_account("alice")).status_code == 404

    accepted = client.put(link_path, json={"access": "edit"}, headers=as_account("bob"))
    assert accepted.json() == {"state": "active"}
    assert (
        client.put(f"/files/{project['project_id']}", headers=as_account("alice")).json() == "project.edit,project.view"
    )
    me = client.get(f"{prefix}/me", headers=as_account("alice")).json()
    assert me["projects"] == [
        {"project_id": project["project_id"], "name": "Site", "capabilities": ["project.edit", "project.view"]}
    ]

    assert client.delete(link_path, headers=as_account("alice")).status_code == 204
    assert client.put(f"/files/{project['project_id']}", headers=as_account("alice")).status_code == 404


def test_team_members_are_set_and_listed(client: TestClient) -> None:
    prefix = "/api/organization"
    client.post(f"{prefix}/members", json={"account_id": "bob", "display_name": "Bob"}, headers=as_account("admin"))
    team = client.post(f"{prefix}/teams", json={"name": "Design"}, headers=as_account("admin")).json()
    response = client.put(
        f"{prefix}/teams/{team['team_id']}/members/bob", json={"role": "editor"}, headers=as_account("admin")
    )
    members = {member["account_id"]: member["role"] for member in response.json()["members"]}
    assert members == {"admin": "leader", "bob": "editor"}
    refused = client.delete(f"{prefix}/teams/{team['team_id']}/members/admin", headers=as_account("admin"))
    assert (refused.status_code, refused.json()) == (409, {"error": "last_team_leader"})


def test_project_members_are_set_and_listed(client: TestClient) -> None:
    prefix = "/api/organization"
    client.post(f"{prefix}/members", json={"account_id": "bob", "display_name": "Bob"}, headers=as_account("admin"))
    project = client.post(f"{prefix}/projects", json={"name": "Site"}, headers=as_account("admin")).json()
    path = f"{prefix}/projects/{project['project_id']}/members"
    response = client.put(f"{path}/bob", json={"role": "viewer"}, headers=as_account("admin"))
    members = {member["account_id"]: member["role"] for member in response.json()["members"]}
    assert members == {"admin": "manager", "bob": "viewer"}
    assert client.put(f"/files/{project['project_id']}", headers=as_account("bob")).status_code == 403
    unknown = client.put(f"{path}/bob", json={"role": "owner"}, headers=as_account("admin"))
    assert (unknown.status_code, unknown.json()) == (400, {"error": "unknown_project_role"})
    assert client.delete(f"{path}/bob", headers=as_account("bob")).status_code == 204
    assert client.put(f"/files/{project['project_id']}", headers=as_account("bob")).status_code == 404
    me = client.get(f"{prefix}/me", headers=as_account("bob")).json()
    assert (me["member"]["role"], me["capabilities"]) == ("member", ["projects.create", "teams.create"])


def test_bad_bodies_are_refused(client: TestClient) -> None:
    prefix = "/api/organization"
    assert client.post(f"{prefix}/teams", json={"name": " "}, headers=as_account("admin")).json() == {
        "error": "invalid_name"
    }
    response = client.post(f"{prefix}/teams", json={"name": "A", "extra": 1}, headers=as_account("admin"))
    assert response.status_code == 422
