# Architecture decision and domain model

## Decision

Use a native Tk desktop over a Python application service and transactional SQLite. Both Python and Go were present in the prior prototype, but the old Python code was not used by its executable. The inspected Go prototype explicitly lacked authentication, log import, device editing, full certification and versioned policies. A coherent service replaced that prototype in this separate workspace. Existing downloads are unchanged.

The requested React/FastAPI stack would require unavailable package downloads and local sockets. Standard-library implementation makes the teacher baseline executable offline. This exception needs the teacher's review before final grading. No claim of approval is made.

```mermaid
flowchart TD
    Launcher["Windows launcher"] --> Desktop["Tk desktop"]
    Desktop --> Service["Permission-checked application service"]
    Service --> Store["SQLite and audit history"]
    Service --> Math["Detection and deterministic mathematics"]
    Service --> Export["PDF, CSV and JSON exports"]
```

`main.py` starts the UI. `desktop/app.py` owns forms, views and local password education. `backend/service.py` owns authorization and transactions. `backend/intelligence.py` owns pure mathematical functions. `backend/data.py` owns reproducible fictional fixtures. `backend/reporting.py` owns exports. The C# launcher starts only the bundled runtime and the fixed application entrypoint, waits for it to exit and displays errors.

## Domain relationships

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : authenticates
    DEVICES ||--o{ EVENTS : produces
    RULES ||--o{ ALERTS : triggers
    ALERTS ||--o{ ALERT_EVENTS : supports
    EVENTS ||--o{ ALERT_EVENTS : references
    INCIDENTS ||--o{ INCIDENT_ALERTS : contains
    ALERTS ||--o{ INCIDENT_ALERTS : joins
    INCIDENTS ||--o{ TIMELINE : records
    INCIDENTS ||--o{ RESPONSES : approves
    USERS ||--o{ ATTEMPTS : submits
    EXERCISES ||--o{ ATTEMPTS : grades
    USERS ||--o| CERTIFICATES : earns
```

## Detection transaction

The importer validates and normalizes records, starts one outer transaction, and uses per-record savepoints. An invalid record rolls back its own changes. The event ID is unique. An identical replay has no detector side effects; conflicting content with an existing ID is reported. Detection selects prior events by device, category and UTC window, filters an optional literal substring, applies a threshold, links supporting event IDs, and updates a bounded matching alert. New independent time windows create new alerts. No external packets or commands exist.

## Persistence and recovery

SQLite schema version 1 is initialized at startup. Foreign keys, unique IDs and the detection index protect relationships and query performance. There is no upgrade history beyond the initial schema. Backups use SQLite's backup API and remove sessions. Restore checks integrity, version, table inventory, foreign keys and unsupported triggers/views, creates a safety copy and invalidates sessions. Future schema changes require a migration runner rather than changing the initial script in place.

## API choice

The desktop invokes the Python service directly. It exposes no HTTP server or listening port. `API_DOCUMENTATION.md` documents the actual Python contracts. REST endpoints in the master prompt remain pending and must not be claimed as delivered.
