"""Entry point: the organization, added to a FastAPI application."""

from collections.abc import Callable
from pathlib import Path
from typing import Self

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .http import OrganizationRoutes
from .models import ProjectAccess, ProjectPermission
from .organization_error import OrganizationError
from .organization_policy import OrganizationPolicy
from .services import (
    AccessControl,
    LinkService,
    MemberService,
    NameRule,
    OrganizationRules,
    ProjectService,
    TeamService,
)
from .storage import OrganizationStore, SqliteOrganizationStore


class WebOrganization:
    """Members, teams and projects of one organization, added to a FastAPI application.

    Signing in is left to the application: the organization only knows accounts by the identifiers ``account_id_of``
    finds, so any sign-in system can be used.

    Parameters
    ----------
    store : OrganizationStore
        Where the organization is kept. Every process serving the application must share it.
    account_id_of : Callable[[Request], str]
        Finds the account a request comes from. It must refuse signed-out visitors, and changes asked for by other
        sites, by raising; with WebAuth, ``lambda request: auth.current_account(request).account_id`` does both.
    policy : OrganizationPolicy
        How the organization is run.
    prefix : str
        Path the routes are placed under.
    max_name_length : int
        Most characters a name of a member, team or project may have.
    """

    def __init__(
        self,
        store: OrganizationStore,
        account_id_of: Callable[[Request], str],
        policy: OrganizationPolicy = OrganizationPolicy(),
        prefix: str = "/api/organization",
        max_name_length: int = 100,
    ) -> None:
        access: AccessControl = AccessControl()
        rules: OrganizationRules = OrganizationRules(policy)
        names: NameRule = NameRule(max_name_length)
        self._account_id_of: Callable[[Request], str] = account_id_of
        self.members: MemberService = MemberService(store, policy, access, rules, names)
        """Members of the organization, for the application's own code."""
        self.teams: TeamService = TeamService(store, policy, access, rules, names)
        """Teams and their members, for the application's own code."""
        self.projects: ProjectService = ProjectService(store, policy, access, rules, names)
        """Projects and their managers, for the application's own code."""
        self.links: LinkService = LinkService(store, policy, access, rules)
        """Links between teams and projects, for the application's own code."""
        self._routes: OrganizationRoutes = OrganizationRoutes(
            prefix, policy, account_id_of, self.members, self.teams, self.projects, self.links
        )

    @classmethod
    def with_sqlite(
        cls,
        path: Path | None,
        account_id_of: Callable[[Request], str],
        policy: OrganizationPolicy = OrganizationPolicy(),
        prefix: str = "/api/organization",
        max_name_length: int = 100,
    ) -> Self:
        """Keep the organization in one SQLite file.

        Parameters
        ----------
        path : Path | None
            File to open, created when missing, or None to keep everything in memory.
        account_id_of : Callable[[Request], str]
            Finds the account a request comes from, refusing signed-out visitors and changes asked for by other sites.
        policy : OrganizationPolicy
            How the organization is run.
        prefix : str
            Path the routes are placed under.
        max_name_length : int
            Most characters a name of a member, team or project may have.

        Returns
        -------
        Self
            The organization, ready to install.
        """
        return cls(SqliteOrganizationStore(path), account_id_of, policy, prefix, max_name_length)

    def install(self, app: FastAPI) -> None:
        """Add the routes to an application.

        Parameters
        ----------
        app : FastAPI
            Application to add them to.
        """
        app.include_router(self._routes.build_router())
        app.add_exception_handler(OrganizationError, self._answer_refusal)

    def require_project_permission(self, needed: ProjectPermission) -> Callable[[str, Request], ProjectAccess]:
        """Make a dependency refusing members who may not do enough with a project, for the application's own routes.

        The route must take the project as the path parameter ``project_id``. Members who may do nothing with it get
        404, as if it did not exist, and those who may not do enough get 403.

        Parameters
        ----------
        needed : ProjectPermission
            Least needed.

        Returns
        -------
        Callable[[str, Request], ProjectAccess]
            Dependency for ``Depends``, giving what the member may do.
        """

        def require(project_id: str, request: Request) -> ProjectAccess:
            return self.projects.require_access(self._account_id_of(request), project_id, needed)

        return require

    @staticmethod
    def _answer_refusal(_: Request, error: Exception) -> JSONResponse:
        if not isinstance(error, OrganizationError):
            raise error
        return JSONResponse({"error": error.code.value}, status_code=error.code.http_status)
