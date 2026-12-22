"""Answer: a project, with what the reader may do."""

from typing import Self

from pydantic import BaseModel

from ..models import Project, ProjectPermission, ProjectSummary


class ProjectAnswer(BaseModel):
    """Answer: a project, with what the reader may do, or None when nothing."""

    project_id: str
    name: str
    permission: ProjectPermission | None

    @classmethod
    def of(cls, project: Project, permission: ProjectPermission | None) -> Self:
        """Describe a project."""
        return cls(project_id=project.project_id, name=project.name, permission=permission)

    @classmethod
    def of_summary(cls, summary: ProjectSummary) -> Self:
        """Describe a project in a list."""
        return cls.of(summary.project, summary.permission)
