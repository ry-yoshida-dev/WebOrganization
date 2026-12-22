# Policy

## Capabilities

A capability names something that may be done with a project, such as `files.delete`. The application declares its
own in an `AccessModel`, and checks them on its routes with `require_capability`. The organization adds two:

| Capability | Gives |
|------------|-------|
| `project.manage` | Rename and delete the project, name other managers, and answer for the project in links |
| `team.manage` | Rename and delete the team, set its members' roles, and answer for the team in links |

The access model names sets of capabilities as team roles and as link accesses. A member of a linked team holds,
on the project, the capabilities both their role and the link give; a member in several linked teams holds those of
any of them. A member holding no capability on a project is told it does not exist.

| Who | May |
|-----|-----|
| Administrator | Everything, holds every capability on every project, and stands for both sides of a link |
| Member | Read every team and member; create teams and projects unless the policy keeps them from it |
| Team leader | A member whose role gives `team.manage`: what that capability gives |
| Project manager | A member named as manager, holding every capability on the project |

## Access model

| Field | Meaning |
|-------|---------|
| `capabilities` | Capabilities the application declares |
| `team_roles` | Capabilities each team role gives, by name |
| `link_accesses` | Capabilities each link access gives, by name; never `team.manage` |
| `creator_role` | Role of the member creating a team; must give `team.manage` |
| `owner_link_access` | Access of the link to the team a project is created under; must give `project.manage` |

A role giving `team.manage` must also give `project.manage`, so that a link giving `project.manage` always leaves
a leader to manage the project. Roles and accesses are kept by name: a changed definition applies to existing teams
and links, and the server refuses to start while the store holds a name the model no longer defines.

`AccessModel.default()` declares `project.view` and `project.edit`, with these grants:

| Team role | Link `manage` | Link `edit` | Link `view` |
|-----------|---------------|-------------|-------------|
| `leader` | `project.view`, `project.edit`, `project.manage` | `project.view`, `project.edit` | `project.view` |
| `editor` | `project.view`, `project.edit` | `project.view`, `project.edit` | `project.view` |
| `viewer` | `project.view` | `project.view` | `project.view` |

## Invariants

These always hold, and changes breaking them are refused with `409`:

- Every team has at least one leader (`last_team_leader`).
- Every project has a named manager or a link giving `project.manage` (`last_project_manager`).
- The organization has at least one administrator (`last_administrator`).

## Links

Proposing a link and consenting to one are the same act: someone answering for one side asks for a link with some
access. The link holds once every side in `consenting_sides` has asked for the same access, and waits as a request
until then. Asking for another access replaces the request, as a counter-proposal. Changing the access of a link
works the same way, the old access staying in effect meanwhile. Either side may end a link, or withdraw or decline
a request, at any time.

## Settings

| Setting | Default | Effect |
|---------|---------|--------|
| `access_model` | `AccessModel.default()` | Capabilities, team roles and link accesses |
| `proposing_sides` | project | Sides whose people may propose a link |
| `consenting_sides` | project | Sides whose consent a link needs; always includes the project, since a link opens its files |
| `max_teams_per_project` | none | Most teams one project may be linked to |
| `max_projects_per_team` | none | Most projects one team may be linked to; 1 makes every team belong to one project |
| `max_managing_teams_per_project` | none | Most teams linked giving `project.manage`; 1 gives every project one owning team |
| `is_owner_team_required` | false | Projects can only be created under a team, linked with `owner_link_access` |
| `team_creator_role` | member | Least standing needed to create a team |
| `project_creator_role` | member | Least standing needed to create a project |
| `is_joining_open` | false | Anyone signed in may join as a member, rather than being added by an administrator |
| `is_project_list_open` | false | Members see every project in the list, rather than only those they may use |

A changed policy applies to what is done from then on; links already made are kept.
