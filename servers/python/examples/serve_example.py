"""Serve the organization routes with made-up accounts, on this computer only, to try them at /docs."""

import uvicorn
from fastapi import FastAPI, HTTPException, Request, Response

from web_organization_server import MemberRole, OrganizationPolicy, WebOrganization

_ACCOUNT_COOKIE: str = "demo_account"
_ACCOUNTS: dict[str, str] = {"admin": "Admin", "alice": "Alice", "bob": "Bob", "carol": "Carol"}


def demo_account_id(request: Request) -> str:
    """Find the made-up account chosen with ``/demo/accounts/{account_id}``; a real application signs users in."""
    account_id: str | None = request.cookies.get(_ACCOUNT_COOKIE)
    if account_id is None:
        raise HTTPException(401, "Choose an account with POST /demo/accounts/{account_id} first")
    return account_id


def build_app() -> FastAPI:
    """Build the demo application, every made-up account already a member.

    Returns
    -------
    FastAPI
        The application.
    """
    organization: WebOrganization = WebOrganization.with_sqlite(None, demo_account_id, OrganizationPolicy.mutual())
    for account_id, name in _ACCOUNTS.items():
        role: MemberRole = MemberRole.ADMINISTRATOR if account_id == "admin" else MemberRole.MEMBER
        organization.members.enroll(account_id, name, role)
    app: FastAPI = FastAPI(title="WebOrganization demo")
    organization.install(app)

    @app.post("/demo/accounts/{account_id}", status_code=204)
    def choose_account(account_id: str, response: Response) -> None:  # pyright: ignore[reportUnusedFunction]
        if account_id not in _ACCOUNTS:
            raise HTTPException(404, f"Choose one of {', '.join(_ACCOUNTS)}")
        response.set_cookie(_ACCOUNT_COOKIE, account_id, httponly=True, samesite="strict")

    return app


if __name__ == "__main__":
    uvicorn.run(build_app(), host="127.0.0.1", port=8001)
