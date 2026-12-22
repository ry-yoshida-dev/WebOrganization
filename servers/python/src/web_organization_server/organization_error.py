"""Error raised when a request is refused."""

from .organization_error_code import OrganizationErrorCode


class OrganizationError(Exception):
    """A refused request.

    Parameters
    ----------
    code : OrganizationErrorCode
        Reason sent to the browser.
    """

    def __init__(self, code: OrganizationErrorCode) -> None:
        super().__init__(code.value)
        self.code: OrganizationErrorCode = code
