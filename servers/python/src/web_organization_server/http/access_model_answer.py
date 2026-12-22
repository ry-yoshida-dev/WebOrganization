"""Answer: capabilities, team roles and link accesses, for the screens to offer the defined ones."""

from typing import Self

from pydantic import BaseModel

from ..access_model import AccessModel


class AccessModelAnswer(BaseModel):
    """Answer: capabilities, team roles and link accesses, for the screens to offer the defined ones."""

    capabilities: list[str]
    team_roles: dict[str, list[str]]
    link_accesses: dict[str, list[str]]
    creator_role: str
    owner_link_access: str

    @classmethod
    def of(cls, model: AccessModel) -> Self:
        """Describe an access model, every capability of the organization included."""
        return cls(
            capabilities=sorted(model.all_capabilities),
            team_roles={role: sorted(given) for role, given in model.team_roles.items()},
            link_accesses={access: sorted(given) for access, given in model.link_accesses.items()},
            creator_role=model.creator_role,
            owner_link_access=model.owner_link_access,
        )
