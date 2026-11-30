# Traceability and acceptance status

Status distinguishes executable service verification from full manual acceptance. The ten baseline functional areas are integrated. Larger master-prompt details remain listed in KNOWN_LIMITATIONS.md.

| ID | Feature | Implementation | Evidence | Remaining acceptance |
|---|---|---|---|---|
| P0.1 | Synthetic device inventory | service.save_device/delete_device; desktop.devices | count, edit, unique ID/IP, persistence, permissions and evidence protection tests | UI click-by-click acceptance, ownership/detail polish |
| P0.2 | Log ingestion/normalization | normalize/import_events/import_file | 500-event test, malformed record, JSON/CSV, duplicate and timezone tests | UI progress, cancellation, out-of-order rebuild |
| P0.3 | Configurable rules | save_rule/_detect; desktop.rules | threshold, disabled, benign, literal pattern and evidence tests | Dedicated rule-testing form |
| P0.4 | Alert deduplication | alerts + alert_events | replay idempotence, distinct window tests | Dedicated merge history UI and late event behavior |
| P0.5 | Incident cases | create_incident/incident/update_incident | lifecycle, invalid state, notes, duplicate case and assignment tests | Reassignment UI, file attachments |
| P0.6 | Simulated responses | request_response/approve_response | approval, evidence scope, replay rejection, rollback tests | Custom playbook editing UI and separate two-person approval policy |
| P0.7 | Policy library | save_policy/acknowledge_policy | version persistence and idempotent acknowledgment tests | Historical version and compliance checklist UI |
| P0.8 | Password education | desktop.password_lab; academy lesson | Local-only UI implementation, screen rendering | Dedicated automated lab interaction/learning-result checks |
| P0.9 | Phishing recognition | data.exercises; service.attempt | server-only keys, answer feedback, invalid answer and privacy tests | Forty fixture variants use ten underlying message signals |
| P0.10 | Certificates/audit/analytics | progress/certificate/overview/audit | eligibility, uniqueness, repeated-answer protection, private progress and audit tests | Aggregate learner analytics and manual learner walkthrough |
| P1 | Explainable risk/statistics/graphs | intelligence.py; analytics/graph | mathematics unit tests and route renders | Independent scientific validation |
| P1 | Retrieval and logical agents | retrieve/assistant | citations, insufficient evidence and case ID tests | Ollama, embeddings, lifecycle orchestration |
| Release | Windows packaging | build_windows.py; Launcher.cs; Setup.cs | Packaged Tk smoke exit 0, installer payload verification exit 0 | Empty-folder extraction and second clean-machine test |
| Submission | Team and academic evidence | documentation and ownership manifest | Actual test logs, benchmark JSON, source paths | Human contributions, final 15–20 page report, PPTX and video |
