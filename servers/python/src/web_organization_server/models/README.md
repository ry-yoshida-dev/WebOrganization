# models

## Overview

Data the services work on.

## Components

| Component | Responsibility |
|-----------|----------------|
| [link_request.py](link_request.py) | Link waiting for the consent of the other side |
| [link_side.py](link_side.py) | Ends of a link: the project and the team |
| [link_state.py](link_state.py) | Where a proposed link stands |
| [member.py](member.py) | Person taking part in the organization |
| [member_role.py](member_role.py) | Standing of a member in the whole organization |
| [project.py](project.py) | Body of work whose files the members share |
| [project_access.py](project_access.py) | What a member may do with a project |
| [project_detail.py](project_detail.py) | Project with its managers, links and requests |
| [project_permission.py](project_permission.py) | What may be done with a project and its files |
| [project_summary.py](project_summary.py) | Project in a list, with what the reader may do |
| [team.py](team.py) | Group of members working together |
| [team_detail.py](team_detail.py) | Team with its members, links and requests |
| [team_membership.py](team_membership.py) | Place of a member in a team |
| [team_project_link.py](team_project_link.py) | Team working on a project |
| [team_role.py](team_role.py) | Part a member plays in a team, and what it gives on linked projects |
| [team_summary.py](team_summary.py) | Team in a list, with the part the reader plays |
