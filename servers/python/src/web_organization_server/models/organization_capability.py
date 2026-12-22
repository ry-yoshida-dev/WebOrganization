"""Capabilities the organization itself gives meaning to."""

from enum import StrEnum

from .capability_scope import CapabilityScope


class OrganizationCapability(StrEnum):
    """Capability the organization itself gives meaning to, beside those the application declares.

    Being strings, they sit in the same sets as the application's own capabilities.
    """

    MANAGE_MEMBERS = "members.manage"
    """Add and remove members, rename them and set their organization roles."""
    CREATE_TEAMS = "teams.create"
    """Create teams."""
    CREATE_PROJECTS = "projects.create"
    """Create projects."""
    OVERSEE_TEAMS = "teams.oversee"
    """Hold every capability a team role may give, in every team."""
    OVERSEE_PROJECTS = "projects.oversee"
    """Hold every capability on every project."""
    MANAGE_TEAM = "team.manage"
    """Rename and delete the team."""
    MANAGE_TEAM_MEMBERS = "team.members"
    """Add and remove members of the team, and set their team roles."""
    ANSWER_TEAM_LINKS = "team.links"
    """Answer for the team in links, and create projects under it."""
    MANAGE_PROJECT = "project.manage"
    """Rename and delete the project."""
    MANAGE_PROJECT_MEMBERS = "project.members"
    """Add and remove members of the project, and set their project roles."""
    ANSWER_PROJECT_LINKS = "project.links"
    """Answer for the project in links."""

    @property
    def scope(self) -> CapabilityScope:
        """What the capability is held on."""
        match self:
            case (
                OrganizationCapability.MANAGE_MEMBERS
                | OrganizationCapability.CREATE_TEAMS
                | OrganizationCapability.CREATE_PROJECTS
                | OrganizationCapability.OVERSEE_TEAMS
                | OrganizationCapability.OVERSEE_PROJECTS
            ):
                return CapabilityScope.ORGANIZATION
            case (
                OrganizationCapability.MANAGE_TEAM
                | OrganizationCapability.MANAGE_TEAM_MEMBERS
                | OrganizationCapability.ANSWER_TEAM_LINKS
            ):
                return CapabilityScope.TEAM
            case (
                OrganizationCapability.MANAGE_PROJECT
                | OrganizationCapability.MANAGE_PROJECT_MEMBERS
                | OrganizationCapability.ANSWER_PROJECT_LINKS
            ):
                return CapabilityScope.PROJECT

    @classmethod
    def of_scope(cls, scope: CapabilityScope) -> frozenset[str]:
        """Find the capabilities of the organization held on one kind of thing.

        Parameters
        ----------
        scope : CapabilityScope
            What they are held on.

        Returns
        -------
        frozenset[str]
            The capabilities.
        """
        return frozenset(capability for capability in cls if capability.scope is scope)
