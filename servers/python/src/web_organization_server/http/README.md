# http

## Overview

Routes and the shapes of requests and answers.

## Components

| Component | Responsibility |
|-----------|----------------|
| [access_model_answer.py](access_model_answer.py) | Answer: capabilities and the roles giving them |
| [join_request.py](join_request.py) | Request body: joining the organization |
| [link_access_request.py](link_access_request.py) | Request body: the link access a link gives |
| [link_answer.py](link_answer.py) | Answer: a link between a team and a project |
| [link_request_answer.py](link_request_answer.py) | Answer: a link waiting for consent |
| [link_state_answer.py](link_state_answer.py) | Answer: where a proposed link stands |
| [me_answer.py](me_answer.py) | Answer: the member reading, with their capabilities, teams and projects |
| [member_answer.py](member_answer.py) | Answer: a member |
| [member_change_request.py](member_change_request.py) | Request body: a change to a member |
| [member_request.py](member_request.py) | Request body: a member added by someone managing members |
| [name_request.py](name_request.py) | Request body: a name for a team or a project |
| [organization_routes.py](organization_routes.py) | Routes called by the organization screens |
| [policy_answer.py](policy_answer.py) | Answer: how the organization is run |
| [project_answer.py](project_answer.py) | Answer: a project, with the capabilities the reader holds |
| [membership_answer.py](membership_answer.py) | Answer: a member's place in a team or a project |
| [project_detail_answer.py](project_detail_answer.py) | Answer: a project with its members, links and requests |
| [project_request.py](project_request.py) | Request body: a new project |
| [team_answer.py](team_answer.py) | Answer: a team, with the part the reader plays |
| [team_detail_answer.py](team_detail_answer.py) | Answer: a team with its members, links and requests |
| [role_request.py](role_request.py) | Request body: the team role or project role a member plays |
