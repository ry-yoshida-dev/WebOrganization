# Protocol

Routes are placed under `/api/organization` unless another prefix is given. Every route needs the account the
application finds for the request; bodies and answers are JSON. A refused request answers with
`{"error": "<code>"}`, the codes being those of `OrganizationErrorCode`; members who may do nothing with a project
are answered `project_not_found`, so that its existence is not given away. Roles and link accesses are sent by name;
names the access model does not define are answered `unknown_organization_role`, `unknown_team_role`,
`unknown_project_role` and `unknown_link_access`.

| Method | Path | Body | Answer |
|--------|------|------|--------|
| GET | `/policy` | | The policy with its access model, for the screens to offer only what is allowed |
| GET | `/me` | | The member, their organization capabilities, teams and usable projects; `not_a_member` before joining |
| POST | `/join` | `display_name` | The new member in the default role, when the policy opens joining |
| GET | `/members` | | Every member |
| POST | `/members` | `account_id`, `display_name`, `role` optional | The member added by someone managing members |
| PATCH | `/members/{account_id}` | `display_name`, `role`, each optional | The member changed |
| DELETE | `/members/{account_id}` | | Nothing: the member left or was removed |
| GET | `/teams` | | Every team, with the reader's role in each |
| POST | `/teams` | `name` | The team, led by its creator |
| GET | `/teams/{team_id}` | | The team with its members; links and requests only for its members and overseers |
| PATCH | `/teams/{team_id}` | `name` | The team renamed |
| DELETE | `/teams/{team_id}` | | Nothing |
| PUT | `/teams/{team_id}/members/{account_id}` | `role` | The team with its members, links and requests |
| DELETE | `/teams/{team_id}/members/{account_id}` | | Nothing: the member left or was removed |
| GET | `/projects` | | The projects the reader may use, with the capabilities they hold |
| POST | `/projects` | `name`, `owner_team_id` optional | The project |
| GET | `/projects/{project_id}` | | The project with the reader's capabilities, its members, links and requests |
| PATCH | `/projects/{project_id}` | `name` | The project renamed |
| DELETE | `/projects/{project_id}` | | Nothing |
| PUT | `/projects/{project_id}/members/{account_id}` | `role` | The project with its members, links and requests |
| DELETE | `/projects/{project_id}/members/{account_id}` | | Nothing: the member left or was removed |
| PUT | `/projects/{project_id}/teams/{team_id}` | `access` | `state`: `active`, or `pending` until the other side agrees |
| DELETE | `/projects/{project_id}/teams/{team_id}` | | Nothing: the link and any request ended |
| DELETE | `/projects/{project_id}/teams/{team_id}/request` | | Nothing: the request withdrawn or declined |
