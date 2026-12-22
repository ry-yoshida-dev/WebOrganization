# web-organization-server

## Overview

FastAPI routes for the members, teams and projects of an organization sharing files. Every operation checks the
rules of the organization and the [policy](../../docs/policy.md) within one transaction of the store.

## Components

| Component | Responsibility |
|-----------|----------------|
| [src/web_organization_server](src/web_organization_server/README.md) | The package |
| [examples](examples/README.md) | Server to try the routes with made-up accounts |
| [tests](tests/README.md) | Tests |
| [pyproject.toml](pyproject.toml) | Package metadata, dependencies and tool settings |
| [uv.lock](uv.lock) | Exact versions of the dependencies |
| [.python-version](.python-version) | Python version for development |
| [LICENSE](LICENSE) | The repository's license, shipped in the package |

## Examples

The application's own code acts as a member, with the same rules as the routes:

```python
team = organization.teams.create("alice", "Design").team
organization.teams.set_member("alice", team.team_id, "bob", "editor")
project = organization.projects.create("alice", "Site", owner_team_id=team.team_id).project
organization.projects.capabilities_of("bob", project.project_id)  # frozenset({"project.view", "project.edit"})
organization.projects.set_member("alice", project.project_id, "carol", "viewer")  # without joining the team
```

The organization kept in the application's own database:

```python
WebOrganization(MyOrganizationStore(), account_id_of, OrganizationPolicy.mutual())
```
