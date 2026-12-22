"""Entry point: the organization, added to a FastAPI application."""

from collections.abc import Callable
from pathlib import Path
from typing import Self

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .http import OrganizationRoutes
from .models import ProjectAccess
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

    The store is checked against the policy's access model on creation, so that a team role or link access removed
    from it is noticed instead of silently giving nothing.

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

    Raises
    ------
    ValueError
        If the store holds a team role or link access the access model does not define.
    """

    def __init__(
        self,
        store: OrganizationStore,
        account_id_of: Callable[[Request], str],
        policy: OrganizationPolicy = OrganizationPolicy(),
        prefix: str = "/api/organization",
        max_name_length: int = 100,
    ) -> None:
        self._check_store(store, policy)
        access: AccessControl = AccessControl(policy.access_model)
        rules: OrganizationRules = OrganizationRules(policy)
        names: NameRule = NameRule(max_name_length)
        self._account_id_of: Callable[[Request], str] = account_id_of
        self._project_capabilities: frozenset[str] = policy.access_model.project_capabilities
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

    def require_capability(self, needed: str) -> Callable[[str, Request], ProjectAccess]:
        """Make a dependency refusing members without a capability on a project, for the application's own routes.

        The route must take the project as the path parameter ``project_id``. Members who may do nothing with it get
        404, as if it did not exist, and those without the capability get 403.

        Parameters
        ----------
        needed : str
            Capability needed, declared in the access model or ``OrganizationCapability.MANAGE_PROJECT``.

        Returns
        -------
        Callable[[str, Request], ProjectAccess]
            Dependency for ``Depends``, giving the capabilities the member holds.

        Raises
        ------
        ValueError
            If the capability cannot be held on a project, such as one the access model does not declare.
        """
        if needed not in self._project_capabilities:
            raise ValueError(f"{needed!r} is not a capability that can be held on a project")

        def require(project_id: str, request: Request) -> ProjectAccess:
            return self.projects.require_access(self._account_id_of(request), project_id, needed)

        return require

    @staticmethod
    def _check_store(store: OrganizationStore, policy: OrganizationPolicy) -> None:
        with store.transaction() as records:
            unknown_roles: set[str] = {
                role for role in records.list_team_roles_in_use() if not policy.access_model.is_team_role(role)
            }
            unknown_accesses: set[str] = {
                access
                for access in records.list_link_accesses_in_use()
                if not policy.access_model.is_link_access(access)
            }
        if unknown_roles or unknown_accesses:
            raise ValueError(
                "the store holds names the access model does not define: "
                + f"team roles {sorted(unknown_roles)}, link accesses {sorted(unknown_accesses)}"
            )

    @staticmethod
    def _answer_refusal(_: Request, error: Exception) -> JSONResponse:
        if not isinstance(error, OrganizationError):
            raise error
        return JSONResponse({"error": error.code.value}, status_code=error.code.http_status)
