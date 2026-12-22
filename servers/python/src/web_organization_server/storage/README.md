# storage

## Overview

Where the organization is kept. The abstract store can be implemented for another database; it only keeps data,
and the services check every rule within one of its transactions.

## Components

| Component | Responsibility |
|-----------|----------------|
| [organization_records.py](organization_records.py) | Reading and writing the organization within one transaction |
| [organization_store.py](organization_store.py) | Where the organization is kept, opening transactions |
| [sqlite_organization_records.py](sqlite_organization_records.py) | Reading and writing in SQLite |
| [sqlite_organization_store.py](sqlite_organization_store.py) | Organization kept in a SQLite file |
