# http

## Overview

Routes and the shapes of requests and answers.

## Components

| Component | Responsibility |
|-----------|----------------|
| [access_model_answer.py](access_model_answer.py) | Answer: capabilities, team roles and link accesses |
| [join_request.py](join_request.py) | Request body: joining the organization |
| [link_access_request.py](link_access_request.py) | Request body: the link access a link gives |
| [link_answer.py](link_answer.py) | Answer: a link between a team and a project |
| [link_request_answer.py](link_request_answer.py) | Answer: a link waiting for consent |
| [link_state_answer.py](link_state_answer.py) | Answer: where a proposed link stands |
| [me_answer.py](me_answer.py) | Answer: the member reading, with their teams and projects |
| [member_answer.py](member_answer.py) | Answer: a member |
| [member_change_request.py](member_change_request.py) | Request body: a change to a member |
| [member_request.py](member_request.py) | Request body: a member added by an administrator |
| [name_request.py](name_request.py) | Request body: a name for a team or a project |
| [organization_routes.py](organization_routes.py) | Routes called by the organization screens |
| [policy_answer.py](policy_answer.py) | Answer: how the organization is run |
| [project_answer.py](project_answer.py) | Answer: a project, with the capabilities the reader holds |
| [project_detail_answer.py](project_detail_answer.py) | Answer: a project with its managers, links and requests |
| [project_request.py](project_request.py) | Request body: a new project |
| [team_answer.py](team_answer.py) | Answer: a team, with the part the reader plays |
| [team_detail_answer.py](team_detail_answer.py) | Answer: a team with its members, links and requests |
| [team_member_answer.py](team_member_answer.py) | Answer: a member of a team |
| [team_role_request.py](team_role_request.py) | Request body: the team role a member plays |
