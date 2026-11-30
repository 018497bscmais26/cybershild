# Actual verification results

Generated UTC: 2026-11-30T03:24:14.052453+00:00

103 executable service/mathematics tests passed in 3.734 seconds. Command: `python -m unittest discover -s tests -v`. No failures or skips were reported.

25 native route/role render checks passed, plus three dialogs. These are render checks, not full manual interaction acceptance.

Packaged startup, installer payload verification, real empty-folder extraction through the shared installer routine, and extracted application startup all returned exit code zero. The folder-picker interaction and clean second-machine testing remain pending.

| Synthetic events | Devices | Import seconds | Events/sec | Dashboard query seconds |
|---:|---:|---:|---:|---:|
| 500 | 50 | 0.0177 | 28,184.42 | 0.0019 |
| 10,000 | 500 | 0.2181 | 45,860.26 | 0.0094 |
| 100,000 | 500 | 3.8998 | 25,642.60 | 0.0871 |

All measurements came from this host. CPU, GPU and RAM telemetry were not measured. Dashboard query timing is service time, not rendered interaction latency.

See docs/ACCEPTANCE_REHEARSAL.json for service rehearsal, docs/UNIT_TEST_OUTPUT.txt for full test names, docs/UI_CHECK_RESULTS.json for rendered routes and release/PACKAGING_RESULTS.json for actual packaging commands.

Known limitations and pending acceptance are in KNOWN_LIMITATIONS.md. No scientific ML accuracy, student contributions, manual walkthrough or clean-machine certification has been fabricated.
