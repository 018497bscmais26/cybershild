# Honest release scope and remaining work

This is the offline core edition, not the full V3 completion milestone. All ten teacher-required functional areas have integrated implementations and service tests. Not every detail in the larger master prompt is complete.

## Environment blockers

- This session can write to `D:\cyber shild`, but cannot create the requested sibling `D:\CyberShield_AI_V3` without unavailable filesystem approval.
- External DNS/network access is blocked. Installing PyInstaller, pytest, ReportLab and scikit-learn failed. The application therefore uses included Python, Tk and SQLite.
- `ollama list` failed with a local socket permission error. No local model availability was verified, and no models were downloaded.
- VS Code's command-line launch failed with an EPERM working-directory error. An existing VS Code window was present, but this project was not opened through that command.
- Library download of the prior prototype failed at DNS resolution. The existing extracted prototype was subsequently inspected read-only in Downloads. Its files remain unchanged.

## Pending master-prompt features

- React/TypeScript frontend, FastAPI HTTP endpoints, WebSockets/SSE and streaming UI.
- Full 80-module inventory, 60–80 screens, 100 rules, 50 scenarios, 100 independent exercises and 400 tests. These are planning targets, not accomplished counts.
- Isolation Forest, K-means, DBSCAN, held-out scientific model training/evaluation and persistent machine learning models.
- LLM/Ollama generation, streaming/cancellation, embeddings, timeout orchestration, model routing and resource-budgeted autonomous agents. Ten available labels currently share one deterministic retrieval implementation.
- Automatic cross-rule event correlation and incident clustering. Current correlation is explicit analyst-selected alert association and evidence joins, plus time-window grouping within a rule/device.
- Multiple workspaces with proven tenant isolation. Separate database folders are supported for isolated launches, but there is no multi-tenant application contract.
- Comprehensive compliance checklists, risk register UI, policy version/acknowledgment history UI and dedicated report catalogue. Record exports and version persistence work.
- User editing/deactivation UI, evidence-file uploads and investigator reassignment UI. Reassignment exists in the service. Notes and linked synthetic events provide current evidence.
- Real-time feeds, background import progress/cancellation, resource telemetry and persistent jobs. Imports run synchronously, and views refresh on action/navigation.
- Full accessibility audit, light theme, reduced motion preferences, advanced chart filters/heatmaps and keyboard-only acceptance. Native controls provide basic keyboard navigation.
- Password lab exercise-result tracking beyond the academy assessment, 100 distinct training scenarios and authored course management.
- Signed installer, shortcuts, registry uninstall integration, clean second-machine installation testing and folder-picker acceptance. Embedded payload verification, actual empty-folder extraction using the shared installer routine and extracted application startup are tested on this machine.
- 15–20 page final academic report, 20–25 slide PPTX, demonstration video and genuine seven-day individual contribution evidence remain submission work. A report draft, slide outline, demo plan, task allocations and actual test evidence are included instead. No student work or seven-day history has been fabricated.

## Operational limits

- Local authorization protects normal service calls and UI use. A person with direct database/source access can modify local records. SQLite is not encrypted, and audit records are not tamper-evident.
- Training certificates use the latest answers to ten distinct exercise variants, rather than a timed, randomized or proctored examination. Educational eligibility is explicit and reproducible.
- Forty exercise entries represent ten instructional message signals at four labelled levels. They are not forty independent real-world examples.
- Imports should be chronological. Late out-of-order events can miss a previously evaluated window; no replay/rebuild engine is included.
- Alert IDs persist per database but are randomly generated on first detection, not content hashes shared across clean databases.
- PDF exports use a small standard PDF writer with Helvetica and pagination. Unicode beyond Windows-1252 uses replacement glyphs. Final visual PDF acceptance is pending because no PDF renderer is installed here.
- Device/event fields are validated structurally, but the application cannot prove imported text is fictional. Users must supply synthetic content only.
- Native view render checks are not full end-to-end button acceptance, clean-machine certification or a security audit. Benchmark durations are from this host only.

## Next checkpoint

Keep the core working. Complete interactive role-by-role acceptance and installer extraction in an isolated folder. Fix layout at 950px and high DPI. Then add chronological ingestion recovery and remaining policy/user management controls. When network restrictions permit, implement the optional preferred web stack and model integration behind the existing service contract, and rerun regression tests. Finish the academic report/deck after final acceptance.
