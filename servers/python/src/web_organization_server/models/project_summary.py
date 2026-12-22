"""Project in a list, with what the member reading it may do."""

from dataclasses import dataclass

from .project import Project


@dataclass(frozen=True)
class ProjectSummary:
    """Project in a list, with what the member reading it may do.

    Parameters
    ----------
    project : Project
        The project.
    capabilities : frozenset[str]
        Capabilities the member holds on it, empty when the list shows every project and the member may do nothing.
    """

    project: Project
    capabilities: frozenset[str]
