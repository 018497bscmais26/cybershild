"""Transactional SQLite application service shared by desktop, API and tests."""
import csv
import hashlib
import hmac
import io
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import secrets
import sqlite3
import threading
import time
from datetime import datetime, timezone, timedelta

from . import data
from .intelligence import risk_score, analyze, graph_analysis, retrieve


def now():
    return datetime.now(timezone.utc).isoformat()


def uid(prefix):
    return prefix + '-' + secrets.token_hex(8)


def require_text(value, name, maximum=500):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f'{name}: nonempty text, maximum {maximum} characters')
    return value.strip()


def bounded(value, minimum, maximum, name):
    if isinstance(value, bool):
        raise ValueError(f'{name}: invalid number')
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f'{name}: invalid number') from None
    if not math.isfinite(result) or not minimum <= result <= maximum:
        raise ValueError(f'{name}: expected {minimum}–{maximum}')
    return result


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + ':' + hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 240000).hex()


def password_matches(password, stored):
    return hmac.compare_digest(password_hash(password, stored.split(':')[0]), stored)


SCHEMA = '''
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
'''


class Service:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        version = self.db.execute('PRAGMA user_version').fetchone()[0]
        if version not in (0, 1, 2):
            self.db.close()
            raise ValueError('This database requires a newer CyberShield version')
        self.db.execute('PRAGMA busy_timeout=5000')
        self.db.executescript(SCHEMA)
        if version == 0:
            self.db.execute('PRAGMA user_version=1')
        self.db.commit()
        self.started = time.monotonic()

    def rows(self, sql, args=()):
        return [dict(r) for r in self.db.execute(sql, args)]

    def one(self, sql, args=()):
        row = self.db.execute(sql, args).fetchone()
        if row is None:
            raise ValueError('Record not found')
        return dict(row)

    def audit(self, user, action, target='', details=''):
        self.db.execute('INSERT INTO audit(user_id,timestamp,action,target,details) VALUES (?,?,?,?,?)', (user['id'] if user else None, now(), action, str(target), str(details)[:2000]))

    def setup_needed(self):
        return self.db.execute('SELECT COUNT(*) FROM users').fetchone()[0] == 0

    def setup(self, username, password):
        with self.lock, self.db:
            if not self.setup_needed():
                raise PermissionError('Administrator already configured')
            return self._create_user(username, password, 'Administrator')

    def _create_user(self, username, password, role):
        require_text(username, 'Username', 60)
        if not re.fullmatch(r'[A-Za-z0-9_.-]{3,60}', username):
            raise ValueError('Username must be 3–60 letters, digits, dots, underscores or hyphens')
        require_text(password, 'Password', 256)
        if len(password) < 12:
            raise ValueError('Use at least 12 characters')
        if role not in data.ROLES:
            raise ValueError('Invalid role')
        user_id = uid('USR')
        self.db.execute('INSERT INTO users(id,username,password,role) VALUES (?,?,?,?)', (user_id, username, password_hash(password), role))
        return user_id

    def login(self, username, password):
        with self.lock, self.db:
            key = str(username)[:60]
            limits = self.rows('SELECT * FROM login_limits WHERE username=?', (key,))
            if limits and limits[0]['blocked_until'] > time.time():
                raise PermissionError('Too many attempts. Try again in five minutes')
            users = self.rows('SELECT * FROM users WHERE username=? AND active=1', (key,))
            stored = users[0]['password'] if users else password_hash('not-an-account')
            if not password_matches(str(password)[:256], stored) or not users:
                failures = (limits[0]['failures'] if limits else 0) + 1
                self.db.execute('INSERT OR REPLACE INTO login_limits VALUES (?,?,?)', (key, failures, time.time()+300 if failures >= 5 else 0))
                self.db.commit()  # persist failed attempts even though the caller receives an exception
                raise PermissionError('Invalid credentials')
            self.db.execute('DELETE FROM login_limits WHERE username=?', (key,))
            token = secrets.token_urlsafe(32)
            self.db.execute('INSERT INTO sessions VALUES (?,?,?)', (hashlib.sha256(token.encode()).hexdigest(), users[0]['id'], time.time()+8*3600))
            self.audit(users[0], 'login')
            return token

    def user(self, token, allowed=None):
        user = self.rows('SELECT u.id,u.username,u.role FROM users u JOIN sessions s ON s.user_id=u.id WHERE s.token=? AND s.expires>? AND u.active=1', (hashlib.sha256(str(token).encode()).hexdigest(), time.time()))
        if not user:
            raise PermissionError('Login required or session expired')
        user = user[0]
        if allowed is not None and user['role'] != 'Administrator' and user['role'] not in allowed:
            raise PermissionError('Your role does not permit this action')
        return user

    def logout(self, token):
        with self.lock, self.db:
            user = self.user(token)
            self.db.execute('DELETE FROM sessions WHERE token=?', (hashlib.sha256(token.encode()).hexdigest(),))
            self.audit(user, 'logout')

    def create_user(self, token, username, password, role):
        with self.lock, self.db:
            user = self.user(token, [])
            user_id = self._create_user(username, password, role)
            self.audit(user, 'create user', user_id)
            return user_id

    def list_users(self, token):
        self.user(token, ['Security analyst', 'Incident responder'])
        return self.rows('SELECT id,username,role,active FROM users ORDER BY username')

    def list_records(self, token, resource, search='', limit=200, offset=0):
        permissions = {'devices': ['Security analyst', 'Incident responder', 'Auditor'], 'events': ['Security analyst', 'Incident responder', 'Auditor'], 'rules': ['Security analyst', 'Auditor'], 'alerts': ['Security analyst', 'Incident responder', 'Auditor'], 'incidents': ['Security analyst', 'Incident responder', 'Auditor'], 'playbooks': ['Security analyst', 'Incident responder', 'Auditor'], 'responses': ['Security analyst', 'Incident responder', 'Auditor'], 'policies': list(data.ROLES), 'audit': ['Auditor'], 'knowledge': list(data.ROLES), 'ai_jobs': ['Security analyst', 'Auditor'], 'feedback': []}
        if resource not in permissions:
            raise ValueError('Unknown resource')
        user = self.user(token, permissions[resource])
        limit = int(bounded(limit, 1, 1000, 'Limit'))
        offset = int(bounded(offset, 0, 10000000, 'Offset'))
        query = f'SELECT * FROM {resource}'  # resource is checked against fixed allowlist above
        clauses, args = [], []
        if resource == 'incidents' and user['role'] in ('Security analyst', 'Incident responder'):
            clauses.append('assignee=?')
            args.append(user['id'])
        if resource == 'policies':
            clauses.append('version=(SELECT MAX(p.version) FROM policies p WHERE p.id=policies.id)')
        if search:
            columns = [r[1] for r in self.db.execute(f'PRAGMA table_info({resource})')]
            clauses.append('('+' OR '.join(f'CAST({c} AS TEXT) LIKE ?' for c in columns)+')')
            args.extend(['%'+str(search)[:200]+'%'] * len(columns))
        query += (' WHERE '+' AND '.join(clauses)) if clauses else ''
        if resource in ('events', 'audit', 'ai_jobs', 'responses'):
            query += ' ORDER BY timestamp DESC'
        query += ' LIMIT ? OFFSET ?'
        return self.rows(query, (*args, limit, offset))

    def save_device(self, token, device, editing=False):
        with self.lock, self.db:
            user = self.user(token, ['Security analyst'])
            identifier = require_text(device.get('id'), 'Device ID', 60)
            if not re.fullmatch(r'SIM-[A-Za-z0-9_-]+', identifier):
                raise ValueError('Fictional IDs must begin SIM-')
            ip = str(ipaddress.ip_address(device.get('ip', '')))
            if not any(ipaddress.ip_address(ip) in ipaddress.ip_network(net) for net in ('192.0.2.0/24', '198.51.100.0/24', '203.0.113.0/24')):
                raise ValueError('Use documentation-only fictional IPv4 addresses')
            status = device.get('status', 'active')
            if status not in ('active', 'isolated', 'offline'):
                raise ValueError('Invalid device status')
            operating_system = device.get('os', 'Windows')
            if operating_system not in ('Windows', 'Linux', 'macOS', 'Other'):
                raise ValueError('Invalid OS')
            values = (require_text(device.get('name'), 'Name', 120), ip, operating_system, require_text(device.get('group', device.get('group_name')), 'Group', 80), require_text(device.get('owner'), 'Owner', 100), bounded(device.get('criticality'), 0, 1, 'Criticality'), status)
            if editing:
                self.one('SELECT id FROM devices WHERE id=?', (identifier,))
                self.db.execute('UPDATE devices SET name=?,ip=?,os=?,group_name=?,owner=?,criticality=?,status=? WHERE id=?', (*values, identifier))
            else:
                self.db.execute('INSERT INTO devices VALUES (?,?,?,?,?,?,?,?)', (identifier, *values))
            self.audit(user, 'edit device' if editing else 'create device', identifier)
            return identifier

    def delete_device(self, token, identifier):
        with self.lock, self.db:
            user = self.user(token, ['Security analyst'])
            self.one('SELECT id FROM devices WHERE id=?', (identifier,))
            self.db.execute('DELETE FROM devices WHERE id=?', (identifier,))
            self.audit(user, 'delete device', identifier)

    def seed(self, token, count=50):
        self.user(token, [])
        with self.lock, self.db:
            for device in data.devices(count):
                if not self.rows('SELECT id FROM devices WHERE id=?', (device['id'],)):
                    self.save_device(token, device)
            if not self.rows('SELECT id FROM rules'):
                self.save_rule(token, dict(id='RULE-LOGIN', name='Repeated fictional login failures', category='login_failure', threshold=5, window_seconds=300, severity=4, enabled=True, pattern=''))
                self.save_rule(token, dict(id='RULE-POLICY', name='Fictional policy violation', category='policy_violation', threshold=1, window_seconds=300, severity=3, enabled=True, pattern=''))
            self.db.executemany('INSERT OR IGNORE INTO playbooks VALUES (?,?,?)', [('PB-ISOLATE', 'Isolate fictional device', 'isolate'), ('PB-RESTORE', 'Restore fictional device', 'restore')])
            for i, (title, body) in enumerate(data.LESSONS):
                self.db.execute('INSERT OR IGNORE INTO lessons VALUES (?,?,?)', (f'LESSON-{i+1}', title, body))
                self.db.execute('INSERT OR IGNORE INTO knowledge VALUES (?,?,?)', (f'DOC-{i+1}', title, body))
            for exercise in data.exercises():
                self.db.execute('INSERT OR IGNORE INTO exercises VALUES (?,?,?,?,?,?,?)', (exercise['id'], exercise['title'], exercise['prompt'], json.dumps(exercise['options']), exercise['answer'], exercise['explanation'], exercise['difficulty']))
            self.db.execute('INSERT OR IGNORE INTO policies VALUES (?,?,?,?,?,?)', ('POL-001', 1, 'Fictional credential handling', 'Education', 'Never enter real credentials. Independently verify suspicious messages. Simulated actions modify only fictional records.', '2027-01-01'))
            self.audit(self.user(token), 'seed fictional environment', count)
        return dict(devices=count, exercises=40)

    def save_rule(self, token, rule):
        with self.lock, self.db:
            user = self.user(token, ['Security analyst'])
            category = rule.get('category')
            if category not in data.CATEGORIES:
                raise ValueError('Invalid event category')
            identifier = require_text(rule.get('id'), 'Rule ID', 60)
            pattern = str(rule.get('pattern', ''))[:200]
            self.db.execute('INSERT INTO rules VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,category=excluded.category,threshold=excluded.threshold,window_seconds=excluded.window_seconds,severity=excluded.severity,enabled=excluded.enabled,pattern=excluded.pattern', (identifier, require_text(rule.get('name'), 'Name', 150), category, int(bounded(rule.get('threshold'), 1, 100000, 'Threshold')), int(bounded(rule.get('window_seconds'), 1, 86400, 'Window')), int(bounded(rule.get('severity'), 1, 5, 'Severity')), int(bool(rule.get('enabled', True))), pattern))
            self.audit(user, 'save detection rule', identifier)
            return identifier

    def normalize(self, event):
        if not isinstance(event, dict) or event.get('synthetic') not in (True, 'true', 'True', '1'):
            raise ValueError('Each event must declare synthetic=true')
        timestamp = datetime.fromisoformat(str(event.get('timestamp', '')).replace('Z', '+00:00'))
        if timestamp.tzinfo is None:
            raise ValueError('Timestamp must include a timezone')
        category = event.get('category')
        if category not in data.CATEGORIES:
            raise ValueError('Unknown category')
        attributes = event.get('attributes', {})
        if isinstance(attributes, str):
            attributes = json.loads(attributes)
        if not isinstance(attributes, dict) or len(json.dumps(attributes)) > 10000:
            raise ValueError('Attributes must be a small JSON object')
        return (require_text(event.get('id'), 'Event ID', 100), timestamp.astimezone(timezone.utc).isoformat(), require_text(event.get('device_id'), 'Device ID', 60), category, int(bounded(event.get('severity'), 1, 5, 'Severity')), require_text(event.get('actor', 'fictional-user'), 'Actor', 100), json.dumps(attributes, sort_keys=True))

    def import_events(self, token, events):
        user = self.user(token, ['Security analyst'])
        inserted, duplicate, errors = 0, 0, []
        began = time.monotonic()
        with self.lock, self.db:
            if not self.db.in_transaction:
                self.db.execute('BEGIN')
            enabled = self.rows('SELECT * FROM rules WHERE enabled=1')
            for index, event in enumerate(events):
                if index >= 100000:
                    raise ValueError('Maximum 100,000 records per import')
                try:
                    normalized = self.normalize(event)
                    self.db.execute('SAVEPOINT event_record')
                    cursor = self.db.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING', normalized)
                    if cursor.rowcount:
                        self._detect(normalized, enabled)
                        inserted += 1
                    else:
                        existing = self.one('SELECT * FROM events WHERE id=?', (normalized[0],))
                        if tuple(existing.values()) != normalized:
                            raise ValueError('Event ID conflicts with different content')
                        duplicate += 1
                    self.db.execute('RELEASE event_record')
                except (ValueError, TypeError, sqlite3.IntegrityError, KeyError) as exc:
                    if self.db.in_transaction:
                        try:
                            self.db.execute('ROLLBACK TO event_record')
                            self.db.execute('RELEASE event_record')
                        except sqlite3.OperationalError:
                            pass
                    if len(errors) < 1000:
                        errors.append(dict(row=index+1, error=str(exc)))
            self.audit(user, 'import synthetic events', inserted, f'{duplicate} duplicates; {len(errors)} recorded errors')
        elapsed = time.monotonic()-began
        return dict(inserted=inserted, duplicates=duplicate, errors=errors, duration_seconds=round(elapsed, 4), events_per_second=round(inserted/elapsed, 2) if elapsed else 0)

    def import_file(self, token, path):
        if Path(path).stat().st_size > 100*1024*1024:
            raise ValueError('Import file exceeds 100 MiB')
        with open(path, encoding='utf-8-sig', newline='') as handle:
            if Path(path).suffix.lower() == '.csv':
                records = list(csv.DictReader(handle))
            else:
                records = json.load(handle)
        if not isinstance(records, list):
            raise ValueError('JSON import must be an array')
        return self.import_events(token, records)

    def _detect(self, event, rules):
        event_id, timestamp, device_id, category, _, actor, attributes = event
        for rule in rules:
            if category != rule['category'] or rule['pattern'].lower() not in (actor+' '+attributes).lower():
                continue
            lower = (datetime.fromisoformat(timestamp)-timedelta(seconds=rule['window_seconds'])).isoformat()
            candidates = self.rows('SELECT id,actor,attributes FROM events WHERE device_id=? AND category=? AND timestamp BETWEEN ? AND ?', (device_id, category, lower, timestamp))
            evidence = [e['id'] for e in candidates if rule['pattern'].lower() in (e['actor']+' '+e['attributes']).lower()]
            if len(evidence) < rule['threshold']:
                continue
            # Event-time bounded grouping: later independent activity starts a new alert.
            existing = self.rows('SELECT * FROM alerts WHERE rule_id=? AND device_id=? AND last_seen BETWEEN ? AND ? ORDER BY last_seen DESC LIMIT 1', (rule['id'], device_id, lower, timestamp))
            alert_id = existing[0]['id'] if existing else uid('ALT')
            asset = self.one('SELECT criticality FROM devices WHERE id=?', (device_id,))['criticality']
            risk = risk_score(severity=rule['severity']/5, confidence=.9, asset=asset, frequency=min(1, len(evidence)/max(1, rule['threshold']*2)), impact=rule['severity']/5)
            if not existing:
                self.db.execute('INSERT INTO alerts VALUES (?,?,?,?,?,?,?,?)', (alert_id, rule['id'], device_id, timestamp, timestamp, 0, rule['severity'], json.dumps(risk)))
            self.db.executemany('INSERT OR IGNORE INTO alert_events VALUES (?,?)', [(alert_id, e) for e in evidence])
            self.db.execute('UPDATE alerts SET last_seen=?,hits=(SELECT COUNT(*) FROM alert_events WHERE alert_id=?),risk=? WHERE id=?', (timestamp, alert_id, json.dumps(risk), alert_id))

    def create_incident(self, token, title, alert_ids, assignee):
        with self.lock, self.db:
            user = self.user(token, ['Security analyst', 'Incident responder'])
            if not isinstance(alert_ids, list) or not alert_ids:
                raise ValueError('Select at least one supporting alert')
            owner = self.one('SELECT * FROM users WHERE id=? AND active=1', (assignee,))
            if owner['role'] not in ('Administrator', 'Security analyst', 'Incident responder'):
                raise ValueError('Assignee must be an analyst, responder or administrator')
            if user['role'] != 'Administrator' and assignee != user['id']:
                raise PermissionError('Analysts may create only self-assigned cases')
            alerts = [self.one('SELECT * FROM alerts WHERE id=?', (identifier,)) for identifier in set(alert_ids)]
            for alert in alerts:
                if self.rows("SELECT i.id FROM incidents i JOIN incident_alerts a ON i.id=a.incident_id WHERE a.alert_id=? AND i.status!='Closed'", (alert['id'],)):
                    raise ValueError('An open incident already contains this alert')
            identifier = uid('INC')
            self.db.execute('INSERT INTO incidents VALUES (?,?,?,?,?,?)', (identifier, require_text(title, 'Title', 200), 'New', max(a['severity'] for a in alerts), assignee, now()))
            self.db.executemany('INSERT INTO incident_alerts VALUES (?,?)', [(identifier, a['id']) for a in alerts])
            self._timeline(user, identifier, 'created', 'Case created with supporting alert evidence')
            return identifier

    def incident(self, token, identifier):
        user = self.user(token, ['Security analyst', 'Incident responder', 'Auditor'])
        incident = self.one('SELECT * FROM incidents WHERE id=?', (identifier,))
        if user['role'] in ('Security analyst', 'Incident responder') and incident['assignee'] != user['id']:
            raise PermissionError('Only assigned incidents are accessible')
        incident['alerts'] = self.rows('SELECT a.* FROM alerts a JOIN incident_alerts ia ON ia.alert_id=a.id WHERE ia.incident_id=?', (identifier,))
        incident['events'] = self.rows('SELECT DISTINCT e.* FROM events e JOIN alert_events ae ON ae.event_id=e.id JOIN incident_alerts ia ON ia.alert_id=ae.alert_id WHERE ia.incident_id=? ORDER BY e.timestamp', (identifier,))
        incident['timeline'] = self.rows('SELECT * FROM timeline WHERE incident_id=? ORDER BY timestamp', (identifier,))
        return incident

    def _timeline(self, user, incident_id, kind, body):
        self.db.execute('INSERT INTO timeline VALUES (?,?,?,?,?,?)', (uid('TL'), incident_id, user['id'], now(), kind, body))
        self.audit(user, 'incident '+kind, incident_id, body)

    def update_incident(self, token, identifier, status=None, note=None, assignee=None):
        with self.lock, self.db:
            user = self.user(token, ['Security analyst', 'Incident responder'])
            incident = self.incident(token, identifier)
            transitions = {'New': ['Assigned'], 'Assigned': ['Investigating'], 'Investigating': ['Resolved'], 'Resolved': ['Closed', 'Investigating'], 'Closed': ['Investigating']}
            if assignee:
                if user['role'] != 'Administrator':
                    raise PermissionError('Administrator must reassign incidents')
                owner = self.one('SELECT role FROM users WHERE id=? AND active=1', (assignee,))
                if owner['role'] not in ('Administrator', 'Security analyst', 'Incident responder'):
                    raise ValueError('Invalid assignee role')
                self.db.execute('UPDATE incidents SET assignee=? WHERE id=?', (assignee, identifier))
                self._timeline(user, identifier, 'assignment', assignee)
            if status is not None:
                if status not in transitions[incident['status']]:
                    raise ValueError('Invalid incident transition')
                self.db.execute('UPDATE incidents SET status=? WHERE id=?', (status, identifier))
                self._timeline(user, identifier, 'status', incident['status']+' → '+status)
            if note is not None:
                self._timeline(user, identifier, 'note', require_text(note, 'Note', 10000))
            return self.incident(token, identifier)

    def save_playbook(self, token, identifier, name, action):
        with self.lock, self.db:
            user = self.user(token, ['Incident responder'])
            if action not in ('isolate', 'restore'):
                raise ValueError('Only fictional isolate and restore actions are supported')
            self.db.execute('INSERT INTO playbooks VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,action=excluded.action', (require_text(identifier, 'ID', 60), require_text(name, 'Name', 150), action))
            self.audit(user, 'save playbook', identifier)

    def request_response(self, token, incident_id, device_id, playbook_id):
        with self.lock, self.db:
            user = self.user(token, ['Security analyst', 'Incident responder'])
            incident = self.incident(token, incident_id)
            if incident['status'] in ('Resolved', 'Closed'):
                raise ValueError('Reopen the case before requesting a response')
            if device_id not in {e['device_id'] for e in incident['events']}:
                raise ValueError('Device is not supported by incident evidence')
            self.one('SELECT * FROM playbooks WHERE id=?', (playbook_id,))
            identifier = uid('RSP')
            self.db.execute('INSERT INTO responses VALUES (?,?,?,?,?,?,?,?,?)', (identifier, incident_id, device_id, playbook_id, user['id'], None, 'Pending approval', None, now()))
            self._timeline(user, incident_id, 'response requested', identifier)
            return identifier

    def approve_response(self, token, identifier, rollback=False):
        with self.lock, self.db:
            user = self.user(token, ['Incident responder'])
            response = self.one('SELECT * FROM responses WHERE id=?', (identifier,))
            self.incident(token, response['incident_id'])
            device = self.one('SELECT * FROM devices WHERE id=?', (response['device_id'],))
            if rollback:
                if response['status'] != 'Executed':
                    raise ValueError('Only an executed response can be rolled back')
                newer = self.rows("SELECT id FROM responses WHERE device_id=? AND timestamp>? AND status='Executed'", (response['device_id'], response['timestamp']))
                if newer:
                    raise ValueError('Roll back the most recent executed response first')
                target, state = response['previous_status'], 'Rolled back'
            else:
                if response['status'] != 'Pending approval':
                    raise ValueError('Response is not pending approval')
                action = self.one('SELECT action FROM playbooks WHERE id=?', (response['playbook_id'],))['action']
                target, state = ('isolated' if action == 'isolate' else 'active'), 'Executed'
            self.db.execute('UPDATE devices SET status=? WHERE id=?', (target, device['id']))
            self.db.execute('UPDATE responses SET status=?,approved_by=?,previous_status=?,timestamp=? WHERE id=?', (state, user['id'], response['previous_status'] if rollback else device['status'], now(), identifier))
            self._timeline(user, response['incident_id'], 'simulated response '+state, identifier+'; fictional device '+device['id']+' → '+target)
            return state

    def save_policy(self, token, title, category, body, review_date, identifier=None):
        with self.lock, self.db:
            user = self.user(token, ['Compliance officer'])
            datetime.strptime(review_date, '%Y-%m-%d')
            identifier = identifier or uid('POL')
            versions = self.rows('SELECT MAX(version) AS v FROM policies WHERE id=?', (identifier,))
            version = (versions[0]['v'] or 0)+1
            self.db.execute('INSERT INTO policies VALUES (?,?,?,?,?,?)', (identifier, version, require_text(title, 'Title', 200), require_text(category, 'Category', 100), require_text(body, 'Body', 30000), review_date))
            self.audit(user, 'save policy version', identifier, version)
            return dict(id=identifier, version=version)

    def acknowledge_policy(self, token, identifier, version):
        with self.lock, self.db:
            user = self.user(token)
            self.one('SELECT * FROM policies WHERE id=? AND version=?', (identifier, version))
            self.db.execute('INSERT OR IGNORE INTO acknowledgments VALUES (?,?,?,?)', (user['id'], identifier, version, now()))
            self.audit(user, 'acknowledge policy', identifier, version)

    def training(self, token):
        user = self.user(token)
        lessons = self.rows('SELECT l.*, CASE WHEN p.user_id IS NULL THEN 0 ELSE 1 END AS completed FROM lessons l LEFT JOIN lesson_progress p ON p.lesson_id=l.id AND p.user_id=?', (user['id'],))
        exercises = self.rows('SELECT id,title,prompt,options,difficulty FROM exercises ORDER BY id')
        for exercise in exercises:
            exercise['options'] = json.loads(exercise['options'])
        return dict(lessons=lessons, exercises=exercises, progress=self.progress(token))

    def complete_lesson(self, token, lesson_id):
        with self.lock, self.db:
            user = self.user(token)
            self.one('SELECT id FROM lessons WHERE id=?', (lesson_id,))
            self.db.execute('INSERT OR IGNORE INTO lesson_progress VALUES (?,?,?)', (user['id'], lesson_id, now()))
            self.audit(user, 'complete lesson', lesson_id)

    def attempt(self, token, exercise_id, answer):
        with self.lock, self.db:
            user = self.user(token)
            exercise = self.one('SELECT * FROM exercises WHERE id=?', (exercise_id,))
            if isinstance(answer, bool) or not isinstance(answer, int) or answer not in range(len(json.loads(exercise['options']))):
                raise ValueError('Choose a valid answer index')
            score = 100 if answer == exercise['answer'] else 0
            self.db.execute('INSERT INTO attempts VALUES (?,?,?,?,?,?)', (uid('ATT'), user['id'], exercise_id, answer, score, now()))
            self.audit(user, 'assessment attempt', exercise_id, score)
            return dict(score=score, explanation=exercise['explanation'])

    def progress(self, token, user_id=None):
        user = self.user(token)
        target = user_id or user['id']
        if target != user['id'] and user['role'] != 'Administrator':
            raise PermissionError('Cannot access another learner’s private records')
        attempts = self.rows('SELECT id,exercise_id,answer,score,timestamp FROM attempts WHERE user_id=? ORDER BY timestamp', (target,))
        latest = {}
        for attempt in attempts:
            latest[attempt['exercise_id']] = attempt['score']
        score = sum(latest.values())/len(latest) if latest else 0
        lessons = self.db.execute('SELECT COUNT(*) FROM lesson_progress WHERE user_id=?', (target,)).fetchone()[0]
        total_lessons = self.db.execute('SELECT COUNT(*) FROM lessons').fetchone()[0]
        return dict(user_id=target, completed_lessons=lessons, total_lessons=total_lessons, assessed_exercises=len(latest), score=round(score, 2), eligible=total_lessons >= 4 and lessons == total_lessons and len(latest) >= 10 and score >= 80, attempts=attempts, certificates=self.rows('SELECT * FROM certificates WHERE user_id=?', (target,)), criterion='Complete all four lessons and at least ten distinct exercises; latest-answer mean at least 80%.')

    def certificate(self, token):
        with self.lock, self.db:
            user = self.user(token)
            if not self.progress(token)['eligible']:
                raise ValueError('Certificate eligibility requirements have not been met')
            self.db.execute('INSERT OR IGNORE INTO certificates VALUES (?,?,?,?)', (uid('CERT'), user['id'], now(), '1: lessons=4, exercises>=10, latest mean>=80'))
            result = self.one('SELECT * FROM certificates WHERE user_id=?', (user['id'],))
            self.audit(user, 'issue educational certificate', result['id'])
            return result

    def verify_certificate(self, token, identifier):
        self.user(token)
        cert = self.one('SELECT id,issued,eligibility_version FROM certificates WHERE id=?', (identifier,))
        return dict(**cert, label='Educational project certificate; not an accredited professional qualification')

    def overview(self, token):
        user = self.user(token)
        if user['role'] == 'Learner':
            return dict(training=self.progress(token))
        counts = {table: self.db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0] for table in ('devices', 'events', 'alerts', 'incidents')}
        counts['open_incidents'] = self.db.execute("SELECT COUNT(*) FROM incidents WHERE status!='Closed'").fetchone()[0]
        if user['role'] in ('Security analyst', 'Incident responder'):
            counts['incidents'] = self.db.execute('SELECT COUNT(*) FROM incidents WHERE assignee=?', (user['id'],)).fetchone()[0]
            counts['open_incidents'] = self.db.execute("SELECT COUNT(*) FROM incidents WHERE assignee=? AND status!='Closed'", (user['id'],)).fetchone()[0]
        return dict(counts=counts, volume=self.rows("SELECT substr(timestamp,1,13) AS hour,COUNT(*) AS count FROM events GROUP BY hour ORDER BY hour DESC LIMIT 24"), severities=self.rows('SELECT severity,COUNT(*) AS count FROM events GROUP BY severity'), activity=self.rows('SELECT device_id,COUNT(*) AS count FROM events GROUP BY device_id ORDER BY count DESC LIMIT 50'), simulation=True)

    def analytics(self, token):
        self.user(token, ['Security analyst', 'Auditor'])
        activity = self.rows('SELECT device_id,COUNT(*) AS count FROM events GROUP BY device_id ORDER BY device_id')
        values = [x['count'] for x in activity]
        return dict(devices=activity, statistics=analyze(values) if values else None, algorithm='Population z-score, IQR and EWMA; descriptive analysis of synthetic activity only')

    def graph(self, token):
        self.user(token, ['Security analyst', 'Incident responder', 'Auditor'])
        groups = self.rows('SELECT id,group_name FROM devices ORDER BY id')
        edges = [(d['id'], 'GROUP:'+d['group_name']) for d in groups]
        return graph_analysis(edges, groups[0]['id'] if groups else None)

    def assistant(self, token, query, agent='Investigation assistant', incident_id=None):
        with self.lock, self.db:
            user = self.user(token)
            if agent not in data.AGENTS:
                raise ValueError('Unknown logical agent')
            query = require_text(query, 'Question', 2000)
            documents = self.rows('SELECT * FROM knowledge')
            references = retrieve(query, documents)
            evidence = []
            if incident_id:
                incident = self.incident(token, incident_id)
                evidence = [e['id'] for e in incident['events']]
            result = dict(agent=agent, mode='Deterministic offline fallback', algorithm='Cosine keyword retrieval and verified evidence identifiers', evidence_ids=evidence[:100], references=references, summary=('Relevant educational material: '+' '.join(r['excerpt'] for r in references)) if references else 'Insufficient relevant knowledge evidence. Review the incident timeline and supporting events; no unsupported conclusion can be drawn.', limitations='No LLM is connected. No autonomous commands, network access or automatic incident decisions.', confidence=None)
            self.db.execute('INSERT INTO ai_jobs VALUES (?,?,?,?,?)', (uid('JOB'), user['id'], agent, json.dumps(result), now()))
            self.audit(user, 'offline assistant', agent)
            return result

    def add_knowledge(self, token, title, body):
        with self.lock, self.db:
            user = self.user(token, ['Compliance officer'])
            title, body = require_text(title, 'Title', 200), require_text(body, 'Document', 100000)
            identifiers = []
            for start in range(0, len(body), 900):
                identifier = uid('DOC')
                self.db.execute('INSERT INTO knowledge VALUES (?,?,?)', (identifier, title, body[start:start+1200]))
                identifiers.append(identifier)
            self.audit(user, 'add educational knowledge', title, len(identifiers))
            return identifiers

    def feedback(self, token, body):
        with self.lock, self.db:
            user = self.user(token)
            self.db.execute('INSERT INTO feedback VALUES (?,?,?,?)', (uid('FDB'), user['id'], require_text(body, 'Feedback', 5000), now()))

    def health(self, token):
        self.user(token)
        return dict(integrity=self.db.execute('PRAGMA quick_check').fetchone()[0], schema_version=self.db.execute('PRAGMA user_version').fetchone()[0], database_bytes=self.path.stat().st_size, uptime_seconds=round(time.monotonic()-self.started, 1), runtime='Python standard library', ai='Offline deterministic fallback', simulation_only=True)

    def backup(self, token, destination):
        with self.lock:
            user = self.user(token, [])
            if Path(destination).resolve() == self.path.resolve() or Path(destination).exists():
                raise ValueError('Choose a new backup file')
            target = sqlite3.connect(str(destination))
            try:
                self.db.backup(target)
                target.execute('DELETE FROM sessions')
                target.commit()
            finally:
                target.close()
            with self.db:
                self.audit(user, 'backup database', Path(destination).name)

    def restore(self, token, source):
        with self.lock:
            user = self.user(token, [])
            source = Path(source)
            if not source.is_file() or source.resolve() == self.path.resolve():
                raise ValueError('Select a distinct existing backup')
            candidate = sqlite3.connect(source.as_uri()+'?mode=ro', uri=True)
            try:
                candidate.execute('PRAGMA trusted_schema=OFF')
                if candidate.execute('PRAGMA quick_check').fetchone()[0] != 'ok' or candidate.execute('PRAGMA user_version').fetchone()[0] not in (1, 2):
                    raise ValueError('Backup integrity or schema version is invalid')
                expected = {r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                actual = {r[0] for r in candidate.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                optional = getattr(self, 'migration_tables', set())
                if actual - expected or not (expected - actual).issubset(optional) or candidate.execute('PRAGMA foreign_key_check').fetchone():
                    raise ValueError('Backup schema or relationships are invalid')
                if candidate.execute("SELECT COUNT(*) FROM sqlite_master WHERE type IN ('trigger','view')").fetchone()[0]:
                    raise ValueError('Backup contains unsupported executable schema')
                safety = self.path.with_name('pre-restore-'+secrets.token_hex(4)+'.sqlite')
                safety_db = sqlite3.connect(str(safety))
                self.db.backup(safety_db)
                safety_db.close()
                candidate.backup(self.db)
                if hasattr(self, 'migrate'):
                    self.migrate()
                with self.db:
                    self.db.execute('DELETE FROM sessions')
                    self.audit(None, 'restore database', source.name, 'Sessions invalidated; pre-restore copy '+safety.name)
                return str(safety)
            finally:
                candidate.close()

    def close(self):
        self.db.close()
