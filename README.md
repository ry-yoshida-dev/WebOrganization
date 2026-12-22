# WebOrganization

## Overview

WebOrganization gives a web application where people work on shared files the shape of an organization: members,
teams and projects, kept by a FastAPI server. Every team has at least one leader, who manages it and always edits.
Teams are linked to projects with view, edit or manage access, and what each member may do with a project follows
from their role in the linked teams.

Organizations differ in how they link teams and projects, so an `OrganizationPolicy` decides it
([docs/policy.md](docs/policy.md)). Three presets cover the usual ways:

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

Add the routes next to the sign-in, and the first administrator from the application's own code:

```python
from pathlib import Path

from fastapi import FastAPI
from web_organization_server import MemberRole, OrganizationPolicy, WebOrganization

organization = WebOrganization.with_sqlite(
    Path("organization.db"),
    lambda request: auth.current_account(request).account_id,  # auth is a WebAuth instance
    OrganizationPolicy.team_led(),
)
app = FastAPI()
auth.install(app)
organization.install(app)
organization.members.enroll(admin_account_id, "Administrator", MemberRole.ADMINISTRATOR)
```

Guard the application's own routes on project files:

```python
from typing import Annotated

from fastapi import Depends
from web_organization_server import ProjectAccess, ProjectPermission

can_edit = organization.require_project_permission(ProjectPermission.EDIT)


@app.put("/projects/{project_id}/files/{name}")
def save_file(name: str, access: Annotated[ProjectAccess, Depends(can_edit)]) -> None:
    ...
```

## Development

GitHub Actions runs ruff, mypy, basedpyright and pytest for [servers/python](servers/python).
