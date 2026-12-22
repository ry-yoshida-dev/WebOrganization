# models

## Overview

Data the services work on.

## Components

| Component | Responsibility |
|-----------|----------------|
| [capability_scope.py](capability_scope.py) | What a capability is held on: the organization, a team or a project |
| [link_request.py](link_request.py) | Link waiting for the consent of the other side |
| [link_side.py](link_side.py) | Ends of a link: the project and the team |
| [link_state.py](link_state.py) | Where a proposed link stands |
| [member.py](member.py) | Person taking part in the organization |
| [organization_capability.py](organization_capability.py) | Capabilities the organization itself gives meaning to |
| [project.py](project.py) | Body of work whose files the members share |
| [project_access.py](project_access.py) | Capabilities a member holds on a project |
| [project_detail.py](project_detail.py) | Project with its members, links and requests |
| [project_membership.py](project_membership.py) | Place of a member in a project, given directly |
| [project_summary.py](project_summary.py) | Project in a list, with the capabilities the reader holds |
| [team.py](team.py) | Group of members working together |
| [team_detail.py](team_detail.py) | Team with its members, links and requests |
| [team_membership.py](team_membership.py) | Place of a member in a team |
| [team_project_link.py](team_project_link.py) | Team working on a project |
| [team_summary.py](team_summary.py) | Team in a list, with the part the reader plays |
