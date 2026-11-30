"""Service-level live-demo rehearsal. No claim of manual UI acceptance."""
import json
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.service import Service
from backend.data import events
from backend.reporting import export_records


def main():
    steps=[]
    def record(action, evidence):
        steps.append(dict(step=len(steps)+1,action=action,result='passed',evidence=evidence))
    with tempfile.TemporaryDirectory() as folder:
        directory=Path(folder)
        service=Service(directory/'workspace.sqlite')
        service.setup('admin','FictionalDemo!2026')
        token=service.login('admin','FictionalDemo!2026')
        record('Authenticate fictional administrator',service.user(token)['role'])
        service.seed(token)
        record('Load inventory and training',{'devices':len(service.list_records(token,'devices')),'exercises':len(service.training(token)['exercises'])})
        report=service.import_events(token,events())
        record('Import 500 synthetic events',report)
        replay=service.import_events(token,events())
        assert replay['duplicates']==500
        record('Replay without duplicate effects',replay)
        alerts=service.list_records(token,'alerts')
        assert alerts and alerts[0]['hits']==8
        record('Window detection and supporting evidence',{'alerts':len(alerts),'hits':alerts[0]['hits'],'risk':json.loads(alerts[0]['risk'])})
        identifier=service.create_incident(token,'Fictional failed-login investigation',[alerts[0]['id']],service.user(token)['id'])
        service.update_incident(token,identifier,status='Assigned')
        service.update_incident(token,identifier,status='Investigating',note='Reviewed synthetic supporting event IDs.')
        record('Create, assign and investigate case',{'id':identifier,'events':len(service.incident(token,identifier)['events'])})
        record('Explain evidence with offline fallback',service.assistant(token,'incident response preserve evidence',incident_id=identifier))
        response=service.request_response(token,identifier,alerts[0]['device_id'],'PB-ISOLATE')
        assert service.approve_response(token,response)=='Executed'
        record('Approve simulated isolation',{'id':response,'status':'Executed'})
        assert service.approve_response(token,response,True)=='Rolled back'
        record('Roll back fictional device change',{'id':response,'status':'Rolled back'})
        service.update_incident(token,identifier,status='Resolved')
        service.update_incident(token,identifier,status='Closed')
        exported=directory/'incident.json'
        export_records(exported,'Synthetic incident',[service.incident(token,identifier)])
        assert json.loads(exported.read_text())['records'][0]['status']=='Closed'
        record('Resolve, close and export incident',{'bytes':exported.stat().st_size,'format':'JSON'})
        record('Analyze stored synthetic activity',service.analytics(token)['algorithm'])
        service.create_user(token,'fictional_learner','FictionalLearner!2026','Learner')
        learner=service.login('fictional_learner','FictionalLearner!2026')
        for lesson in service.training(learner)['lessons']: service.complete_lesson(learner,lesson['id'])
        # Rehearsal fixture uses authored answer keys explicitly, not a learner-performance claim.
        for ex in service.rows('SELECT id,answer FROM exercises ORDER BY id LIMIT 10'): service.attempt(learner,ex['id'],ex['answer'])
        cert=service.certificate(learner)
        record('Eligibility fixture and certificate issuance',{'certificate':cert['id'],'verified':service.verify_certificate(learner,cert['id']),'note':'Correct fixture answers submitted by rehearsal script; no human learning outcome claimed.'})
        denied=False
        try: service.list_records(learner,'events')
        except PermissionError: denied=True
        assert denied
        record('Reject unauthorized learner security access',{'denied':denied})
        backup=directory/'backup.sqlite'
        service.backup(token,backup)
        service.close()
        service=Service(directory/'workspace.sqlite')
        assert service.overview(token)['counts']['events']==500
        record('Restart persistence',{'events':500,'certificate':len(service.progress(learner)['certificates'])})
        device=service.one('SELECT * FROM devices WHERE id=?',('SIM-0050',))
        original_name=device['name']
        device['name']='Changed after backup'
        service.save_device(token,device,True)
        safety=service.restore(token,backup)
        new_token=service.login('admin','FictionalDemo!2026')
        assert len(service.list_records(new_token,'devices'))==50
        assert service.one('SELECT name FROM devices WHERE id=?',('SIM-0050',))['name']==original_name
        record('Restore and sign in again',{'devices':50,'safety_copy_exists':Path(safety).exists()})
        service.close()
    result=dict(scope='Automated service-level demonstration rehearsal, not manual desktop acceptance',steps=steps,pending=['Interactive Windows login and navigation acceptance','Password-lab interaction','PDF visual review','Installer extraction and clean-machine launch'])
    Path('docs/ACCEPTANCE_REHEARSAL.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(f'{len(steps)} service-level demo steps passed')


if __name__=='__main__': main()
