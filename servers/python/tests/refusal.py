import pytest

from web_organization_server import OrganizationError, OrganizationErrorCode


def refused(code: OrganizationErrorCode) -> pytest.RaisesExc[OrganizationError]:
    """Expect a request refused for a reason."""
    return pytest.raises(OrganizationError, check=lambda error: error.code is code)
