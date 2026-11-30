# Actual application service contracts

This native release exposes Python methods on `backend.service.Service`. It does not expose REST endpoints. Every protected call accepts an opaque session `token` first. `ValueError` indicates invalid data/missing records, `PermissionError` indicates authentication/authorization failure, and SQLite integrity errors indicate unique/relationship conflicts. The desktop catches these and shows a visible error dialog.

| Method | Inputs | Outcome |
|---|---|---|
| setup | username, password | Initial administrator ID, once only |
| login / logout / user | account credentials or token | Session create/revoke/validate |
| create_user / list_users | username, password, role | Permission-checked accounts |
| save_device / delete_device | device dictionary, editing flag or ID | Validated fictional inventory |
| seed | count 1–500 | Idempotent device/academy/policy/playbook fixtures |
| import_events / import_file | synthetic records or JSON/CSV path | Insert/duplicate/error counts and timing |
| save_rule | ID, name, category, threshold, window_seconds, severity, enabled, pattern | Upsert configurable literal-pattern rule |
| list_records | allowlisted resource, search, limit 1–1000, offset | Authorized paginated rows |
| create_incident | title, nonempty alert_ids, assignee | New evidence-linked case |
| incident / update_incident | ID, optional status/note/assignee | Authorized case and timeline |
| save_playbook | ID, name, isolate/restore | Safe playbook definition |
| request_response / approve_response | case/device/playbook or response ID and rollback | Pending request then fictional action/history |
| save_policy / acknowledge_policy | versioned policy content or ID/version | Persistent policy and acknowledgment |
| training / complete_lesson / attempt / progress | lesson/exercise/answer or own user ID | Private lessons, grades and progress |
| certificate / verify_certificate | own eligible learner or certificate ID | Unique educational certificate |
| assistant / add_knowledge | query, logical agent, optional case / text | Evidence-linked fallback or knowledge chunks |
| overview / analytics / graph / health | token | Actual stored metrics and analyses |
| backup / restore | selected local SQLite path | Guarded copy/recovery with session invalidation |
| feedback | text | Local project feedback |

Event JSON: `id`, timezone-aware ISO `timestamp`, `device_id`, one supported `category`, severity 1–5, `actor`, `attributes` object, and `synthetic:true`. Supported categories are heartbeat, login_success, login_failure, policy_violation, service_failure and configuration_change. IDs are local single-workspace IDs. Tenant IDs from the advanced roadmap are not implemented.

Output exports live in `backend.reporting.export_records(path,title,records)`. Formats follow .pdf/.csv/.json. Read permissions must be checked before obtaining the records; the desktop does this through service calls.
