"""Answer: the member reading, with their teams and projects."""

from pydantic import BaseModel

from .member_answer import MemberAnswer
from .project_answer import ProjectAnswer
from .team_answer import TeamAnswer


class MeAnswer(BaseModel):
    """Answer: the member reading, with the teams they are in and the projects they may use."""

    member: MemberAnswer
    teams: list[TeamAnswer]
    projects: list[ProjectAnswer]
