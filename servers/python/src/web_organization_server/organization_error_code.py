"""Reasons a request is refused, as sent to the browser."""

from enum import Enum


class OrganizationErrorCode(Enum):
    """Reason a request is refused; the browser turns it into text."""

    NOT_A_MEMBER = "not_a_member"
    FORBIDDEN = "forbidden"
    JOINING_CLOSED = "joining_closed"
    LINK_SIDE_NOT_ALLOWED = "link_side_not_allowed"
    MEMBER_NOT_FOUND = "member_not_found"
    TEAM_NOT_FOUND = "team_not_found"
    PROJECT_NOT_FOUND = "project_not_found"
    LINK_NOT_FOUND = "link_not_found"
    INVALID_NAME = "invalid_name"
    UNKNOWN_ORGANIZATION_ROLE = "unknown_organization_role"
    UNKNOWN_TEAM_ROLE = "unknown_team_role"
    UNKNOWN_LINK_ACCESS = "unknown_link_access"
    UNKNOWN_PROJECT_ROLE = "unknown_project_role"
    OWNER_TEAM_REQUIRED = "owner_team_required"
    MEMBER_EXISTS = "member_exists"
    PROJECT_EXISTS = "project_exists"
    LAST_ADMINISTRATOR = "last_administrator"
    LAST_TEAM_LEADER = "last_team_leader"
    LAST_PROJECT_MANAGER = "last_project_manager"
    LINK_LIMIT_REACHED = "link_limit_reached"

    @property
    def http_status(self) -> int:
        """HTTP status code the reason is sent with."""
        match self:
            case (
                OrganizationErrorCode.NOT_A_MEMBER
                | OrganizationErrorCode.FORBIDDEN
                | OrganizationErrorCode.JOINING_CLOSED
                | OrganizationErrorCode.LINK_SIDE_NOT_ALLOWED
            ):
                return 403
            case (
                OrganizationErrorCode.MEMBER_NOT_FOUND
                | OrganizationErrorCode.TEAM_NOT_FOUND
                | OrganizationErrorCode.PROJECT_NOT_FOUND
                | OrganizationErrorCode.LINK_NOT_FOUND
            ):
                return 404
            case (
                OrganizationErrorCode.MEMBER_EXISTS
                | OrganizationErrorCode.PROJECT_EXISTS
                | OrganizationErrorCode.LAST_ADMINISTRATOR
                | OrganizationErrorCode.LAST_TEAM_LEADER
                | OrganizationErrorCode.LAST_PROJECT_MANAGER
                | OrganizationErrorCode.LINK_LIMIT_REACHED
            ):
                return 409
            case (
                OrganizationErrorCode.INVALID_NAME
                | OrganizationErrorCode.UNKNOWN_ORGANIZATION_ROLE
                | OrganizationErrorCode.UNKNOWN_TEAM_ROLE
                | OrganizationErrorCode.UNKNOWN_LINK_ACCESS
                | OrganizationErrorCode.UNKNOWN_PROJECT_ROLE
                | OrganizationErrorCode.OWNER_TEAM_REQUIRED
            ):
                return 400
