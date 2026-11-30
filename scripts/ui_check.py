"""Render every desktop route and exercise dialogs against an isolated workspace."""
import json
from pathlib import Path
import sys
import tempfile
import tkinter as tk
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.service import Service
from backend.data import events, ROLES
from desktop.app import App


def run():
    results=[]
    with tempfile.TemporaryDirectory() as directory:
        service=Service(Path(directory)/'ui.sqlite')
        service.setup('admin','FictionalAdmin!2026')
        admin=service.login('admin','FictionalAdmin!2026')
        service.seed(admin)
        service.import_events(admin,events())
        alert=service.list_records(admin,'alerts')[0]
        incident_id=service.create_incident(admin,'Synthetic UI test case',[alert['id']],service.user(admin)['id'])
        root=tk.Tk()
        app=App(root,service)
        app.token=admin
        app.shell()
        pages=['Overview','Devices','Events','Alerts','Incidents','Network topology','Detection rules','Anomaly analysis','Risk intelligence','Response playbooks','Response history','Policies','Training academy','Password education','Certificates','AI assistant','Audit history','User management','System health','Settings & recovery']
        for page in pages:
            app.show(page)
            root.update()
            results.append(dict(role='Administrator',page=page,result='rendered'))
        app.investigate({'id':incident_id}); root.update()
        app.exercise(service.training(admin)['exercises'][0]); root.update()
        app.device_form(); root.update()
        for child in root.winfo_children():
            if isinstance(child,tk.Toplevel): child.destroy()
        for role in ROLES[1:]:
            name=role.replace(' ','_')
            service.create_user(admin,name,'FictionalUser!2026',role)
            app.token=service.login(name,'FictionalUser!2026')
            app.shell()
            root.update()
            results.append(dict(role=role,page='Role shell',result='rendered'))
        app.close()
    return results


if __name__=='__main__':
    result=run()
    target=Path('docs/UI_CHECK_RESULTS.json')
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(f'{len(result)} route/role render checks passed; three dialogs rendered. Interaction acceptance is separate.')
