"""Where the organization is kept."""

from abc import ABC, abstractmethod
from contextlib import AbstractContextManager

from .organization_records import OrganizationRecords


class OrganizationStore(ABC):
    """Where the organization is kept. Transactions are opened from several threads at once."""

    @abstractmethod
    def transaction(self) -> AbstractContextManager[OrganizationRecords]:
        """Open a transaction, seeing no change made by another until it ends.

        Everything written is kept when the block ends, and nothing when an error leaves it.

        Returns
        -------
        AbstractContextManager[OrganizationRecords]
            Records to read and write within the transaction.
        """
