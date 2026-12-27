"""Checking of the names members give."""

from ..organization_error import OrganizationError
from ..organization_error_code import OrganizationErrorCode


class NameNormalizer:
    """Checking of the names members give to themselves, teams and projects.

    Parameters
    ----------
    max_length : int
        Most characters a name may have.

    Raises
    ------
    ValueError
        If ``max_length`` is below 1.
    """

    def __init__(self, max_length: int) -> None:
        if max_length < 1:
            raise ValueError(f"max_length must be at least 1, got {max_length}")
        self._max_length: int = max_length

    def normalize(self, name: str) -> str:
        """Check a name and trim the spaces around it.

        Parameters
        ----------
        name : str
            Name as given.

        Returns
        -------
        str
            The name without the spaces around it.

        Raises
        ------
        OrganizationError
            ``INVALID_NAME`` when it is empty, too long, or holds control characters.
        """
        trimmed: str = name.strip()
        if not trimmed or len(trimmed) > self._max_length or not trimmed.isprintable():
            raise OrganizationError(OrganizationErrorCode.INVALID_NAME)
        return trimmed
