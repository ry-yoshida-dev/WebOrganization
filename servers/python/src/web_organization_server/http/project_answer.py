"""Answer: a project, with what the reader may do."""

from typing import Self

from pydantic import BaseModel

from ..models import Project, ProjectSummary


class ProjectAnswer(BaseModel):
    """Answer: a project, with the capabilities the reader holds on it, empty when none."""

    project_id: str
    name: str
    capabilities: list[str]

    @classmethod
    def from_project(cls, project: Project, capabilities: frozenset[str]) -> Self:
        """Describe a project."""
        return cls(project_id=project.project_id, name=project.name, capabilities=sorted(capabilities))

    @classmethod
    def from_summary(cls, summary: ProjectSummary) -> Self:
        """Describe a project in a list."""
        return cls.from_project(summary.project, summary.capabilities)
