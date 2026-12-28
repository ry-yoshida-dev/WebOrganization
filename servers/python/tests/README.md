# tests

## Overview

Tests of the server, through the services and through its routes.

## Components

| Component | Responsibility |
|-----------|----------------|
| [conftest.py](conftest.py) | Fixtures: organizations with an administrator and four members, and the default names |
| [test_access_model.py](test_access_model.py) | Granting capabilities, and checking of the access model |
| [test_custom_access.py](test_custom_access.py) | The application's own capabilities and roles, in the organization, teams and projects |
| [refusal.py](refusal.py) | Expecting a request refused for a reason |
| [test_example.py](test_example.py) | The demo server |
| [test_links.py](test_links.py) | Proposing, consenting to, changing and ending links under each policy |
| [test_members.py](test_members.py) | Joining, adding, changing and removing members |
| [test_name_normalizer.py](test_name_normalizer.py) | The characters a name may hold |
| [test_policy.py](test_policy.py) | Checking of the policy, and its presets |
| [test_projects.py](test_projects.py) | Projects, their members, and capabilities under the default model |
| [test_routes.py](test_routes.py) | The routes, and guarding the application's own routes |
| [test_storage.py](test_storage.py) | The SQLite store |
| [test_teams.py](test_teams.py) | Teams, their members and leaders |
