# CyberShield AI V3 — offline core edition

A working native Windows educational simulator built for Abdullah, Faisal, Syed Saleh and Talha. All security entities and response actions are fictional. This release implements the ten Project 13 areas and selected deterministic V3 intelligence. It is **not the complete 80-module enterprise roadmap**.

Open `release/CyberShield_Portable/CyberShield.exe`, or extract `release/CyberShield_Portable.zip` and open the executable inside it. Keep its `runtime` and `app` folders together. `release/CyberShield_Setup.exe` installs the same payload into an empty folder.

See [START_HERE.md](START_HERE.md) for the complete walkthrough and [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) for acceptance gaps. Source development uses `python main.py`. Run `python -m unittest discover -s tests -v` for the automated suite.

## Included

- Secure initial administrator setup, salted PBKDF2 account hashes, expiring sessions, failed-login throttling, six roles and service-level permissions.
- SQLite persistence, indexed event storage, schema version 1, backup, integrity checks and guarded restore.
- Fictional device inventory with documentation-only IP ranges, search, editing and protected deletion.
- JSON/CSV synthetic event ingestion, UTC normalization, row errors, conflict detection and idempotent replay.
- Configurable category, literal pattern, threshold and time-window rules, evidence-linked alerts and bounded deduplication.
- Assigned incident workspaces, notes, evidence, controlled lifecycle and reopening.
- Safe playbooks, explicit approval, fictional device isolation/restoration and rollback history.
- Versioned policies and acknowledgments.
- Local password education, 40 exercise variants, four lessons, recorded attempts and eligible educational certificates.
- Actual-data charts, graph traversal and centrality, z-score/IQR/EWMA analysis, risk factor contributions and evidence-linked offline retrieval.
- PDF, JSON and CSV record exports, feedback and system health.

The project deliberately uses the Python standard library rather than incompatible Python and Go backends. No downloaded Python packages are required. The packaged runtime removes the need to install Python, Node, Go or Ollama separately. Windows .NET Framework is needed for the launcher/installer.

## Evidence

`docs/UNIT_TEST_OUTPUT.txt`, `docs/UI_CHECK_RESULTS.json`, `docs/PERFORMANCE_RESULTS.json`, and `release/PACKAGING_RESULTS.json` record actual checks. Automated view rendering is distinct from full human interaction acceptance. The installer payload was checked, but installation on a second clean machine remains pending.
