from collections.abc import Callable

import pytest

from web_organization_server import LinkSide, OrganizationPolicy


def test_default_policy_lets_projects_take_teams_on() -> None:
    policy = OrganizationPolicy()
    assert policy.proposing_sides == {LinkSide.PROJECT}
    assert policy.consenting_sides == {LinkSide.PROJECT}


def test_project_consent_is_always_needed() -> None:
    with pytest.raises(ValueError, match="consenting_sides"):
        OrganizationPolicy(proposing_sides=frozenset({LinkSide.TEAM}), consenting_sides=frozenset({LinkSide.TEAM}))


def test_some_side_must_propose() -> None:
    with pytest.raises(ValueError, match="proposing_sides"):
        OrganizationPolicy(proposing_sides=frozenset())


@pytest.mark.parametrize(
    ("field", "build"),
    [
        ("max_teams_per_project", lambda: OrganizationPolicy(max_teams_per_project=0)),
        ("max_projects_per_team", lambda: OrganizationPolicy(max_projects_per_team=0)),
        ("max_managing_teams_per_project", lambda: OrganizationPolicy(max_managing_teams_per_project=0)),
    ],
)
def test_limits_are_at_least_one(field: str, build: Callable[[], OrganizationPolicy]) -> None:
    with pytest.raises(ValueError, match=field):
        build()


def test_presets() -> None:
    team_led = OrganizationPolicy.team_led()
    assert team_led.is_owner_team_required
    assert team_led.proposing_sides == {LinkSide.TEAM}
    assert team_led.consenting_sides == {LinkSide.PROJECT, LinkSide.TEAM}
    assert team_led.max_managing_teams_per_project == 1
    assert OrganizationPolicy.project_led(max_projects_per_team=1).max_projects_per_team == 1
    assert OrganizationPolicy.mutual().proposing_sides == {LinkSide.PROJECT, LinkSide.TEAM}
