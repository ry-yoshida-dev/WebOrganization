# services

## Overview

What the routes do, independent of HTTP. Each operation reads and writes within one transaction of the store, so
the rules it checks still hold when it writes.

## Components

| Component | Responsibility |
|-----------|----------------|
| [access_control.py](access_control.py) | Who may do what: capabilities held in the organization, in teams and on projects |
| [link_service.py](link_service.py) | Links between teams and projects, proposed and consented to as the policy says |
| [member_service.py](member_service.py) | Joining and leaving the organization, and the organization roles of members |
| [name_normalizer.py](name_normalizer.py) | Checking of the names members give |
| [organization_rules.py](organization_rules.py) | Rules every change must keep: administrators, leaders, managers and link limits |
| [project_service.py](project_service.py) | Projects, their members, and what members may do with them |
| [team_service.py](team_service.py) | Teams and their members |
