"""What a member may do with a project."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ProjectAccess:
    """What a member may do with a project, as found for a request.

    Parameters
    ----------
    account_id : str
        Account of the member.
    project_id : str
        Identifier of the project.
    capabilities : frozenset[str]
        Capabilities the member holds on the project, never empty.
    """

    account_id: str
    project_id: str
    capabilities: frozenset[str]
