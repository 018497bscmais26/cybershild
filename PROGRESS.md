# Development checkpoint — 2026-11-30

The offline core edition exists in D:\cyber shild. It uses Python standard library, Tk, SQLite and small C# launcher/installer programs. The initial workspace was empty. The prior Downloads prototype is preserved.

Implemented: six-role authentication, inventory, ingestion, configurable window/pattern detection, deduplication, assigned incidents and state machine, safe approved response/rollback, versioned policies, local password lab, recognition assessment variants, certificates, audit, actual-data charts, selected mathematics, graph analysis, offline knowledge retrieval, reports, feedback, health and recovery.

Verified: 103 service/mathematics tests passed. Twenty views and five additional role shells rendered. Investigation, exercise and registration dialogs rendered. Packaged Tk startup and installer embedded-payload checks exited zero. Benchmarks imported 500, 10,000 and 100,000 synthetic events with measured results under docs.

Current deliverables: portable runtime/application, setup extractor, source, dataset, test output, benchmark results, run guide, requirements traceability and proposed team allocations. Academic report/deck/video remain incomplete and clearly labelled.

Last successful commands:

```powershell
python -m unittest discover -s tests -v
python scripts/ui_check.py
python scripts/benchmark.py
python scripts/build_windows.py
```

Blocked commands: pip package downloads (DNS), ollama list (socket permissions), code workspace launch (EPERM), CIM memory inventory (permissions), remote prior ZIP materialization (DNS).

Next: complete interactive acceptance and empty-folder installer extraction, address narrow-window/high-DPI layout, then finish policy/account administration and event-time rebuild. Add the preferred web stack/LLM only when dependencies and connection are available. Continue from this checkpoint rather than recreating the application. KNOWN_LIMITATIONS.md is the authoritative backlog and risk disclosure.
