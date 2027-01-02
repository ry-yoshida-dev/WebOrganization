"""Routes called by the organization screens."""

from collections.abc import Callable

from fastapi import APIRouter, Request

from ..models import Member, ProjectSummary, TeamSummary
from ..organization_policy import OrganizationPolicy
from ..services import LinkService, MemberService, ProjectService, TeamService
from .join_request import JoinRequest
from .link_access_request import LinkAccessRequest
from .link_state_answer import LinkStateAnswer
from .me_answer import MeAnswer
from .member_answer import MemberAnswer
from .member_change_request import MemberChangeRequest
from .member_request import MemberRequest
from .name_request import NameRequest
from .policy_answer import PolicyAnswer
from .project_answer import ProjectAnswer
from .project_detail_answer import ProjectDetailAnswer
from .project_request import ProjectRequest
from .role_request import RoleRequest
from .team_answer import TeamAnswer
from .team_detail_answer import TeamDetailAnswer


class OrganizationRoutes:
    """Routes called by the organization screens.

    Parameters
    ----------
    prefix : str
        Path the routes are placed under.
    policy : OrganizationPolicy
        How the organization is run.
    account_id_of : Callable[[Request], str]
        Finds the account a request comes from, refusing signed-out visitors and changes asked for by other sites.
    members : MemberService
        Members of the organization.
    teams : TeamService
        Teams and their members.
    projects : ProjectService
        Projects and their members.
    links : LinkService
        Links between teams and projects.
    """

    def __init__(
        self,
        prefix: str,
        policy: OrganizationPolicy,
        account_id_of: Callable[[Request], str],
        members: MemberService,
        teams: TeamService,
        projects: ProjectService,
        links: LinkService,
    ) -> None:
        self._prefix: str = prefix
        self._policy_answer: PolicyAnswer = PolicyAnswer.from_policy(policy)
        self._account_id_of: Callable[[Request], str] = account_id_of
        self._members: MemberService = members
        self._teams: TeamService = teams
        self._projects: ProjectService = projects
        self._links: LinkService = links

    def build_router(self) -> APIRouter:
        """Build the router.

        Returns
        -------
        APIRouter
            Router placed under the prefix.
        """
        router: APIRouter = APIRouter(prefix=self._prefix, tags=["organization"])
        router.add_api_route("/policy", self._read_policy, methods=["GET"], response_model=PolicyAnswer)
        router.add_api_route("/me", self._read_me, methods=["GET"], response_model=MeAnswer)
        router.add_api_route("/join", self._join, methods=["POST"], response_model=MemberAnswer, status_code=201)
        router.add_api_route("/members", self._list_members, methods=["GET"], response_model=list[MemberAnswer])
        router.add_api_route(
            "/members", self._add_member, methods=["POST"], response_model=MemberAnswer, status_code=201
        )
        router.add_api_route(
            "/members/{account_id}", self._update_member, methods=["PATCH"], response_model=MemberAnswer
        )
        router.add_api_route("/members/{account_id}", self._remove_member, methods=["DELETE"], status_code=204)
        router.add_api_route("/teams", self._list_teams, methods=["GET"], response_model=list[TeamAnswer])
        router.add_api_route("/teams", self._create_team, methods=["POST"], response_model=TeamAnswer, status_code=201)
        router.add_api_route("/teams/{team_id}", self._read_team, methods=["GET"], response_model=TeamDetailAnswer)
        router.add_api_route("/teams/{team_id}", self._rename_team, methods=["PATCH"], response_model=TeamAnswer)
        router.add_api_route("/teams/{team_id}", self._delete_team, methods=["DELETE"], status_code=204)
        router.add_api_route(
            "/teams/{team_id}/members/{account_id}",
            self._set_team_member,
            methods=["PUT"],
            response_model=TeamDetailAnswer,
        )
        router.add_api_route(
            "/teams/{team_id}/members/{account_id}", self._remove_team_member, methods=["DELETE"], status_code=204
        )
        router.add_api_route("/projects", self._list_projects, methods=["GET"], response_model=list[ProjectAnswer])
        router.add_api_route(
            "/projects", self._create_project, methods=["POST"], response_model=ProjectAnswer, status_code=201
        )
        router.add_api_route(
            "/projects/{project_id}", self._read_project, methods=["GET"], response_model=ProjectDetailAnswer
        )
        router.add_api_route(
            "/projects/{project_id}", self._rename_project, methods=["PATCH"], response_model=ProjectAnswer
        )
        router.add_api_route("/projects/{project_id}", self._delete_project, methods=["DELETE"], status_code=204)
        router.add_api_route(
            "/projects/{project_id}/members/{account_id}",
            self._set_project_member,
            methods=["PUT"],
            response_model=ProjectDetailAnswer,
        )
        router.add_api_route(
            "/projects/{project_id}/members/{account_id}",
            self._remove_project_member,
            methods=["DELETE"],
            status_code=204,
        )
        router.add_api_route(
            "/projects/{project_id}/teams/{team_id}",
            self._propose_link,
            methods=["PUT"],
            response_model=LinkStateAnswer,
        )
        router.add_api_route(
            "/projects/{project_id}/teams/{team_id}", self._remove_link, methods=["DELETE"], status_code=204
        )
        router.add_api_route(
            "/projects/{project_id}/teams/{team_id}/request",
            self._withdraw_request,
            methods=["DELETE"],
            status_code=204,
        )
        return router

    def _read_policy(self, request: Request) -> PolicyAnswer:
        self._account_id_of(request)
        return self._policy_answer

    def _read_me(self, request: Request) -> MeAnswer:
        account_id: str = self._account_id_of(request)
        member: Member = self._members.find(account_id)
        teams: list[TeamSummary] = self._teams.list(account_id)
        projects: list[ProjectSummary] = self._projects.list(account_id)
        return MeAnswer(
            member=MemberAnswer.from_member(member),
            capabilities=sorted(self._members.capabilities_of(account_id)),
            teams=[TeamAnswer.from_summary(summary) for summary in teams if summary.role is not None],
            projects=[ProjectAnswer.from_summary(summary) for summary in projects if summary.capabilities],
        )

    def _join(self, request: Request, body: JoinRequest) -> MemberAnswer:
        return MemberAnswer.from_member(self._members.join(self._account_id_of(request), body.display_name))

    def _list_members(self, request: Request) -> list[MemberAnswer]:
        return [MemberAnswer.from_member(member) for member in self._members.list(self._account_id_of(request))]

    def _add_member(self, request: Request, body: MemberRequest) -> MemberAnswer:
        member: Member = self._members.add(self._account_id_of(request), body.account_id, body.display_name, body.role)
        return MemberAnswer.from_member(member)

    def _update_member(self, request: Request, account_id: str, body: MemberChangeRequest) -> MemberAnswer:
        member: Member = self._members.update(self._account_id_of(request), account_id, body.display_name, body.role)
        return MemberAnswer.from_member(member)

    def _remove_member(self, request: Request, account_id: str) -> None:
        self._members.remove(self._account_id_of(request), account_id)

    def _list_teams(self, request: Request) -> list[TeamAnswer]:
        return [TeamAnswer.from_summary(summary) for summary in self._teams.list(self._account_id_of(request))]

    def _create_team(self, request: Request, body: NameRequest) -> TeamAnswer:
        return TeamAnswer.from_summary(self._teams.create(self._account_id_of(request), body.name))

    def _read_team(self, request: Request, team_id: str) -> TeamDetailAnswer:
        return TeamDetailAnswer.from_detail(self._teams.get(self._account_id_of(request), team_id))

    def _rename_team(self, request: Request, team_id: str, body: NameRequest) -> TeamAnswer:
        return TeamAnswer.from_summary(self._teams.rename(self._account_id_of(request), team_id, body.name))

    def _delete_team(self, request: Request, team_id: str) -> None:
        self._teams.delete(self._account_id_of(request), team_id)

    def _set_team_member(self, request: Request, team_id: str, account_id: str, body: RoleRequest) -> TeamDetailAnswer:
        actor_id: str = self._account_id_of(request)
        self._teams.set_member(actor_id, team_id, account_id, body.role)
        return TeamDetailAnswer.from_detail(self._teams.get(actor_id, team_id))

    def _remove_team_member(self, request: Request, team_id: str, account_id: str) -> None:
        self._teams.remove_member(self._account_id_of(request), team_id, account_id)

    def _list_projects(self, request: Request) -> list[ProjectAnswer]:
        return [ProjectAnswer.from_summary(summary) for summary in self._projects.list(self._account_id_of(request))]

    def _create_project(self, request: Request, body: ProjectRequest) -> ProjectAnswer:
        return ProjectAnswer.from_summary(
            self._projects.create(self._account_id_of(request), body.name, body.owner_team_id)
        )

    def _read_project(self, request: Request, project_id: str) -> ProjectDetailAnswer:
        return ProjectDetailAnswer.from_detail(self._projects.get(self._account_id_of(request), project_id))

    def _rename_project(self, request: Request, project_id: str, body: NameRequest) -> ProjectAnswer:
        return ProjectAnswer.from_summary(self._projects.rename(self._account_id_of(request), project_id, body.name))

    def _delete_project(self, request: Request, project_id: str) -> None:
        self._projects.delete(self._account_id_of(request), project_id)

    def _set_project_member(
        self, request: Request, project_id: str, account_id: str, body: RoleRequest
    ) -> ProjectDetailAnswer:
        actor_id: str = self._account_id_of(request)
        self._projects.set_member(actor_id, project_id, account_id, body.role)
        return ProjectDetailAnswer.from_detail(self._projects.get(actor_id, project_id))

    def _remove_project_member(self, request: Request, project_id: str, account_id: str) -> None:
        self._projects.remove_member(self._account_id_of(request), project_id, account_id)

    def _propose_link(
        self, request: Request, project_id: str, team_id: str, body: LinkAccessRequest
    ) -> LinkStateAnswer:
        return LinkStateAnswer(
            state=self._links.propose(self._account_id_of(request), team_id, project_id, body.access)
        )

    def _remove_link(self, request: Request, project_id: str, team_id: str) -> None:
        self._links.remove(self._account_id_of(request), team_id, project_id)

    def _withdraw_request(self, request: Request, project_id: str, team_id: str) -> None:
        self._links.withdraw_request(self._account_id_of(request), team_id, project_id)
