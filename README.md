# WebOrganization

## Overview

WebOrganization gives a web application where people work on shared files the shape of an organization: members,
teams and projects, kept by a FastAPI server. What may be done is named by capabilities the application declares,
such as `files.edit` on a project or `billing.manage` in the organization, beside those of the organization itself,
such as `members.manage` or `team.links`. Roles name sets of capabilities, and every place a member holds plays one:
an organization role for every member, a team role in each team, and a project role for people given a place in a
project directly. A team linked to a project gives its members what both their team role and the link access give.
Nobody gives more than they hold ([docs/policy.md](docs/policy.md)).

Organizations differ in how they link teams and projects, so an `OrganizationPolicy` decides it. Three presets cover
the usual ways:

| Preset | Who proposes a link | Whose consent it needs | Projects are created |
|--------|---------------------|------------------------|----------------------|
| `project_led()` (default) | Project managers | The project | By any member allowed to, who manages them |
| `team_led()` | Team leaders | Both sides | Under a team, whose leaders manage them |
| `mutual()` | Either side | Both sides | By any member allowed to, who manages them |

Signing in is left to the application, for example with [WebAuth](https://github.com/ry-yoshida-dev/WebAuth): the
organization only knows accounts by their identifiers.

| Package | Role |
|---------|------|
| [servers/python](servers/python) | Python `WebOrganization`: the routes, the rules and the storage |
| [docs](docs) | The [policy](docs/policy.md) and the [protocol](docs/protocol.md) between screens and the server |

## Installation

```bash
pip install "web-organization-server @ git+https://github.com/ry-yoshida-dev/WebOrganization#subdirectory=servers/python"
```

## Usage

Declare the capabilities and roles, then add the routes next to the sign-in, and the first administrator from the
application's own code:

```python
from pathlib import Path

from fastapi import FastAPI
from web_organization_server import (
    AccessModel,
    CapabilityScope,
    OrganizationCapability,
    OrganizationPolicy,
    WebOrganization,
)

VIEW, EDIT, DELETE, BILLING = "files.view", "files.edit", "files.delete", "billing.manage"
FILES = frozenset({VIEW, EDIT, DELETE})
ORGANIZATION = OrganizationCapability.of_scope(CapabilityScope.ORGANIZATION)
TEAM = OrganizationCapability.of_scope(CapabilityScope.TEAM)
PROJECT = OrganizationCapability.of_scope(CapabilityScope.PROJECT)

access_model = AccessModel(
    project_capabilities=FILES,
    organization_capabilities=frozenset({BILLING}),
    organization_roles={
        "owner": ORGANIZATION | {BILLING},
        "people": frozenset({OrganizationCapability.MANAGE_MEMBERS}),
        "auditor": frozenset({OrganizationCapability.OVERSEE_PROJECTS}),
        "member": frozenset({OrganizationCapability.CREATE_TEAMS, OrganizationCapability.CREATE_PROJECTS}),
        "guest": frozenset(),
    },
    team_roles={
        "lead": FILES | TEAM | PROJECT,
        "recruiter": frozenset({VIEW, OrganizationCapability.MANAGE_TEAM_MEMBERS}),
        "reviewer": frozenset({VIEW, EDIT}),
    },
    link_accesses={
        "read": frozenset({VIEW}),
        "write": FILES,
        "own": FILES | PROJECT,
    },
    project_roles={
        "owner": FILES | PROJECT,
        "coordinator": frozenset({VIEW}) | PROJECT,
        "guest": frozenset({VIEW}),
    },
    team_creator_role="lead",
    project_creator_role="owner",
    owner_link_access="own",
)
organization = WebOrganization.with_sqlite(
    Path("organization.db"),
    lambda request: auth.current_account(request).account_id,  # auth is a WebAuth instance
    OrganizationPolicy.team_led(access_model),
)
app = FastAPI()
auth.install(app)
organization.install(app)
organization.members.enroll(admin_account_id, "Administrator", "owner")
```

`members.enroll` adds a member without asking who acts, and `members.assign` gives an account a role whether it
has joined or not, for roles the application decides itself, such as administrators named in its settings.

Here `people` add and remove members but cannot make anyone an owner, auditors see every project without managing
the organization, recruiters fill a team without renaming it or linking it, coordinators run a project without
deleting its files, and guests are given a project to read without joining a team.

For projects the application keeps itself:

- `members.admit` adds an account in the default role unless it has joined.
- `projects.enroll` keeps a project under the application's own identifier, managed by a member.
- `projects.exists` tells whether a project has been brought in.
- `projects.find_held_projects` tells what an account may do with each project, for the application's own lists.

`AccessModel.default()`, used when none is given, declares `project.view` and `project.edit`, with the
`administrator` and `member` organization roles, `leader`, `editor` and `viewer` team roles, `view`, `edit` and
`manage` links, and `manager`, `editor` and `viewer` project roles.

Guard the application's own routes, on project files and in the organization:

```python
from typing import Annotated

from fastapi import Depends
from web_organization_server import Member, ProjectAccess

can_delete = organization.require_capability(DELETE)
can_bill = organization.require_organization_capability(BILLING)


@app.delete("/projects/{project_id}/files/{name}")
def delete_file(name: str, access: Annotated[ProjectAccess, Depends(can_delete)]) -> None:
    ...


@app.get("/billing")
def read_billing(member: Annotated[Member, Depends(can_bill)]) -> None:
    ...
```

## Development

GitHub Actions runs ruff, mypy, basedpyright and pytest for [servers/python](servers/python).
