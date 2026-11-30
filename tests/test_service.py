import copy
import json
import math
from pathlib import Path
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from backend.service import Service, password_hash, password_matches
from backend.data import events, devices, ROLES
from backend.intelligence import risk_score, metrics, analyze, graph_analysis, retrieve
from backend.reporting import export_records, pdf_document


class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder=tempfile.TemporaryDirectory()
        cls.base=Path(cls.folder.name)/'base.sqlite'
        s=Service(cls.base)
        s.setup('admin','FictionalAdmin!2026')
        cls.admin=s.login('admin','FictionalAdmin!2026')
        s.seed(cls.admin)
        cls.tokens={}
        for role in ROLES[1:]:
            username=role.lower().replace(' ','_')
            s.create_user(cls.admin,username,'FictionalUser!2026',role)
            cls.tokens[role]=s.login(username,'FictionalUser!2026')
        s.close()

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/'test.sqlite'
        self.path.write_bytes(self.base.read_bytes())
        self.s=Service(self.path)
        self.t=self.admin

    def tearDown(self):
        self.s.close()
        self.temp.cleanup()

    def sample(self,n=8):
        return list(events(n,scenario=True))

    def case(self):
        self.s.import_events(self.t,self.sample())
        alert=self.s.list_records(self.t,'alerts')[0]
        identifier=self.s.create_incident(self.t,'Synthetic investigation',[alert['id']],self.s.user(self.t)['id'])
        return identifier,alert

    def test_setup_cannot_overwrite_admin(self):
        with self.assertRaises(PermissionError): self.s.setup('other','FictionalPassword!')
    def test_invalid_login(self):
        with self.assertRaises(PermissionError): self.s.login('admin','bad')
    def test_logout_invalidates_session(self):
        token=self.s.login('admin','FictionalAdmin!2026'); self.s.logout(token)
        with self.assertRaises(PermissionError): self.s.user(token)
    def test_session_expiration(self):
        self.s.db.execute('UPDATE sessions SET expires=0'); self.s.db.commit()
        with self.assertRaises(PermissionError): self.s.user(self.t)
    def test_login_throttling(self):
        for i in range(5):
            with self.assertRaises(PermissionError): self.s.login('admin','wrong')
        with self.assertRaisesRegex(PermissionError,'Too many'): self.s.login('admin','FictionalAdmin!2026')
    def test_password_hash_salted(self):
        a=password_hash('abc'); b=password_hash('abc'); self.assertNotEqual(a,b); self.assertTrue(password_matches('abc',a)); self.assertFalse(password_matches('bad',a))
    def test_short_password_rejected(self):
        with self.assertRaises(ValueError): self.s.create_user(self.t,'new','short','Learner')
    def test_duplicate_username(self):
        with self.assertRaises(sqlite3.IntegrityError): self.s.create_user(self.t,'admin','FictionalPassword!','Learner')
    def test_invalid_role(self):
        with self.assertRaises(ValueError): self.s.create_user(self.t,'new','FictionalPassword!','root')
    def test_learner_cannot_create_user(self):
        with self.assertRaises(PermissionError): self.s.create_user(self.tokens['Learner'],'new','FictionalPassword!','Administrator')
    def test_analyst_cannot_backup(self):
        with self.assertRaises(PermissionError): self.s.backup(self.tokens['Security analyst'],Path(self.temp.name)/'copy.sqlite')
    def test_device_count(self): self.assertEqual(len(self.s.list_records(self.t,'devices')),50)
    def test_device_add_persists(self):
        d=devices(1)[0]; d.update(id='SIM-new',ip='203.0.113.7'); self.s.save_device(self.t,d)
        self.s.close(); self.s=Service(self.path); self.assertEqual(len(self.s.list_records(self.t,'devices')),51)
    def test_duplicate_device(self):
        with self.assertRaises(sqlite3.IntegrityError): self.s.save_device(self.t,devices(1)[0])
    def test_public_ip_rejected(self):
        d=devices(1)[0]; d['ip']='8.8.8.8'
        with self.assertRaises(ValueError): self.s.save_device(self.t,d)
    def test_bad_device_prefix(self):
        d=devices(1)[0]; d['id']='real'
        with self.assertRaises(ValueError): self.s.save_device(self.t,d)
    def test_criticality_boundary(self):
        d=devices(1)[0]; d['criticality']=1.1
        with self.assertRaises(ValueError): self.s.save_device(self.t,d,True)
    def test_device_edit(self):
        d=devices(1)[0]; d['name']='Updated fictional device'; self.s.save_device(self.t,d,True); self.assertEqual(self.s.list_records(self.t,'devices',search='Updated')[0]['name'],d['name'])
    def test_device_delete(self):
        self.s.delete_device(self.t,'SIM-0050'); self.assertEqual(len(self.s.list_records(self.t,'devices')),49)
    def test_device_evidence_prevents_delete(self):
        self.s.import_events(self.t,self.sample())
        with self.assertRaises(sqlite3.IntegrityError): self.s.delete_device(self.t,'SIM-0001')
    def test_learner_cannot_read_events(self):
        with self.assertRaises(PermissionError): self.s.list_records(self.tokens['Learner'],'events')
    def test_learner_cannot_edit_device(self):
        with self.assertRaises(PermissionError): self.s.save_device(self.tokens['Learner'],devices(1)[0],True)
    def test_import_500(self): self.assertEqual(self.s.import_events(self.t,events())['inserted'],500)
    def test_replay_idempotent(self):
        self.s.import_events(self.t,self.sample()); report=self.s.import_events(self.t,self.sample()); self.assertEqual(report['duplicates'],8); self.assertEqual(self.s.list_records(self.t,'alerts')[0]['hits'],8)
    def test_conflicting_event_id(self):
        records=self.sample(); self.s.import_events(self.t,records); records[0]['actor']='changed'; result=self.s.import_events(self.t,records); self.assertEqual(len(result['errors']),1)
    def test_malformed_isolated(self):
        records=self.sample(2); records.insert(1,{}); r=self.s.import_events(self.t,records); self.assertEqual((r['inserted'],len(r['errors'])),(2,1))
    def test_non_synthetic_rejected(self):
        e=self.sample(1); e[0]['synthetic']=False; self.assertEqual(len(self.s.import_events(self.t,e)['errors']),1)
    def test_timezone_required(self):
        e=self.sample(1); e[0]['timestamp']='2026-01-01T00:00:00'; self.assertEqual(len(self.s.import_events(self.t,e)['errors']),1)
    def test_timezone_normalized(self):
        e=self.sample(1); e[0]['timestamp']='2026-01-01T05:00:00+05:00'; self.s.import_events(self.t,e); self.assertEqual(self.s.list_records(self.t,'events')[0]['timestamp'],'2026-01-01T00:00:00+00:00')
    def test_unknown_device_rejected(self):
        e=self.sample(1); e[0]['device_id']='SIM-missing'; self.assertEqual(len(self.s.import_events(self.t,e)['errors']),1)
    def test_unknown_category_rejected(self):
        e=self.sample(1); e[0]['category']='shell'; self.assertEqual(len(self.s.import_events(self.t,e)['errors']),1)
    def test_detection_threshold(self):
        self.s.import_events(self.t,self.sample(4)); self.assertFalse(self.s.list_records(self.t,'alerts')); self.s.import_events(self.t,self.sample(5)); self.assertEqual(len(self.s.list_records(self.t,'alerts')),1)
    def test_disabled_rules(self):
        r=self.s.list_records(self.t,'rules')[0]; r['enabled']=False; self.s.save_rule(self.t,r); self.s.import_events(self.t,self.sample()); self.assertFalse(self.s.list_records(self.t,'alerts'))
    def test_benign_events(self):
        e=self.sample();
        for x in e: x['category']='heartbeat'
        self.s.import_events(self.t,e); self.assertFalse(self.s.list_records(self.t,'alerts'))
    def test_literal_pattern(self):
        r=self.s.list_records(self.t,'rules')[0]; r['pattern']='does-not-match'; self.s.save_rule(self.t,r); self.s.import_events(self.t,self.sample()); self.assertFalse(self.s.list_records(self.t,'alerts'))
    def test_alert_evidence(self):
        self.s.import_events(self.t,self.sample()); a=self.s.list_records(self.t,'alerts')[0]; self.assertEqual(self.s.db.execute('SELECT COUNT(*) FROM alert_events WHERE alert_id=?',(a['id'],)).fetchone()[0],8)
    def test_separate_time_windows(self):
        self.s.import_events(self.t,self.sample()); e=self.sample()
        for x in e: x['id']='later-'+x['id']; x['timestamp']=(datetime.fromisoformat(x['timestamp'])+timedelta(hours=2)).isoformat()
        self.s.import_events(self.t,e); self.assertEqual(len(self.s.list_records(self.t,'alerts')),2)
    def test_bad_rule_threshold(self):
        r=self.s.list_records(self.t,'rules')[0]; r['threshold']=0
        with self.assertRaises(ValueError): self.s.save_rule(self.t,r)
    def test_case_initial_state(self):
        i,a=self.case(); self.assertEqual(self.s.incident(self.t,i)['status'],'New')
    def test_invalid_case_transition(self):
        i,a=self.case()
        with self.assertRaises(ValueError): self.s.update_incident(self.t,i,status='Closed')
    def test_case_complete_and_reopen(self):
        i,a=self.case()
        for status in ('Assigned','Investigating','Resolved','Closed','Investigating'): self.s.update_incident(self.t,i,status=status)
        self.assertEqual(self.s.incident(self.t,i)['status'],'Investigating'); self.assertEqual(len(self.s.incident(self.t,i)['timeline']),6)
    def test_case_note_persists(self):
        i,a=self.case(); self.s.update_incident(self.t,i,note='Synthetic evidence checked'); self.assertEqual(self.s.incident(self.t,i)['timeline'][-1]['body'],'Synthetic evidence checked')
    def test_duplicate_open_case(self):
        i,a=self.case()
        with self.assertRaises(ValueError): self.s.create_incident(self.t,'Duplicate',[a['id']],self.s.user(self.t)['id'])
    def test_unassigned_analyst_cannot_access(self):
        i,a=self.case()
        with self.assertRaises(PermissionError): self.s.incident(self.tokens['Security analyst'],i)
    def test_unassigned_case_not_listed(self):
        self.case(); self.assertEqual(self.s.list_records(self.tokens['Security analyst'],'incidents'),[])
    def test_learner_cannot_be_assignee(self):
        self.s.import_events(self.t,self.sample()); a=self.s.list_records(self.t,'alerts')[0]
        with self.assertRaises(ValueError): self.s.create_incident(self.t,'Bad assignee',[a['id']],self.s.user(self.tokens['Learner'])['id'])
    def test_response_requires_evidence(self):
        i,a=self.case()
        with self.assertRaises(ValueError): self.s.request_response(self.t,i,'SIM-0002','PB-ISOLATE')
    def test_response_requires_approval(self):
        i,a=self.case(); r=self.s.request_response(self.t,i,'SIM-0001','PB-ISOLATE'); self.assertEqual(self.s.one('SELECT status FROM devices WHERE id=?',('SIM-0001',))['status'],'active'); self.assertEqual(self.s.list_records(self.t,'responses')[0]['status'],'Pending approval')
    def test_response_execute_and_rollback(self):
        i,a=self.case(); r=self.s.request_response(self.t,i,'SIM-0001','PB-ISOLATE'); self.s.approve_response(self.t,r); self.assertEqual(self.s.one('SELECT status FROM devices WHERE id=?',('SIM-0001',))['status'],'isolated'); self.s.approve_response(self.t,r,True); self.assertEqual(self.s.one('SELECT status FROM devices WHERE id=?',('SIM-0001',))['status'],'active')
    def test_response_replay_rejected(self):
        i,a=self.case(); r=self.s.request_response(self.t,i,'SIM-0001','PB-ISOLATE'); self.s.approve_response(self.t,r)
        with self.assertRaises(ValueError): self.s.approve_response(self.t,r)
    def test_unsafe_playbook_rejected(self):
        with self.assertRaises(ValueError): self.s.save_playbook(self.t,'PB-test','Unsafe','shell')
    def test_policy_versioning(self):
        p=self.s.save_policy(self.t,'Updated','Education','Synthetic policy','2027-01-01',identifier='POL-001'); self.assertEqual(p['version'],2); self.assertEqual(len(self.s.list_records(self.t,'policies')),1)
    def test_learner_policy_write_denied(self):
        with self.assertRaises(PermissionError): self.s.save_policy(self.tokens['Learner'],'A','B','C','2027-01-01')
    def test_acknowledgment_idempotent(self):
        self.s.acknowledge_policy(self.t,'POL-001',1); self.s.acknowledge_policy(self.t,'POL-001',1); self.assertEqual(self.s.db.execute('SELECT COUNT(*) FROM acknowledgments').fetchone()[0],1)
    def test_training_answers_hidden(self):
        ex=self.s.training(self.tokens['Learner'])['exercises']; self.assertEqual(len(ex),40); self.assertNotIn('answer',ex[0]); self.assertNotIn('explanation',ex[0])
    def test_attempt_feedback(self):
        r=self.s.attempt(self.tokens['Learner'],'EX-001',1); self.assertEqual(r['score'],100); self.assertTrue(r['explanation'])
    def test_invalid_answer_rejected(self):
        with self.assertRaises(ValueError): self.s.attempt(self.t,'EX-001',-1)
    def test_progress_private(self):
        with self.assertRaises(PermissionError): self.s.progress(self.tokens['Learner'],self.s.user(self.t)['id'])
    def test_ineligible_certificate_rejected(self):
        with self.assertRaises(ValueError): self.s.certificate(self.tokens['Learner'])
    def test_certificate_eligibility_and_unique(self):
        t=self.tokens['Learner']
        for lesson in self.s.training(t)['lessons']: self.s.complete_lesson(t,lesson['id'])
        for ex in self.s.rows('SELECT id,answer FROM exercises ORDER BY id LIMIT 10'): self.s.attempt(t,ex['id'],ex['answer'])
        self.assertTrue(self.s.progress(t)['eligible']); a=self.s.certificate(t); self.assertEqual(a,self.s.certificate(t)); self.assertIn('not an accredited',self.s.verify_certificate(t,a['id'])['label'])
    def test_repeated_exercise_cannot_unlock(self):
        for i in range(10): self.s.attempt(self.t,'EX-001',1)
        self.assertEqual(self.s.progress(self.t)['assessed_exercises'],1); self.assertFalse(self.s.progress(self.t)['eligible'])
    def test_latest_attempt_controls_score(self):
        self.s.attempt(self.t,'EX-001',1); self.s.attempt(self.t,'EX-001',0); self.assertEqual(self.s.progress(self.t)['score'],0)
    def test_lesson_idempotent(self):
        self.s.complete_lesson(self.t,'LESSON-1'); self.s.complete_lesson(self.t,'LESSON-1'); self.assertEqual(self.s.progress(self.t)['completed_lessons'],1)
    def test_backup_and_restore(self):
        dest=Path(self.temp.name)/'backup.sqlite'; self.s.backup(self.t,dest); self.s.delete_device(self.t,'SIM-0050'); safety=self.s.restore(self.t,dest); self.assertTrue(Path(safety).exists()); self.assertEqual(self.s.db.execute('SELECT COUNT(*) FROM devices').fetchone()[0],50)
        with self.assertRaises(PermissionError): self.s.user(self.t)
    def test_backup_drops_sessions(self):
        dest=Path(self.temp.name)/'backup.sqlite'; self.s.backup(self.t,dest); conn=sqlite3.connect(dest); self.assertEqual(conn.execute('SELECT COUNT(*) FROM sessions').fetchone()[0],0); conn.close()
    def test_backup_no_overwrite(self):
        with self.assertRaises(ValueError): self.s.backup(self.t,self.path)
    def test_restore_invalid_database(self):
        dest=Path(self.temp.name)/'bad.sqlite'; sqlite3.connect(dest).close()
        with self.assertRaises(ValueError): self.s.restore(self.t,dest)
    def test_audit_written(self):
        self.s.import_events(self.t,self.sample()); self.assertTrue(any(a['action']=='import synthetic events' for a in self.s.list_records(self.t,'audit')))
    def test_health(self): self.assertEqual(self.s.health(self.t)['integrity'],'ok')
    def test_graph(self):
        graph=self.s.graph(self.t); self.assertEqual(len(graph['nodes']),53); self.assertEqual(len(graph['components']),3)
    def test_offline_assistant_citations(self):
        result=self.s.assistant(self.t,'phishing recognition'); self.assertTrue(result['references']); self.assertEqual(result['mode'],'Deterministic offline fallback')
    def test_assistant_no_evidence_admits_gap(self): self.assertIn('Insufficient',self.s.assistant(self.t,'zzzzzzzz')['summary'])
    def test_assistant_evidence_exists(self):
        i,a=self.case(); result=self.s.assistant(self.t,'incident',incident_id=i); self.assertEqual(set(result['evidence_ids']),{e['id'] for e in self.s.incident(self.t,i)['events']})
    def test_knowledge_chunking(self):
        ids=self.s.add_knowledge(self.t,'Fictional guide','safety '*500); self.assertGreater(len(ids),1)
    def test_search_parameterized(self): self.assertEqual(self.s.list_records(self.t,'devices',search="' OR 1=1 --"),[])
    def test_resource_allowlist(self):
        with self.assertRaises(ValueError): self.s.list_records(self.t,'users; DROP TABLE users')
    def test_pagination(self): self.assertEqual(len(self.s.list_records(self.t,'devices',limit=7,offset=49)),1)
    def test_csv_import(self):
        import csv
        p=Path(self.temp.name)/'events.csv'; records=self.sample(1)
        with p.open('w',newline='') as f:
            writer=csv.DictWriter(f,records[0].keys()); writer.writeheader(); row=records[0].copy(); row['attributes']=json.dumps(row['attributes']); writer.writerow(row)
        self.assertEqual(self.s.import_file(self.t,p)['inserted'],1)
    def test_json_import(self):
        p=Path(self.temp.name)/'events.json'; p.write_text(json.dumps(self.sample(2))); self.assertEqual(self.s.import_file(self.t,p)['inserted'],2)
    def test_json_export(self):
        p=Path(self.temp.name)/'report.json'; export_records(p,'Test',[{'id':'SIM-1'}]); self.assertTrue(json.loads(p.read_text())['synthetic'])
    def test_csv_formula_neutralized(self):
        p=Path(self.temp.name)/'report.csv'; export_records(p,'Test',[{'value':'=1+1'}]); self.assertIn("'=1+1",p.read_text(encoding='utf-8-sig'))
    def test_pdf_export(self):
        p=Path(self.temp.name)/'report.pdf'; pdf_document(p,'Synthetic report',[('Evidence','event-1\n'*100)]); raw=p.read_bytes(); self.assertTrue(raw.startswith(b'%PDF-1.4')); self.assertIn(b'/Count 3',raw); self.assertTrue(raw.endswith(b'%%EOF\n'))


class MathematicsTests(unittest.TestCase):
    def test_risk_zero(self): self.assertEqual(risk_score(severity=0,confidence=0,asset=0,frequency=0,impact=0)['score'],0)
    def test_risk_one(self): self.assertEqual(risk_score(severity=1,confidence=1,asset=1,frequency=1,impact=1)['score'],100)
    def test_risk_contributions(self): self.assertEqual(risk_score(severity=1,confidence=0,asset=0,frequency=0,impact=0)['contributions']['severity'],30)
    def test_risk_missing(self):
        with self.assertRaises(ValueError): risk_score(severity=1)
    def test_risk_nan(self):
        with self.assertRaises(ValueError): risk_score(severity=float('nan'),confidence=1,asset=1,frequency=1,impact=1)
    def test_risk_out_of_range(self):
        with self.assertRaises(ValueError): risk_score(severity=2,confidence=1,asset=1,frequency=1,impact=1)
    def test_risk_classification(self): self.assertEqual(risk_score(severity=.8,confidence=.8,asset=.8,frequency=.8,impact=.8)['classification'],'Critical')
    def test_metrics_perfect(self): self.assertEqual(metrics([0,1],[0,1])['f1'],1)
    def test_metrics_empty(self): self.assertEqual(metrics([],[])['accuracy'],0)
    def test_metrics_false_positive(self): self.assertEqual(metrics([0,0],[1,0])['false_positive_rate'],.5)
    def test_metrics_length(self):
        with self.assertRaises(ValueError): metrics([1],[])
    def test_stats_constant(self): self.assertEqual(analyze([5]*5)['z_scores'],[0]*5)
    def test_stats_mean(self): self.assertEqual(analyze([1,2,3])['mean'],2)
    def test_stats_empty(self):
        with self.assertRaises(ValueError): analyze([])
    def test_stats_outlier(self): self.assertEqual(analyze([1]*30+[100])['anomalies'],[30])
    def test_graph_cycle(self): self.assertEqual(len(graph_analysis([('a','b'),('b','c'),('c','a')],'a')['bfs']),3)
    def test_graph_disconnected(self): self.assertEqual(len(graph_analysis([('a','b'),('c','d')])['components']),2)
    def test_graph_empty(self): self.assertEqual(graph_analysis([])['nodes'],[])
    def test_retrieval_no_match(self): self.assertEqual(retrieve('nothing',[dict(id='a',title='test',body='document')]),[])
    def test_seed_reproducible(self): self.assertEqual(list(events(20)),list(events(20)))
    def test_device_generator_500(self): self.assertEqual(len({d['ip'] for d in devices(500)}),500)


if __name__=='__main__':
    unittest.main(verbosity=2)
