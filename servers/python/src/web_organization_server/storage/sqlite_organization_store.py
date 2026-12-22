"""Organization kept in a SQLite file."""

import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from threading import Lock

from .organization_records import OrganizationRecords
from .organization_store import OrganizationStore
from .sqlite_organization_records import SqliteOrganizationRecords

_SCHEMA: str = """
CREATE TABLE IF NOT EXISTS members (
    account_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS teams (
    team_id TEXT PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS team_memberships (
    team_id TEXT NOT NULL REFERENCES teams (team_id) ON DELETE CASCADE,
    account_id TEXT NOT NULL REFERENCES members (account_id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    PRIMARY KEY (team_id, account_id)
);
CREATE INDEX IF NOT EXISTS team_memberships_account_id ON team_memberships (account_id);
CREATE TABLE IF NOT EXISTS projects (
    project_id TEXT PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS project_memberships (
    project_id TEXT NOT NULL REFERENCES projects (project_id) ON DELETE CASCADE,
    account_id TEXT NOT NULL REFERENCES members (account_id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    PRIMARY KEY (project_id, account_id)
);
CREATE INDEX IF NOT EXISTS project_memberships_account_id ON project_memberships (account_id);
CREATE TABLE IF NOT EXISTS team_project_links (
    team_id TEXT NOT NULL REFERENCES teams (team_id) ON DELETE CASCADE,
    project_id TEXT NOT NULL REFERENCES projects (project_id) ON DELETE CASCADE,
    access TEXT NOT NULL,
    PRIMARY KEY (team_id, project_id)
);
CREATE INDEX IF NOT EXISTS team_project_links_project_id ON team_project_links (project_id);
CREATE TABLE IF NOT EXISTS link_requests (
    team_id TEXT NOT NULL REFERENCES teams (team_id) ON DELETE CASCADE,
    project_id TEXT NOT NULL REFERENCES projects (project_id) ON DELETE CASCADE,
    access TEXT NOT NULL,
    requested_by TEXT NOT NULL,
    is_project_consented INTEGER NOT NULL,
    is_team_consented INTEGER NOT NULL,
    PRIMARY KEY (team_id, project_id)
);
CREATE INDEX IF NOT EXISTS link_requests_project_id ON link_requests (project_id);
"""


class SqliteOrganizationStore(OrganizationStore):
    """Organization kept in a SQLite file.

    Parameters
    ----------
    path : Path | None
        File to open, created when missing, or None to keep everything in memory.
    """

    def __init__(self, path: Path | None) -> None:
        self._lock: Lock = Lock()
        self._connection: sqlite3.Connection = sqlite3.connect(
            ":memory:" if path is None else path, check_same_thread=False, isolation_level=None
        )
        self._connection.execute("PRAGMA journal_mode = WAL")
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.executescript(_SCHEMA)

    @contextmanager
    def transaction(self) -> Generator[OrganizationRecords]:
        """Open a transaction, seeing no change made by another until it ends.

        Everything written is kept when the block ends, and nothing when an error leaves it.

        Yields
        ------
        OrganizationRecords
            Records to read and write within the transaction.
        """
        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                yield SqliteOrganizationRecords(self._connection)
            except BaseException:
                self._connection.execute("ROLLBACK")
                raise
            self._connection.execute("COMMIT")

    def close(self) -> None:
        """Close the file."""
        with self._lock:
            self._connection.close()
