# Policy

## Capabilities

A capability names something that may be done, such as `files.delete`. Each is held in one scope: the whole
organization, one team, or one project. The application declares its own for projects and for the organization in
an `AccessModel`, and checks them on its routes with `require_capability` and `require_organization_capability`.
The organization adds these:

| Capability | Scope | Gives |
|------------|-------|-------|
| `members.manage` | Organization | Add and remove members, rename them and set their organization roles |
| `teams.create` | Organization | Create teams |
| `projects.create` | Organization | Create projects |
| `teams.oversee` | Organization | Hold every capability a team role may give, in every team |
| `projects.oversee` | Organization | Hold every capability on every project |
| `team.manage` | Team | Rename and delete the team |
| `team.members` | Team | Add and remove members of the team, and set their team roles |
| `team.links` | Team | Answer for the team in links, and create projects under it |
| `project.manage` | Project | Rename and delete the project |
| `project.members` | Project | Add and remove members of the project, and set their project roles |
| `project.links` | Project | Answer for the project in links |

## Roles

Roles are sets of capabilities, named in the access model:

| Kind | Played by | Gives |
|------|-----------|-------|
| Organization role | Every member | Organization capabilities |
| Team role | Each member of a team | Team capabilities, and project capabilities on the projects the team is linked to |
| Link access | Each team linked to a project | The most the team's members hold on the project |
| Project role | A member given a place in a project directly | Project capabilities |

A member of a linked team holds, on the project, the capabilities both their team role and the link access give. A
member holds what any of their places gives: several teams, and a project role. A member holding no capability on a
project is told it does not exist.

Nobody gives more than they hold. A member managing members, team members or project members may only give roles,
and change or remove members playing roles, whose capabilities they all hold themselves; answering for a project in
a link needs every capability the access gives. Members may always rename themselves, leave the organization, a
team or a project.

## Access model

| Field | Meaning |
|-------|---------|
| `project_capabilities` | Capabilities on projects the application declares |
| `organization_capabilities` | Capabilities in the organization the application declares; none by default |
| `organization_roles` | Capabilities each organization role gives; by default `administrator` and `member` |
| `team_roles` | Capabilities each team role gives |
| `link_accesses` | Project capabilities each link access gives |
| `project_roles` | Project capabilities each project role gives |
| `default_organization_role` | Role of members joining by themselves or added without one; `member` by default |
| `team_creator_role` | Role of the member creating a team; must be leading |
| `project_creator_role` | Role of the member creating a project not under a team; must be managing |
| `owner_link_access` | Access of the link to the team a project is created under; must be managing |

Three kinds of role keep each thing in hand:

| Kind | Gives |
|------|-------|
| Administrative organization role | Every organization capability, the application's included; some role must be one |
| Leading team role | Every team capability of the organization, and every project capability of it |
| Managing project role or link access | Every project capability of the organization |

A leading team role gives the project capabilities too, so that a team linked with a managing access always has
someone managing the project. Roles and accesses are kept by name: a changed definition applies to existing members
and links, and the server refuses to start while the store holds a name the model no longer defines.

The default organization roles are:

| Role | Gives |
|------|-------|
| `administrator` | Every organization capability |
| `member` | `teams.create`, `projects.create` |

`AccessModel.default()` declares `project.view` and `project.edit`, with these team roles, link accesses and
project roles, `leader` and `manage` also giving every team and project capability of the organization they may:

| Team role | Link `manage` | Link `edit` | Link `view` |
|-----------|---------------|-------------|-------------|
| `leader` | `project.view`, `project.edit`, managing | `project.view`, `project.edit` | `project.view` |
| `editor` | `project.view`, `project.edit` | `project.view`, `project.edit` | `project.view` |
| `viewer` | `project.view` | `project.view` | `project.view` |

| Project role | Gives |
|--------------|-------|
| `manager` | `project.view`, `project.edit`, and every project capability of the organization |
| `editor` | `project.view`, `project.edit` |
| `viewer` | `project.view` |

## Invariants

These always hold, and changes breaking them are refused with `409`:

- The organization has a member in an administrative role (`last_administrator`).
- Every team has a member in a leading role (`last_team_leader`).
- Every project has a member in a managing project role or a team linked with a managing access
  (`last_project_manager`).

## Links

Proposing a link and consenting to one are the same act: someone answering for one side asks for a link with some
access. The link holds once every side in `consenting_sides` has asked for the same access, and waits as a request
until then. Asking for another access replaces the request, as a counter-proposal. Changing the access of a link
works the same way, the old access staying in effect meanwhile. Either side may end a link, or withdraw or decline
a request, at any time.

## Settings

| Setting | Default | Effect |
|---------|---------|--------|
| `access_model` | `AccessModel.default()` | Capabilities and the roles giving them |
| `proposing_sides` | project | Sides whose people may propose a link |
| `consenting_sides` | project | Sides whose consent a link needs; always includes the project, since a link opens its files |
| `max_teams_per_project` | none | Most teams one project may be linked to |
| `max_projects_per_team` | none | Most projects one team may be linked to; 1 makes every team belong to one project |
| `max_managing_teams_per_project` | none | Most teams linked with a managing access; 1 gives every project one owning team |
| `is_owner_team_required` | false | Projects can only be created under a team, linked with `owner_link_access` |
| `is_joining_open` | false | Anyone signed in may join in `default_organization_role`, rather than being added |
| `is_project_list_open` | false | Members see every project in the list, rather than only those they may use |

A changed policy applies to what is done from then on; links already made are kept.
