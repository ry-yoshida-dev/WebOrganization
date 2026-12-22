# WebOrganization

## Overview

WebOrganization gives a web application where people work on shared files the shape of an organization: members,
teams and projects, kept by a FastAPI server. What may be done with a project is named by capabilities the
application declares, such as `files.edit` or `files.delete`. Teams are linked to projects with a link access, and
members play a team role; each names a set of capabilities, and a member holds on a project what both give
([docs/policy.md](docs/policy.md)).

Organizations differ in how they link teams and projects, so an `OrganizationPolicy` decides it. Three presets cover
the usual ways:

| Preset | Who proposes a link | Whose consent it needs | Projects are created |
|--------|---------------------|------------------------|----------------------|
| `project_led()` (default) | Project managers | The project | By any member, who manages them |
| `team_led()` | Team leaders | Both sides | Under a team, whose leaders manage them |
| `mutual()` | Either side | Both sides | By any member, who manages them |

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
from web_organization_server import AccessModel, MemberRole, OrganizationCapability, OrganizationPolicy, WebOrganization

VIEW, EDIT, DELETE = "files.view", "files.edit", "files.delete"
MANAGE_PROJECT, MANAGE_TEAM = OrganizationCapability.MANAGE_PROJECT, OrganizationCapability.MANAGE_TEAM

access_model = AccessModel(
    capabilities=frozenset({VIEW, EDIT, DELETE}),
    team_roles={
        "lead": frozenset({VIEW, EDIT, DELETE, MANAGE_PROJECT, MANAGE_TEAM}),
        "reviewer": frozenset({VIEW, EDIT}),
        "auditor": frozenset({VIEW}),
    },
    link_accesses={
        "read": frozenset({VIEW}),
        "write": frozenset({VIEW, EDIT, DELETE}),
        "own": frozenset({VIEW, EDIT, DELETE, MANAGE_PROJECT}),
    },
    creator_role="lead",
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
organization.members.enroll(admin_account_id, "Administrator", MemberRole.ADMINISTRATOR)
```

`AccessModel.default()`, used when none is given, declares `project.view` and `project.edit`, with `leader`, `editor`
and `viewer` roles and `view`, `edit` and `manage` links.

Guard the application's own routes on project files:

```python
from typing import Annotated

from fastapi import Depends
from web_organization_server import ProjectAccess

can_delete = organization.require_capability(DELETE)


@app.delete("/projects/{project_id}/files/{name}")
def delete_file(name: str, access: Annotated[ProjectAccess, Depends(can_delete)]) -> None:
    ...
```

## Development

GitHub Actions runs ruff, mypy, basedpyright and pytest for [servers/python](servers/python).
