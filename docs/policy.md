# Policy

## Roles and permissions

| Who | May |
|-----|-----|
| Administrator | Everything, and stands for both sides of a link |
| Member | Read every team and member; create teams and projects unless the policy keeps them from it |
| Team leader | Rename and delete the team, set its members' roles, and answer for the team in links |
| Project manager | Rename and delete the project, name other managers, and answer for the project in links |

A project is managed by the members named as its managers and by the leaders of every team linked to it with
`manage`. Other members of a linked team get what their role allows of the link's access; a member in several
linked teams gets the highest:

| Team role | Link `manage` | Link `edit` | Link `view` |
|-----------|---------------|-------------|-------------|
| `leader` | manage | edit | view |
| `editor` | edit | edit | view |
| `viewer` | view | view | view |

These always hold, and changes breaking them are refused with `409`:

- Every team has at least one leader (`last_team_leader`).
- Every project has a named manager or a team linked with `manage` (`last_project_manager`).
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
| `proposing_sides` | project | Sides whose people may propose a link |
| `consenting_sides` | project | Sides whose consent a link needs; always includes the project, since a link opens its files |
| `max_teams_per_project` | none | Most teams one project may be linked to |
| `max_projects_per_team` | none | Most projects one team may be linked to; 1 makes every team belong to one project |
| `max_managing_teams_per_project` | none | Most teams linked with `manage`; 1 gives every project one owning team |
| `is_owner_team_required` | false | Projects can only be created under a team, linked with `manage` |
| `team_creator_role` | member | Least standing needed to create a team |
| `project_creator_role` | member | Least standing needed to create a project |
| `is_joining_open` | false | Anyone signed in may join as a member, rather than being added by an administrator |
| `is_project_list_open` | false | Members see every project in the list, rather than only those they may use |

A changed policy applies to what is done from then on; links already made are kept.
