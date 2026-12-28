"""Checking of the names members give."""

import unicodedata
from typing import Final

from ..organization_error import OrganizationError
from ..organization_error_code import OrganizationErrorCode

# Control characters, surrogates, and line and paragraph separators. `str.isprintable` would refuse every space
# but the ASCII one too, such as the full-width space of Japanese input.
REFUSED_CATEGORIES: Final[frozenset[str]] = frozenset({"Cc", "Cs", "Zl", "Zp"})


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
            ``INVALID_NAME`` when it is empty, too long, or holds control characters, line or paragraph separators, or
            surrogates.
        """
        trimmed: str = name.strip()
        if not trimmed or len(trimmed) > self._max_length or self._holds_refused_character(trimmed):
            raise OrganizationError(OrganizationErrorCode.INVALID_NAME)
        return trimmed

    @staticmethod
    def _holds_refused_character(name: str) -> bool:
        return any(unicodedata.category(character) in REFUSED_CATEGORIES for character in name)
