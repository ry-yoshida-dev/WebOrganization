"""Answer: capabilities and the roles giving them, for the screens to offer the defined ones."""

from typing import Self

from pydantic import BaseModel

from ..access_model import AccessModel
from ..models import CapabilityScope, OrganizationCapability


class AccessModelAnswer(BaseModel):
    """Answer: capabilities and the roles giving them, for the screens to offer the defined ones."""

    organization_capabilities: list[str]
    team_capabilities: list[str]
    project_capabilities: list[str]
    organization_roles: dict[str, list[str]]
    team_roles: dict[str, list[str]]
    link_accesses: dict[str, list[str]]
    project_roles: dict[str, list[str]]
    default_organization_role: str
    team_creator_role: str
    project_creator_role: str
    owner_link_access: str

    @classmethod
    def from_access_model(cls, model: AccessModel) -> Self:
        """Describe an access model, every capability of the organization included."""
        return cls(
            organization_capabilities=sorted(model.all_organization_capabilities),
            team_capabilities=sorted(OrganizationCapability.of_scope(CapabilityScope.TEAM)),
            project_capabilities=sorted(model.all_project_capabilities),
            organization_roles={role: sorted(given) for role, given in model.organization_roles.items()},
            team_roles={role: sorted(given) for role, given in model.team_roles.items()},
            link_accesses={access: sorted(given) for access, given in model.link_accesses.items()},
            project_roles={role: sorted(given) for role, given in model.project_roles.items()},
            default_organization_role=model.default_organization_role,
            team_creator_role=model.team_creator_role,
            project_creator_role=model.project_creator_role,
            owner_link_access=model.owner_link_access,
        )
