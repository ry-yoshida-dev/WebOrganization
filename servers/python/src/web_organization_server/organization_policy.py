"""How the organization is run: who may create what, and how teams and projects are linked."""

from dataclasses import dataclass, field
from typing import Self

from .access_model import AccessModel
from .models import LinkSide, MemberRole


@dataclass(frozen=True)
class OrganizationPolicy:
    """How the organization is run: who may create what, and how teams and projects are linked.

    Organizations think of teams and projects differently. Some give a project its teams, some give a team its
    projects, and some let both sides agree. A link always has the same shape; the policy says which side may
    propose it, whose consent it needs, and how many links each side may have. A project created under a team is
    linked to it with the access model's ``owner_link_access``, so that the team's leaders manage it. The
    ``project_led``, ``team_led`` and ``mutual`` presets cover the usual cases.

    Administrators may always do everything, and stand for both sides of a link. A changed policy applies to what is
    done from then on; links already made are kept.

    Parameters
    ----------
    access_model : AccessModel
        Capabilities, team roles and link accesses.
    proposing_sides : frozenset[LinkSide]
        Sides whose people may propose a link. The other side may always consent to a proposal.
    consenting_sides : frozenset[LinkSide]
        Sides whose consent a link needs. It always includes the project, since a link opens the project's files to
        the team.
    max_teams_per_project : int | None
        Most teams one project may be linked to, or None for no limit.
    max_projects_per_team : int | None
        Most projects one team may be linked to, or None for no limit.
    max_managing_teams_per_project : int | None
        Most teams one project may be linked to with an access giving ``MANAGE_PROJECT``, or None for no limit.
    is_owner_team_required : bool
        Whether a project can only be created under a team, whose leaders then manage it.
    team_creator_role : MemberRole
        Least standing needed to create a team.
    project_creator_role : MemberRole
        Least standing needed to create a project.
    is_joining_open : bool
        Whether anyone signed in may join the organization as a member, rather than being added by an administrator.
    is_project_list_open : bool
        Whether members see every project in the list, rather than only those they may use.

    Raises
    ------
    ValueError
        If no side may propose, the project's consent is not needed, or a limit is below 1.
    """

    access_model: AccessModel = field(default_factory=AccessModel.default)
    proposing_sides: frozenset[LinkSide] = frozenset({LinkSide.PROJECT})
    consenting_sides: frozenset[LinkSide] = frozenset({LinkSide.PROJECT})
    max_teams_per_project: int | None = None
    max_projects_per_team: int | None = None
    max_managing_teams_per_project: int | None = None
    is_owner_team_required: bool = False
    team_creator_role: MemberRole = MemberRole.MEMBER
    project_creator_role: MemberRole = MemberRole.MEMBER
    is_joining_open: bool = False
    is_project_list_open: bool = False

    def __post_init__(self) -> None:
        """Check the settings."""
        if not self.proposing_sides:
            raise ValueError("proposing_sides must name at least one side")
        if LinkSide.PROJECT not in self.consenting_sides:
            raise ValueError("consenting_sides must include LinkSide.PROJECT: a link opens the project to the team")
        limits: dict[str, int | None] = {
            "max_teams_per_project": self.max_teams_per_project,
            "max_projects_per_team": self.max_projects_per_team,
            "max_managing_teams_per_project": self.max_managing_teams_per_project,
        }
        for name, limit in limits.items():
            if limit is not None and limit < 1:
                raise ValueError(f"{name} must be at least 1 or None, got {limit}")

    @classmethod
    def project_led(cls, access_model: AccessModel | None = None, max_projects_per_team: int | None = None) -> Self:
        """Projects take teams on: their managers link teams without asking.

        Parameters
        ----------
        access_model : AccessModel | None
            Capabilities, team roles and link accesses, or None for ``AccessModel.default()``.
        max_projects_per_team : int | None
            Most projects one team may work on; 1 makes every team belong to one project.

        Returns
        -------
        Self
            The policy.
        """
        return cls(
            access_model=access_model or AccessModel.default(),
            proposing_sides=frozenset({LinkSide.PROJECT}),
            consenting_sides=frozenset({LinkSide.PROJECT}),
            max_projects_per_team=max_projects_per_team,
        )

    @classmethod
    def team_led(cls, access_model: AccessModel | None = None, max_managing_teams_per_project: int | None = 1) -> Self:
        """Teams own their projects: projects are created under a team, and other teams ask to join them.

        Parameters
        ----------
        access_model : AccessModel | None
            Capabilities, team roles and link accesses, or None for ``AccessModel.default()``.
        max_managing_teams_per_project : int | None
            Most teams managing one project; 1 gives every project a single owning team.

        Returns
        -------
        Self
            The policy.
        """
        return cls(
            access_model=access_model or AccessModel.default(),
            proposing_sides=frozenset({LinkSide.TEAM}),
            consenting_sides=frozenset({LinkSide.PROJECT, LinkSide.TEAM}),
            max_managing_teams_per_project=max_managing_teams_per_project,
            is_owner_team_required=True,
        )

    @classmethod
    def mutual(cls, access_model: AccessModel | None = None) -> Self:
        """Either side proposes, and a link holds once both have agreed.

        Parameters
        ----------
        access_model : AccessModel | None
            Capabilities, team roles and link accesses, or None for ``AccessModel.default()``.

        Returns
        -------
        Self
            The policy.
        """
        return cls(
            access_model=access_model or AccessModel.default(),
            proposing_sides=frozenset({LinkSide.PROJECT, LinkSide.TEAM}),
            consenting_sides=frozenset({LinkSide.PROJECT, LinkSide.TEAM}),
        )
