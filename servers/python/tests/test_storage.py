from pathlib import Path

from conftest import CAN_MANAGE, EDIT, EDITOR, account_from_header

from web_organization_server import (
    MemberRole,
    OrganizationPolicy,
    SqliteOrganizationStore,
    WebOrganization,
)


def test_the_organization_is_kept_in_the_file(tmp_path: Path) -> None:
    path = tmp_path / "organization.db"
    first = WebOrganization.with_sqlite(path, account_from_header, OrganizationPolicy.mutual())
    first.members.enroll("alice", "Alice", MemberRole.ADMINISTRATOR)
    first.members.enroll("bob", "Bob", MemberRole.MEMBER)
    team_id = first.teams.create("bob", "Design").team.team_id
    project_id = first.projects.create("alice", "Site").project.project_id
    first.links.propose("bob", team_id, project_id, EDIT)

    store = SqliteOrganizationStore(path)
    second = WebOrganization(store, account_from_header, OrganizationPolicy.mutual())
    [request] = second.teams.get("bob", team_id).requests
    assert request.access == EDIT
    assert second.projects.capabilities_of("alice", project_id) == CAN_MANAGE
    store.close()


def test_deleting_removes_what_depends_on_it() -> None:
    organization = WebOrganization.with_sqlite(None, account_from_header)
    organization.members.enroll("alice", "Alice", MemberRole.ADMINISTRATOR)
    organization.members.enroll("bob", "Bob", MemberRole.MEMBER)
    team_id = organization.teams.create("alice", "Design").team.team_id
    organization.teams.set_member("alice", team_id, "bob", EDITOR)
    project_id = organization.projects.create("alice", "Site").project.project_id
    organization.projects.add_manager("alice", project_id, "bob")
    organization.links.propose("alice", team_id, project_id, EDIT)
    organization.members.remove("bob", "bob")
    assert [m.account_id for m in organization.teams.get("alice", team_id).memberships] == ["alice"]
    assert [m.account_id for m in organization.projects.get("alice", project_id).managers] == ["alice"]
    organization.projects.delete("alice", project_id)
    assert organization.teams.get("alice", team_id).links == []
