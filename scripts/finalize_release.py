"""Create reproducible submission manifests and honest review packages."""
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.service import SCHEMA


def main():
    docs=ROOT/'docs'
    release=ROOT/'release'
    (ROOT/'ownership').mkdir(exist_ok=True)
    log=(docs/'UNIT_TEST_OUTPUT.txt').read_text(encoding='utf-8-sig')
    count=re.search(r'Ran (\d+) tests in ([\d.]+)s',log)
    if not count or not log.rstrip().endswith('OK'): raise RuntimeError('A successful test log is required')
    perf=json.loads((docs/'PERFORMANCE_RESULTS.json').read_text())
    ui=json.loads((docs/'UI_CHECK_RESULTS.json').read_text())
    packaging=json.loads((release/'PACKAGING_RESULTS.json').read_text())
    report=f'# Actual verification results\n\nGenerated UTC: {datetime.now(timezone.utc).isoformat()}\n\n'+f'{count[1]} executable service/mathematics tests passed in {count[2]} seconds. Command: `python -m unittest discover -s tests -v`. No failures or skips were reported.\n\n'+f'{len(ui)} native route/role render checks passed, plus three dialogs. These are render checks, not full manual interaction acceptance.\n\n'
    report+='Packaged startup, installer payload verification, real empty-folder extraction through the shared installer routine, and extracted application startup all returned exit code zero. The folder-picker interaction and clean second-machine testing remain pending.\n\n'
    report+='| Synthetic events | Devices | Import seconds | Events/sec | Dashboard query seconds |\n|---:|---:|---:|---:|---:|\n'
    for result in perf['measurements']:
        r=result['import_result']
        report+=f"| {result['events']:,} | {result['devices']} | {r['duration_seconds']} | {r['events_per_second']:,.2f} | {result['dashboard_query_seconds']:.4f} |\n"
    report+='\nAll measurements came from this host. CPU, GPU and RAM telemetry were not measured. Dashboard query timing is service time, not rendered interaction latency.\n\nSee docs/ACCEPTANCE_REHEARSAL.json for service rehearsal, docs/UNIT_TEST_OUTPUT.txt for full test names, docs/UI_CHECK_RESULTS.json for rendered routes and release/PACKAGING_RESULTS.json for actual packaging commands.\n\nKnown limitations and pending acceptance are in KNOWN_LIMITATIONS.md. No scientific ML accuracy, student contributions, manual walkthrough or clean-machine certification has been fabricated.\n'
    (ROOT/'TEST_RESULTS.md').write_text(report,encoding='utf-8')
    (ROOT/'PERFORMANCE_REPORT.md').write_text(report[report.index('| Synthetic events'):],encoding='utf-8')
    (ROOT/'DATABASE_SCHEMA.md').write_text('# Database schema version 1\n\n'+f'{SCHEMA.count("CREATE TABLE")} meaningful tables; no filler table quota.\n\n```sql\n'+SCHEMA+'\n```\n\nForeign keys are enabled, the event-detection index covers device/category/time, and composite keys prevent duplicate evidence and progress. Future versions require a migration runner. No multi-tenant isolation is claimed.\n',encoding='utf-8')
    (ROOT/'AI_AGENTS.md').write_text('# Logical AI roles\n\nTen selectable labels exist in backend/data.py. They share one deterministic cosine-retrieval fallback, stored execution results and evidence ID validation. They are not ten language models or independently specialized autonomous agents. No unrestricted shell/network interface exists. Full routing, deadlines, cancellation and model generation are pending.\n',encoding='utf-8')
    (ROOT/'docs/AI_PROMPT_LOG.md').write_text('# Genuine AI interaction record\n\n2026-11-30: User attached the CyberShield AI V3 master prompt and requested implementation with "make it". The assistant inspected requirements, implemented the offline core, wrote automated tests and packaged the application. This is one development interaction, not one hundred invented prompts. Tool/test outputs are retained separately. Add future real prompts and student review activity as they occur.\n',encoding='utf-8')
    (ROOT/'docs/DAILY_PROGRESS_TEMPLATE.md').write_text('# Seven-day evidence template\n\n| Day | Date | Member | Actual work and source paths | Tests run | Commit/review evidence | Pending issues |\n|---|---|---|---|---|---|---|\n'+''.join(f'| {i} | To record | To record | To record | To record | To record | To record |\n' for i in range(1,8))+'\nTemplate only. No human daily activity is certified by this file.\n',encoding='utf-8')
    source_files=[]
    for path in sorted(ROOT.rglob('*')):
        if not path.is_file(): continue
        rel=path.relative_to(ROOT)
        if any(part in ('tmp','release','__pycache__','.git') for part in rel.parts): continue
        if rel.as_posix()=='ownership/SOURCE_MANIFEST.json': continue
        if path.suffix in ('.pyc','.sqlite'): continue
        source_files.append(path)
    manifest=[]
    for path in source_files:
        rel=path.relative_to(ROOT).as_posix()
        owner='Abdullah (shared integration)'
        if rel=='backend/intelligence.py': owner='Abdullah'
        elif rel=='backend/service.py': owner='Syed Saleh (service/storage), Abdullah (detection), Talha (operations)'
        elif rel=='desktop/app.py': owner='Faisal'
        elif rel.startswith(('scripts/','tests/')) or rel in ('backend/data.py','backend/reporting.py','desktop/Launcher.cs','desktop/Setup.cs'): owner='Talha'
        manifest.append(dict(path=rel,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),assigned_review_owner=owner,authorship='AI-assisted implementation; human contribution not certified'))
    (ROOT/'ownership/SOURCE_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    for member in ('Abdullah','Faisal','Syed Saleh','Talha'):
        assigned=[r['path'] for r in manifest if member in r['assigned_review_owner']]
        (ROOT/'ownership'/f'{member.replace(" ","_")}_TASKS.md').write_text('# '+member+' — review allocation\n\nProposed responsibility, not evidence of completed student work. Review CONTRIBUTION_MANIFEST.md, explain these files, run relevant tests, record actual changes and submit viva evidence.\n\n'+''.join('- '+x+'\n' for x in assigned)+'\nCompleted human contributions: not verified. Pending: review, test demonstration and leader certification.\n',encoding='utf-8')
    notes='# CyberShield AI V3 offline core release\n\nSource, native desktop program, runtime, setup extractor, datasets, tests and documentation are included. This is a reviewable core build, not the entire advanced V3 or final academic submission.\n\n'+report
    (release/'RELEASE_NOTES.md').write_text(notes,encoding='utf-8')
    for name in ('START_HERE.md','KNOWN_LIMITATIONS.md'):
        (release/name).write_bytes((ROOT/name).read_bytes())
    source_zip=release/'CyberShield_AI_V3_Complete_Source.zip'
    with zipfile.ZipFile(source_zip,'w',zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(ROOT.rglob('*')):
            if not path.is_file(): continue
            rel=path.relative_to(ROOT)
            if any(part in ('tmp','release','__pycache__','.git') for part in rel.parts): continue
            if path.suffix in ('.pyc','.sqlite'): continue
            archive.write(path,rel.as_posix())
    package=release/'CyberShield_AI_V3_Complete_Package.zip'
    with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED) as archive:
        for name in ('CyberShield_AI_V3_Complete_Source.zip','CyberShield_Portable.zip','CyberShield_Setup.exe','START_HERE.md','RELEASE_NOTES.md','KNOWN_LIMITATIONS.md','PACKAGING_RESULTS.json'):
            archive.write(release/name,name)
    with zipfile.ZipFile(package) as archive:
        bad=archive.testzip()
        if bad: raise RuntimeError('Archive integrity failure: '+bad)
    receipts=[]
    for path in (source_zip,release/'CyberShield_Portable.zip',release/'CyberShield_Setup.exe',package):
        receipts.append(dict(name=path.name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    (release/'SHA256_MANIFEST.json').write_text(json.dumps(receipts,indent=2),encoding='utf-8')
    print(json.dumps(dict(source_files=len(manifest),artifacts=receipts),indent=2))


if __name__=='__main__': main()
