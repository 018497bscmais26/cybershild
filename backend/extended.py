"""Classroom release: additive migration, operations and presentation services."""
import base64
import hashlib
import json
import math
from pathlib import Path
import secrets
import sqlite3
from datetime import datetime, timezone, timedelta

from .service import Service, now, uid, require_text, bounded, password_hash
from . import data
from .intelligence import metrics

MIGRATION = '''
CREATE TABLE IF NOT EXISTS evidence_files(id TEXT PRIMARY KEY,incident_id TEXT NOT NULL REFERENCES incidents(id),name TEXT NOT NULL,body TEXT NOT NULL,sha256 TEXT NOT NULL,author TEXT NOT NULL REFERENCES users(id),timestamp TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS compliance_controls(id TEXT PRIMARY KEY,title TEXT NOT NULL,category TEXT NOT NULL,description TEXT NOT NULL,status TEXT NOT NULL,notes TEXT NOT NULL,reviewed_by TEXT REFERENCES users(id),reviewed_at TEXT);
CREATE TABLE IF NOT EXISTS risk_register(id TEXT PRIMARY KEY,title TEXT NOT NULL,likelihood REAL NOT NULL,impact REAL NOT NULL,owner TEXT NOT NULL,mitigation TEXT NOT NULL,status TEXT NOT NULL,timestamp TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS assessments(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),question_ids TEXT NOT NULL,started TEXT NOT NULL,expires TEXT NOT NULL,submitted TEXT,score REAL,answers TEXT);
CREATE TABLE IF NOT EXISTS detection_runs(id TEXT PRIMARY KEY,rule_id TEXT REFERENCES rules(id),metrics TEXT NOT NULL,timestamp TEXT NOT NULL);
PRAGMA user_version=2;
'''


class ClassroomService(Service):
    migration_tables={'evidence_files','compliance_controls','risk_register','assessments','detection_runs'}

    def __init__(self,path):
        super().__init__(path)
        self.migrate()

    def migrate(self):
        self.db.executescript(MIGRATION)
        self.db.commit()

    def update_user(self, token, identifier, role=None, active=None):
        with self.lock,self.db:
            user=self.user(token,[])
            target=self.one('SELECT id,role,active FROM users WHERE id=?',(identifier,))
            role=role if role is not None else target['role']
            active=target['active'] if active is None else int(bool(active))
            if role not in data.ROLES:
                raise ValueError('Choose a supported role')
            if identifier==user['id'] and (not active or role!='Administrator'):
                raise ValueError('You cannot remove your own administrator access')
            admins=self.db.execute("SELECT COUNT(*) FROM users WHERE role='Administrator' AND active=1").fetchone()[0]
            if target['role']=='Administrator' and target['active'] and admins<=1 and (not active or role!='Administrator'):
                raise ValueError('At least one active administrator is required')
            self.db.execute('UPDATE users SET role=?,active=? WHERE id=?',(role,active,identifier))
            self.db.execute('DELETE FROM sessions WHERE user_id=?',(identifier,))
            self.audit(user,'update account',identifier,f'role={role}; active={active}')

    def policy_history(self,token,identifier):
        self.user(token)
        return dict(versions=self.rows('SELECT * FROM policies WHERE id=? ORDER BY version DESC',(identifier,)),acknowledgments=self.rows('SELECT a.version,a.timestamp,u.username FROM acknowledgments a JOIN users u ON u.id=a.user_id WHERE a.policy_id=? ORDER BY timestamp DESC',(identifier,)))

    def evidence(self,token,incident_id):
        self.incident(token,incident_id)
        return self.rows('SELECT id,name,sha256,author,timestamp FROM evidence_files WHERE incident_id=? ORDER BY timestamp',(incident_id,))

    def attach_evidence(self,token,incident_id,name,body,synthetic=False):
        with self.lock,self.db:
            user=self.user(token,['Security analyst','Incident responder'])
            self.incident(token,incident_id)
            if synthetic is not True:
                raise ValueError('Confirm that the evidence is fictional')
            name=Path(require_text(name,'Filename',150)).name
            if Path(name).suffix.lower() not in ('.txt','.json','.csv','.md'):
                raise ValueError('Only fictional text, JSON, CSV and Markdown files are supported')
            body=require_text(body,'Evidence text',100000)
            identifier=uid('EVD')
            digest=hashlib.sha256(body.encode('utf-8')).hexdigest()
            self.db.execute('INSERT INTO evidence_files VALUES (?,?,?,?,?,?,?)',(identifier,incident_id,name,body,digest,user['id'],now()))
            self._timeline(user,incident_id,'evidence attached',name+' / SHA256 '+digest)
            return identifier

    def evidence_body(self,token,identifier):
        record=self.one('SELECT * FROM evidence_files WHERE id=?',(identifier,))
        self.incident(token,record['incident_id'])
        return record

    def preferences(self,token,updates=None):
        user=self.user(token)
        key='preferences:'+user['id']
        rows=self.rows('SELECT value FROM settings WHERE key=?',(key,))
        values=json.loads(rows[0]['value']) if rows else dict(animations=True,theme='dark',refresh_seconds=10)
        if updates is not None:
            allowed={'animations','theme','refresh_seconds'}
            if not isinstance(updates,dict) or set(updates)-allowed:
                raise ValueError('Unsupported preference')
            if 'animations' in updates and not isinstance(updates['animations'],bool):
                raise ValueError('Animations must be true or false')
            if updates.get('theme',values['theme']) not in ('light','dark'):
                raise ValueError('Choose light or dark theme')
            if 'refresh_seconds' in updates:
                updates['refresh_seconds']=int(bounded(updates['refresh_seconds'],5,120,'Refresh interval'))
            values.update(updates)
            with self.db:
                self.db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',(key,json.dumps(values)))
        return values

    def compliance(self,token):
        self.user(token,['Compliance officer','Auditor','Security analyst'])
        return self.rows('SELECT * FROM compliance_controls ORDER BY category,id')

    def save_control(self,token,identifier,status,notes):
        with self.lock,self.db:
            user=self.user(token,['Compliance officer'])
            if status not in ('Not reviewed','In progress','Satisfied','Needs work'):
                raise ValueError('Invalid checklist state')
            self.one('SELECT id FROM compliance_controls WHERE id=?',(identifier,))
            self.db.execute('UPDATE compliance_controls SET status=?,notes=?,reviewed_by=?,reviewed_at=? WHERE id=?',(status,str(notes)[:5000],user['id'],now(),identifier))
            self.audit(user,'review educational compliance',identifier,status)

    def risks(self,token):
        self.user(token,['Compliance officer','Security analyst','Auditor'])
        return [dict(r,score=round(r['likelihood']*r['impact']*100,1)) for r in self.rows('SELECT * FROM risk_register ORDER BY timestamp DESC')]

    def save_risk(self,token,title,likelihood,impact,owner,mitigation,status='Open',identifier=None):
        with self.lock,self.db:
            user=self.user(token,['Compliance officer','Security analyst'])
            identifier=identifier or uid('RSK')
            if status not in ('Open','Mitigating','Accepted','Closed'):
                raise ValueError('Invalid risk state')
            self.db.execute('INSERT INTO risk_register VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,likelihood=excluded.likelihood,impact=excluded.impact,owner=excluded.owner,mitigation=excluded.mitigation,status=excluded.status,timestamp=excluded.timestamp',(identifier,require_text(title,'Title',200),bounded(likelihood,0,1,'Likelihood'),bounded(impact,0,1,'Impact'),require_text(owner,'Owner',100),require_text(mitigation,'Mitigation',5000),status,now()))
            self.audit(user,'save risk register item',identifier)
            return identifier

    def seed(self,token,count=50):
        result=super().seed(token,count)
        controls=[('EDU-01','Fictional data only','Safety','Confirm imports and attachments contain no real identities.'),('EDU-02','Evidence-linked incidents','Operations','Every investigated incident should link supporting event evidence.'),('EDU-03','Approved simulated response','Operations','Confirm response requests are approved before execution.'),('EDU-04','Restore rehearsal','Recovery','Create a backup and verify recovery in an isolated workspace.'),('EDU-05','Role separation','Identity','Confirm learners cannot access analyst event collections.'),('EDU-06','Policy acknowledgment','Learning','Confirm users acknowledge current policy versions.')]
        with self.db:
            self.db.executemany('INSERT OR IGNORE INTO compliance_controls VALUES (?,?,?,?,?,?,?,?)',[(i,t,c,d,'Not reviewed','',None,None) for i,t,c,d in controls])
        return result

    def rule_test(self,token,rule):
        self.user(token,['Security analyst'])
        category=rule.get('category')
        if category not in data.CATEGORIES:
            raise ValueError('Unsupported category')
        threshold=int(bounded(rule.get('threshold'),1,10000,'Threshold'))
        window=int(bounded(rule.get('window_seconds'),1,86400,'Window'))
        pattern=str(rule.get('pattern','')).lower()
        fixtures=[dict(category=category,actor=pattern or 'fictional-user',attributes={},seconds=i) for i in range(threshold)]
        matched=[e for e in fixtures if e['category']==category and pattern in (e['actor']+' '+json.dumps(e['attributes'])).lower() and fixtures[-1]['seconds']-e['seconds']<=window]
        detected=len(matched)>=threshold and bool(rule.get('enabled',True))
        return dict(scenario='Controlled synthetic threshold fixture',matched=len(matched),threshold=threshold,triggered=detected,expected=threshold-1<=window and bool(rule.get('enabled',True)),limitation='This isolated fixture does not modify stored alerts or events.')

    def replay_detection(self,token):
        """Chronological replay preserves alerts and their case references."""
        with self.lock,self.db:
            user=self.user(token,['Security analyst'])
            rules=self.rows('SELECT * FROM rules WHERE enabled=1')
            events=self.rows('SELECT * FROM events ORDER BY timestamp,id')
            for e in events:
                self._detect(tuple(e.values()),rules)
            self.audit(user,'rebuild chronological detection',len(events))
            return dict(events_evaluated=len(events),alerts=self.db.execute('SELECT COUNT(*) FROM alerts').fetchone()[0],limitation='Existing alert and case records are preserved; replay never deletes evidence.')

    def import_events(self,token,events):
        # Validate first so chronological sorting is independent of JSON/CSV row order.
        indexed=list(enumerate(events))
        if len(indexed)>100000:
            raise ValueError('Maximum 100,000 events per import')
        def order(item):
            try:
                return self.normalize(item[1])[1]
            except (ValueError,TypeError,KeyError):
                return ''
        indexed.sort(key=order)
        report=super().import_events(token,[item[1] for item in indexed])
        for error in report['errors']:
            error['row']=indexed[error['row']-1][0]+1
        return report

    def start_assessment(self,token):
        with self.lock,self.db:
            user=self.user(token)
            all_ids=[r['id'] for r in self.rows('SELECT id FROM exercises')]
            if len(all_ids)<10:
                raise ValueError('Load the academy before starting an assessment')
            questions=secrets.SystemRandom().sample(all_ids,10)
            identifier=uid('QUIZ')
            expires=(datetime.now(timezone.utc)+timedelta(minutes=15)).isoformat()
            self.db.execute('INSERT INTO assessments VALUES (?,?,?,?,?,?,?,?)',(identifier,user['id'],json.dumps(questions),now(),expires,None,None,None))
            self.audit(user,'start assessment',identifier)
            return dict(id=identifier,expires=expires,questions=[self.one('SELECT id,title,prompt,options FROM exercises WHERE id=?',(q,)) for q in questions])

    def submit_assessment(self,token,identifier,answers):
        with self.lock,self.db:
            user=self.user(token)
            quiz=self.one('SELECT * FROM assessments WHERE id=?',(identifier,))
            if quiz['user_id']!=user['id']:
                raise PermissionError('This assessment belongs to another learner')
            if quiz['submitted']:
                raise ValueError('This assessment was already submitted')
            if datetime.fromisoformat(quiz['expires'])<datetime.now(timezone.utc):
                raise ValueError('Assessment time expired; start a new attempt')
            ids=json.loads(quiz['question_ids'])
            if not isinstance(answers,dict) or set(answers)!=set(ids) or any(type(v) is not int or v not in (0,1) for v in answers.values()):
                raise ValueError('Answer all ten questions before submitting')
            feedback=[dict(id=q,**self.attempt(token,q,answers[q])) for q in ids]
            score=sum(r['score'] for r in feedback)/10
            self.db.execute('UPDATE assessments SET submitted=?,score=?,answers=? WHERE id=?',(now(),score,json.dumps(answers),identifier))
            self.audit(user,'submit timed assessment',identifier,score)
            return dict(score=score,feedback=feedback,certificate_eligibility=self.progress(token)['eligible'])

    def report_data(self,token,kind):
        user=self.user(token)
        if kind=='My training': return [self.progress(token)]
        if kind=='Certificates': return self.progress(token)['certificates']
        if kind=='Security overview':
            self.user(token,['Security analyst','Incident responder','Auditor'])
            return [self.overview(token)]
        if kind=='Device inventory': return self.list_records(token,'devices',limit=1000)
        if kind=='Compliance': return self.compliance(token)
        if kind=='Risk register': return self.risks(token)
        if kind=='Audit history': return self.list_records(token,'audit',limit=1000)
        if kind=='Incidents':
            return [self.incident(token,r['id']) for r in self.list_records(token,'incidents',limit=1000)]
        if kind=='Detection performance':
            self.user(token,['Security analyst','Auditor'])
            return self.rows('SELECT * FROM detection_runs ORDER BY timestamp DESC LIMIT 100')
        raise ValueError('Unknown report')

    def learning_analytics(self,token):
        self.user(token,[])
        return self.rows('SELECT u.id,u.username,u.role,(SELECT COUNT(*) FROM lesson_progress p WHERE p.user_id=u.id) AS lessons,(SELECT COUNT(DISTINCT a.exercise_id) FROM attempts a WHERE a.user_id=u.id) AS exercises,(SELECT COUNT(*) FROM certificates c WHERE c.user_id=u.id) AS certificates FROM users u ORDER BY username')

    def demo_status(self,token):
        user=self.user(token)
        if user['role']=='Learner':
            p=self.progress(token)
            return [('Read all lessons',p['completed_lessons']==p['total_lessons'] and p['total_lessons']>0),('Answer ten exercises',p['assessed_exercises']>=10),('Reach 80% score',p['score']>=80),('Issue educational certificate',bool(p['certificates']))]
        self.user(token,['Security analyst','Incident responder','Auditor','Compliance officer'])
        count=lambda sql:self.db.execute(sql).fetchone()[0]
        return [('Load fictional devices',count('SELECT COUNT(*) FROM devices')>=50),('Import 500 synthetic events',count('SELECT COUNT(*) FROM events')>=500),('Trigger an evidence-linked alert',count('SELECT COUNT(*) FROM alerts')>0),('Open an incident case',count('SELECT COUNT(*) FROM incidents')>0),('Approve a simulated response',count("SELECT COUNT(*) FROM responses WHERE approved_by IS NOT NULL")>0),('Resolve and close a case',count("SELECT COUNT(*) FROM incidents WHERE status='Closed'")>0)]
