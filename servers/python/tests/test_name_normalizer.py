import pytest
from refusal import refused

from web_organization_server import OrganizationErrorCode, WebOrganization
from web_organization_server.services import NameNormalizer


@pytest.mark.parametrize(
    "name",
    [
        pytest.param("調布市\u3000都市計画", id="full-width space"),
        pytest.param("Site\u00a0A", id="no-break space"),
        pytest.param("Site A", id="space"),
        pytest.param("髙橋\ue000", id="private use character"),
    ],
)
def test_a_name_holds_any_space_within_a_line(name: str) -> None:
    assert NameNormalizer(100).normalize(name) == name


def test_the_spaces_around_a_name_are_trimmed() -> None:
    assert NameNormalizer(100).normalize("\u3000調布市\u3000") == "調布市"


@pytest.mark.parametrize("character", ["\n", "\t", "\x00", "\x7f", "\x85", "\u2028", "\u2029", "\ud800"])
def test_a_name_holds_no_control_character_line_break_or_surrogate(character: str) -> None:
    with refused(OrganizationErrorCode.INVALID_NAME):
        NameNormalizer(100).normalize(f"調布市{character}都市計画")


def test_a_project_is_enrolled_and_renamed_with_a_full_width_space(organization: WebOrganization) -> None:
    organization.projects.enroll("kept-1", "調布市\u3000都市計画", "alice")
    assert organization.projects.get("alice", "kept-1").project.name == "調布市\u3000都市計画"
    renamed = organization.projects.rename("alice", "kept-1", "府中市\u3000都市計画")
    assert renamed.project.name == "府中市\u3000都市計画"
