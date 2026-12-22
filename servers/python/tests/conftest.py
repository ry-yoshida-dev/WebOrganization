from collections.abc import Callable

import pytest
from fastapi import HTTPException, Request

from web_organization_server import OrganizationPolicy, WebOrganization

type OrganizationFactory = Callable[[OrganizationPolicy], WebOrganization]

ADMINISTRATOR = "administrator"
MEMBER = "member"


def account_from_header(request: Request) -> str:
    account_id: str | None = request.headers.get("x-account")
    if account_id is None:
        raise HTTPException(401)
    return account_id


def build_organization(policy: OrganizationPolicy) -> WebOrganization:
    organization = WebOrganization.with_sqlite(None, account_from_header, policy)
    organization.members.enroll("admin", "Admin", ADMINISTRATOR)
    for account_id in ("alice", "bob", "carol", "dave"):
        organization.members.enroll(account_id, account_id.capitalize(), MEMBER)
    return organization


@pytest.fixture
def make_organization() -> OrganizationFactory:
    return build_organization


@pytest.fixture
def organization() -> WebOrganization:
    return build_organization(OrganizationPolicy())


LEADER = "leader"
MANAGER = "manager"
EDITOR = "editor"
VIEWER = "viewer"
VIEW = "view"
EDIT = "edit"
MANAGE = "manage"
NOTHING: frozenset[str] = frozenset()
PROJECT_VIEW = "project.view"
PROJECT_EDIT = "project.edit"
CAN_VIEW = frozenset({PROJECT_VIEW})
CAN_EDIT = frozenset({PROJECT_VIEW, PROJECT_EDIT})
CAN_MANAGE = frozenset({PROJECT_VIEW, PROJECT_EDIT, "project.manage", "project.members", "project.links"})
