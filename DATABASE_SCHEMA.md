# Database schema version 1

25 meaningful tables; no filler table quota.

```sql

PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, password TEXT NOT NULL, role TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS login_limits(username TEXT PRIMARY KEY, failures INTEGER NOT NULL, blocked_until REAL NOT NULL);
CREATE TABLE IF NOT EXISTS devices(id TEXT PRIMARY KEY, name TEXT NOT NULL, ip TEXT NOT NULL UNIQUE, os TEXT NOT NULL, group_name TEXT NOT NULL, owner TEXT NOT NULL, criticality REAL NOT NULL CHECK(criticality BETWEEN 0 AND 1), status TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, timestamp TEXT NOT NULL, device_id TEXT NOT NULL REFERENCES devices(id), category TEXT NOT NULL, severity INTEGER NOT NULL CHECK(severity BETWEEN 1 AND 5), actor TEXT NOT NULL, attributes TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS event_detection ON events(device_id,category,timestamp);
CREATE TABLE IF NOT EXISTS rules(id TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, threshold INTEGER NOT NULL, window_seconds INTEGER NOT NULL, severity INTEGER NOT NULL, enabled INTEGER NOT NULL, pattern TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS alerts(id TEXT PRIMARY KEY, rule_id TEXT NOT NULL REFERENCES rules(id), device_id TEXT NOT NULL REFERENCES devices(id), first_seen TEXT NOT NULL, last_seen TEXT NOT NULL, hits INTEGER NOT NULL, severity INTEGER NOT NULL, risk TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS alert_dedup ON alerts(rule_id,device_id,last_seen);
CREATE TABLE IF NOT EXISTS alert_events(alert_id TEXT REFERENCES alerts(id), event_id TEXT REFERENCES events(id), PRIMARY KEY(alert_id,event_id));
CREATE TABLE IF NOT EXISTS incidents(id TEXT PRIMARY KEY, title TEXT NOT NULL, status TEXT NOT NULL, severity INTEGER NOT NULL, assignee TEXT REFERENCES users(id), created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS incident_alerts(incident_id TEXT REFERENCES incidents(id), alert_id TEXT REFERENCES alerts(id), PRIMARY KEY(incident_id,alert_id));
CREATE TABLE IF NOT EXISTS timeline(id TEXT PRIMARY KEY, incident_id TEXT NOT NULL REFERENCES incidents(id), author TEXT NOT NULL REFERENCES users(id), timestamp TEXT NOT NULL, kind TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS playbooks(id TEXT PRIMARY KEY, name TEXT NOT NULL, action TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS responses(id TEXT PRIMARY KEY, incident_id TEXT REFERENCES incidents(id), device_id TEXT REFERENCES devices(id), playbook_id TEXT REFERENCES playbooks(id), requested_by TEXT REFERENCES users(id), approved_by TEXT REFERENCES users(id), status TEXT NOT NULL, previous_status TEXT, timestamp TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS policies(id TEXT NOT NULL, version INTEGER NOT NULL, title TEXT NOT NULL, category TEXT NOT NULL, body TEXT NOT NULL, review_date TEXT NOT NULL, PRIMARY KEY(id,version));
CREATE TABLE IF NOT EXISTS acknowledgments(user_id TEXT REFERENCES users(id), policy_id TEXT, version INTEGER, timestamp TEXT NOT NULL, PRIMARY KEY(user_id,policy_id,version), FOREIGN KEY(policy_id,version) REFERENCES policies(id,version));
CREATE TABLE IF NOT EXISTS lessons(id TEXT PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS lesson_progress(user_id TEXT REFERENCES users(id), lesson_id TEXT REFERENCES lessons(id), timestamp TEXT NOT NULL, PRIMARY KEY(user_id,lesson_id));
CREATE TABLE IF NOT EXISTS exercises(id TEXT PRIMARY KEY, title TEXT NOT NULL, prompt TEXT NOT NULL, options TEXT NOT NULL, answer INTEGER NOT NULL, explanation TEXT NOT NULL, difficulty INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS attempts(id TEXT PRIMARY KEY, user_id TEXT REFERENCES users(id), exercise_id TEXT REFERENCES exercises(id), answer INTEGER NOT NULL, score INTEGER NOT NULL, timestamp TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS certificates(id TEXT PRIMARY KEY, user_id TEXT NOT NULL UNIQUE REFERENCES users(id), issued TEXT NOT NULL, eligibility_version TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS knowledge(id TEXT PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ai_jobs(id TEXT PRIMARY KEY, user_id TEXT REFERENCES users(id), agent TEXT NOT NULL, result TEXT NOT NULL, timestamp TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS feedback(id TEXT PRIMARY KEY, user_id TEXT REFERENCES users(id), body TEXT NOT NULL, timestamp TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT, timestamp TEXT NOT NULL, action TEXT NOT NULL, target TEXT NOT NULL, details TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
PRAGMA user_version=1;

```

Foreign keys are enabled, the event-detection index covers device/category/time, and composite keys prevent duplicate evidence and progress. Future versions require a migration runner. No multi-tenant isolation is claimed.
