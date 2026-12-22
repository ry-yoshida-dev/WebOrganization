"""Body of work whose files the members share."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Project:
    """Body of work whose files the members share; who may use it follows from its managers and linked teams.

    Parameters
    ----------
    project_id : str
        Identifier of the project.
    name : str
        Name shown to the members.
    """

    project_id: str
    name: str
