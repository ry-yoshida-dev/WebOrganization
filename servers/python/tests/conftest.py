from collections.abc import Callable

import pytest
from fastapi import HTTPException, Request

from web_organization_server import MemberRole, OrganizationPolicy, WebOrganization

type OrganizationFactory = Callable[[OrganizationPolicy], WebOrganization]


def account_from_header(request: Request) -> str:
    account_id: str | None = request.headers.get("x-account")
    if account_id is None:
        raise HTTPException(401)
    return account_id


def build_organization(policy: OrganizationPolicy) -> WebOrganization:
    organization = WebOrganization.with_sqlite(None, account_from_header, policy)
    organization.members.enroll("admin", "Admin", MemberRole.ADMINISTRATOR)
    for account_id in ("alice", "bob", "carol", "dave"):
        organization.members.enroll(account_id, account_id.capitalize(), MemberRole.MEMBER)
    return organization


@pytest.fixture
def make_organization() -> OrganizationFactory:
    return build_organization


@pytest.fixture
def organization() -> WebOrganization:
    return build_organization(OrganizationPolicy())
