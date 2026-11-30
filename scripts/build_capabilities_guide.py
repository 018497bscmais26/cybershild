"""Create the project-definition and feature handbook without external packages."""
from pathlib import Path
import json
import textwrap

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs'/'CyberShield_Project_and_User_Guide.pdf'

NAVY=(.047,.09,.16)
INK=(.12,.17,.24)
TEAL=(.02,.42,.36)
GREY=(.39,.44,.50)


def esc(text):
    return str(text).encode('cp1252','replace').decode('cp1252').replace('\\','\\\\').replace('(','\\(').replace(')','\\)')


class Guide:
    def __init__(self): self.pages=[]; self.c=[]; self.y=0
    def rect(self,x,y,w,h,color): self.c.append(f'{color[0]} {color[1]} {color[2]} rg {x} {y} {w} {h} re f')
    def text(self,x,y,text,size=10.5,bold=False,color=INK):
        self.c.append(f'BT /F{2 if bold else 1} {size} Tf {color[0]} {color[1]} {color[2]} rg 1 0 0 1 {x} {y} Tm ({esc(text)}) Tj ET')
    def page(self,title,kicker='FEATURE HANDBOOK'):
        if self.c: self.pages.append(self.c)
        self.c=[]
        self.rect(0,762,595,80,NAVY)
        self.text(44,812,'CYBERSHIELD AI V3',10,True,(.5,.92,.79))
        self.text(44,784,title,21,True,(1,1,1))
        self.text(44,742,kicker,9,True,TEAL)
        self.y=716
    def heading(self,text):
        self.y-=9
        self.text(44,self.y,text,13,True,TEAL)
        self.y-=22
    def paragraph(self,text,bold=False):
        for line in textwrap.wrap(text,width=88 if not bold else 80):
            if self.y<65: raise RuntimeError('Page overflow: '+text[:55])
            self.text(44,self.y,line,10.5,bold)
            self.y-=15
        self.y-=9
    def step(self,number,text):
        self.paragraph(f'{number}. {text}')
    def table(self,headers,rows,widths):
        x=44
        self.rect(44,self.y-8,507,27,(.89,.94,.93))
        for label,width in zip(headers,widths):
            self.text(x+8,self.y,label,10,True,TEAL); x+=width
        self.y-=32
        for rowno,row in enumerate(rows):
            if rowno%2==0: self.rect(44,self.y-9,507,27,(.96,.97,.98))
            x=44
            for value,width in zip(row,widths): self.text(x+8,self.y,str(value),10); x+=width
            self.y-=30
        self.y-=8
    def save(self,path):
        if self.c: self.pages.append(self.c); self.c=[]
        objects=[]
        def add(s): objects.append(s if isinstance(s,bytes) else s.encode('ascii')); return len(objects)
        add('<< /Type /Catalog /Pages 2 0 R >>'); add('')
        add('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>')
        add('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>')
        ids=[]
        for i,commands in enumerate(self.pages,1):
            self.c=commands
            self.rect(44,46,507,1,(.82,.86,.88))
            self.text(44,29,'Offline core edition / Fictional educational simulation',8.5,color=GREY)
            self.text(493,29,f'{i} / {len(self.pages)}',8.5,color=GREY)
            stream='\n'.join(self.c).encode('cp1252')
            content=add(b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream')
            ids.append(add(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content} 0 R >>'))
        objects[1]=('<< /Type /Pages /Count '+str(len(ids))+' /Kids ['+' '.join(f'{n} 0 R' for n in ids)+'] >>').encode()
        output=bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'); offsets=[]
        for i,obj in enumerate(objects,1):
            offsets.append(len(output)); output+=f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n'
        xref=len(output)
        output+=f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'.encode()
        output+=''.join(f'{n:010} 00000 n \n' for n in offsets).encode()
        output+=f'trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode()
        path.parent.mkdir(exist_ok=True); path.write_bytes(output)
        return len(ids)


def main():
    g=Guide()
    g.page('Project definition & user guide','UNIVERSITY GROUP PROJECT / 30 NOVEMBER 2026')
    g.heading('What is CyberShield?')
    g.paragraph('CyberShield AI V3 is a Windows desktop platform for learning defensive security operations using fictional devices, synthetic events, configurable detection rules and simulated incident response. It combines an operational investigation workflow with password education, phishing recognition and educational certification.')
    g.paragraph('This guide describes the installed offline core edition. The application stores its records locally in SQLite and uses Python with a native Tk interface. Essential features work without paid services or a separately installed Python, Node.js, Go or Ollama runtime when using the packaged release.')
    g.heading('What students demonstrate')
    g.paragraph('A fictional event is validated, stored and checked against a rule. Matching evidence appears in an alert, an analyst creates an assigned incident, and a responder approves a change to a fictional device. A separate learner completes lessons and assessed exercises to earn an educational project certificate.')
    g.heading('Team')
    g.table(['Member','Project responsibility'],[
        ('Abdullah Mehmood','Group leader, intelligence and integration'),
        ('Faisal','Frontend and user interface'),
        ('Syed Saleh','Backend and persistent storage'),
        ('Talha','Operations, testing and packaging'),
    ],[180,327])
    g.paragraph('The contribution-count page records the 5,322-file allocation supplied by Abdullah. It is a reported allocation, not an independently audited source-control history.')
    g.heading('Scope reminder')
    g.paragraph('All monitored devices and response actions are fictional. This version does not scan real networks, stop malware, test real passwords or protect the computer as an antivirus. Advanced model-backed AI and the complete 80-module roadmap remain unfinished.')

    g.page('Purpose, architecture & roles','PROJECT EXPLANATION')
    g.heading('Problem and intended users')
    g.paragraph('The project gives university learners an inspectable environment to understand event validation, threshold detection, evidence, risk, authorization and incident handling. Its purpose is educational demonstration, rather than operational monitoring of a real organization. No measured learning improvement or commercial security certification is claimed.')
    g.heading('How the application is organized')
    g.paragraph('The Windows launcher opens the included Python runtime. The native desktop interface calls a central service that checks permissions, validates input and manages SQLite transactions. Mathematical functions handle risk, statistics, graph traversal and document retrieval. Export functions produce PDF, CSV and JSON files.')
    g.table(['Role','What it is allowed to do'],[
        ('Administrator','Accounts, configuration and recovery'),
        ('Security analyst','Devices, detection and assigned cases'),
        ('Incident responder','Assigned cases and response approval'),
        ('Compliance officer','Policies and knowledge documents'),
        ('Learner','Lessons, own exercises and certificates'),
        ('Auditor','Allowed security records and audit history'),
    ],[180,327])
    g.heading('Data and safety boundary')
    g.paragraph('Account passwords are salted and hashed. Sessions expire and are invalidated on logout or restore. Learners cannot read the security event collection or another learner\'s private progress. Device records use documentation-only fictional IP addresses. Playbooks can only isolate or restore a fictional device status inside SQLite.')
    g.paragraph('A person with direct access to the application files or database is outside normal role-based protection. SQLite is not encrypted, audit entries are not tamper-evident, and a local educational certificate is not proof of accredited training.')

    g.page('Start the installed application','FIRST-TIME WALKTHROUGH')
    g.heading('Your installation')
    g.paragraph('Program folder: D:\\cyber shild\\Installed. Open CyberShield.exe inside that folder. Keep its app and runtime folders together; moving the executable alone will break startup.')
    g.paragraph('The application was launched with a workspace at D:\\cyber shild\\UserData. For future launches into that same workspace, run the following PowerShell command from the Installed folder:')
    g.paragraph('.\\CyberShield.exe --data-dir "D:\\cyber shild\\UserData"',True)
    g.paragraph('If launched without --data-dir, the default workspace is under %LOCALAPPDATA%\\CyberShieldAIv3. These are separate databases. If your records appear missing, first check that you opened the same workspace.')
    g.heading('Initial administrator and demonstration data')
    g.step(1,'On a fresh workspace, create your administrator username and a project password with at least 12 characters. There is no hardcoded default administrator password.')
    g.step(2,'Open Overview and select Load 50 fictional devices & academy. This loads the fictional devices, starter rules, policies, safe playbooks, four lessons and forty exercise entries.')
    g.step(3,'Select Generate 500 events. Wait for the import result and review inserted records, duplicate counts and any row errors.')
    g.step(4,'Refresh Overview. Its counts and severity chart come from stored data. On the reference dataset, repeated fictional login failures generate alerts.')
    g.step(5,'Use the left navigation to explore features. A learner sees fewer security controls than an administrator. Scroll the navigation list if a destination is outside the visible area.')
    g.heading('Common interaction pattern')
    g.paragraph('Single-click a table row before using Edit, Delete, Create case or other row actions. Double-click a row, or select it and press Enter, for details. Search filters the current collection. The previous/next controls move through pages. Export page exports the displayed page of records, not the entire database.')

    g.page('Devices, events & imports','INVENTORY AND SYNTHETIC DATA')
    g.heading('Devices')
    g.step(1,'Open Devices. Register creates a new fictional device; Edit changes the selected device; Delete removes it only if evidence does not reference it.')
    g.step(2,'Use an ID beginning SIM-, a descriptive name, an OS category, group, owner, status and criticality between 0 and 1.')
    g.step(3,'Choose a fictional IP from 192.0.2.0/24, 198.51.100.0/24 or 203.0.113.0/24. For example, 203.0.113.10 is a documentation address. Duplicate IDs and IPs are rejected.')
    g.paragraph('Statuses are active, isolated or offline. This is application inventory only; registering an address does not contact any device. Criticality is an educational risk input, not a measured property of a real computer.')
    g.heading('Generate or import events')
    g.step(1,'Open Events. Generate 500 adds another fictional event batch. Run login scenario generates a small suspicious fictional login sequence.')
    g.step(2,'To import your own synthetic dataset, select Import JSON/CSV and choose a file. The source ZIP includes datasets/events_500.json.')
    g.step(3,'Review the import result. Invalid rows are reported without preventing other valid records from importing. An identical event ID and content is counted as a duplicate. Conflicting content under an existing ID is rejected.')
    g.heading('Required import fields')
    g.paragraph('Each event needs id, timezone-aware timestamp, an existing device_id, category, severity from 1 to 5, actor, attributes as a JSON object, and synthetic=true. UTC normalization makes timestamps comparable. CSV attributes contain JSON text.')
    g.paragraph('Supported categories: heartbeat, login_success, login_failure, policy_violation, service_failure and configuration_change. Use synthetic identities and chronological event order. Late out-of-order events may miss an already evaluated detection window in this version.')
    g.heading('Search and export')
    g.paragraph('Use Search to locate a device, category, actor or identifier. Browse pages of 100 records. Export page saves the displayed records as PDF, CSV or JSON. PDF supports a limited character repertoire; JSON is preferable when exact Unicode preservation matters.')

    g.page('Detection rules, alerts & risk','HOW THE CORE DETECTOR WORKS')
    g.heading('Create or change a rule')
    g.step(1,'Open Detection rules. Choose Create rule, or select an existing rule and choose Edit rule.')
    g.step(2,'Set its category, threshold, window_seconds, severity and enabled state. The pattern is a literal substring searched in actor plus attributes, not a regular expression. A blank pattern matches the category without additional text filtering.')
    g.step(3,'Save the rule and import a new matching fictional batch. Enable / disable changes future detection. Existing alerts remain as historical evidence.')
    g.heading('Example')
    g.paragraph('The starter login rule requires five matching login_failure events for the same fictional device within 300 seconds. When the threshold is met, the alert links the actual supporting event IDs. Additional equivalent events in the deduplication window update the alert and its evidence count. Independent later activity can produce another alert.')
    g.paragraph('Reimporting the same dataset does not create another copy of its events or repeat its detector side effects. The alert hit count represents distinct linked supporting events, not the number of import attempts.')
    g.heading('Review an alert')
    g.step(1,'Open Alerts, then double-click a row to inspect its rule, device, first/last seen, hits, severity and risk details.')
    g.step(2,'Select an alert and choose Create case when it needs investigation. Pick an eligible assignee. The service prevents the same alert from being added to another open case.')
    g.heading('Explainable risk')
    g.paragraph('Risk intelligence provides five normalized sliders: severity S, confidence C, asset criticality A, frequency F and simulated impact I. Select Calculate contributions to see each factor\'s effect.')
    g.paragraph('R = 100 x (0.30S + 0.25C + 0.20A + 0.15F + 0.10I). Low: below 30; Medium: 30-59.99; High: 60-79.99; Critical: 80-100. This is a project-defined heuristic. Detector confidence is a fixed assumption, not a scientifically measured probability.')

    g.page('Incidents & simulated response','INVESTIGATION WALKTHROUGH')
    g.heading('Create and investigate a case')
    g.step(1,'In Alerts, select a row, choose Create case, enter a clear title and select an administrator, analyst or responder as assignee.')
    g.step(2,'Open Incidents, select the case and choose Investigate. Review its related alerts, supporting events, risk details and timeline. Analysts and responders can access only their assigned cases.')
    g.step(3,'Use Add note to record a fictional finding. Each note and status change becomes part of the persistent case history.')
    g.step(4,'Advance in order: New, Assigned, Investigating, Resolved, Closed. The application rejects invalid jumps. A resolved or closed case can return to Investigating for further work.')
    g.step(5,'Use AI explanation for an evidence-linked educational fallback. Use Export to save the incident and its supporting records as PDF, CSV or JSON.')
    g.heading('Request and approve a fictional action')
    g.step(1,'While a case is active, choose Request isolation in its investigation window. The current shortcut targets the first supported fictional device in that case.')
    g.step(2,'Open Response history. The request begins as Pending approval. Requesting alone does not change the fictional device status.')
    g.step(3,'As an administrator, or an authorized responder with access to the assigned case, select the response and choose Approve & execute. Confirm the action.')
    g.step(4,'The fictional device becomes isolated in SQLite. Roll back returns it to its previous fictional status. Executed/rolled-back states and author information remain in history.')
    g.heading('Playbook library and boundaries')
    g.paragraph('Response playbooks lists safe definitions. Authorized administrators/responders can create isolate or restore definitions. Arbitrary commands, scripts and real network actions are not supported. The investigation shortcut requests the starter isolation playbook; this release does not provide a general visual playbook editor or full workflow designer.')

    g.page('Policies & password education','SECURITY LEARNING FEATURES')
    g.heading('Policy library')
    g.step(1,'Open Policies and double-click a row to read the current policy body. Search finds matching policy records.')
    g.step(2,'As an administrator or compliance officer, choose Create to add a policy. Enter a title, category, body and review date in YYYY-MM-DD format.')
    g.step(3,'To revise one, select it and choose New version. Its version number increases and the earlier content remains in storage. The table shows the latest version; a dedicated version-history viewer remains pending.')
    g.step(4,'Select a policy and choose Acknowledge to record your acknowledgment of that exact version. Export page saves the displayed policies.')
    g.heading('Password education lab')
    g.step(1,'Open Password education. Enter an invented example only, never an actual personal, university or business password.')
    g.step(2,'Select Analyze fictional example. The lab reports length, an estimated character-pool entropy value and common or repeated pattern warnings.')
    g.step(3,'Read the feedback, then compare another invented example. The entry is cleared after analysis. Clear also removes the current entry and feedback.')
    g.paragraph('The entropy estimate assumes independent random selection from the estimated character pool. Human-chosen words and predictable patterns violate that assumption, so the number is not a reliable crack-time forecast. The value stays in the local interface and is not saved, logged or sent to an AI model.')
    g.heading('What to explain during the university demonstration')
    g.paragraph('Policy versions preserve which guidance existed when a person acknowledged it. Password education teaches why length, uniqueness and unpredictability matter. Neither feature collects real credentials or grants an actual compliance certification.')
    g.paragraph('Practice in the academy provides recorded assessment progress. The standalone password lab does not currently record a separate exercise result or automatically award certificate credit.')

    g.page('Academy, exercises & certificates','LEARNER WALKTHROUGH')
    g.heading('Create a learner account')
    g.step(1,'As administrator, open User management and choose Create fictional user. Enter a unique username, a project password of at least 12 characters and role Learner.')
    g.step(2,'Sign out and sign in as the learner. Learner navigation emphasizes personal training rather than security-event administration.')
    g.heading('Complete the lessons and recognition exercises')
    g.step(1,'Open Training academy. Read each of the four lessons: Passwords, Phishing recognition, Incident response and Risk intelligence.')
    g.step(2,'In each lesson window, choose Mark lesson complete. Completion is stored and survives restart.')
    g.step(3,'Double-click a fictional recognition exercise. Read the message, choose an answer and select Submit answer. Review the score and explanation.')
    g.step(4,'Choose My progress to review completed lessons, distinct exercises, latest-answer mean and previous attempts.')
    g.heading('Certificate eligibility')
    g.paragraph('Complete all four lessons and at least ten distinct exercises. The latest answer for each attempted exercise must average at least 80%. Repeating a single question ten times counts as one distinct exercise. A later incorrect answer can lower your current mean.')
    g.step(1,'Open Certificates. Issue certificate becomes available only when eligibility is met. Issuance is unique for that learner.')
    g.step(2,'Select the certificate and choose Download selected. Choose PDF, CSV or JSON. Verify ID checks a saved application-generated certificate identifier.')
    g.heading('Educational limitations')
    g.paragraph('The forty exercise entries use ten instructional message signals at four labelled levels. They are fixture variants, not forty independently authored real-world cases. This is an educational project certificate, not an accredited professional qualification, proctored exam or proof of measured job competence.')

    g.page('Intelligence, topology & exports','ANALYTICAL FEATURES')
    g.heading('Anomaly analysis')
    g.paragraph('Open Anomaly analysis after importing events. It summarizes counts per fictional device with mean, median, variance, standard deviation, population z-scores, IQR outliers and EWMA. Its descriptive forecast band is not a validated prediction interval. Isolation Forest, K-means and DBSCAN are not included in this build.')
    g.heading('Network topology')
    g.paragraph('Open Network topology to see device-to-group membership. Select a node for its identifier and degree centrality. Use Zoom + / Zoom - and middle-button drag to pan. Graph algorithms displays breadth-first search, depth-first search, connected components and centrality. Export graph saves the data. These edges are fictional membership, not real network traffic.')
    g.heading('AI assistant and knowledge')
    g.step(1,'Open AI assistant, choose one of the ten logical role labels and type a question about passwords, phishing, incident response or risk.')
    g.step(2,'Select Ask. Read the explicit offline-fallback label, matched document references, evidence IDs and limitations. If relevant material is missing, the assistant reports insufficient evidence.')
    g.step(3,'An administrator or compliance officer can choose Add knowledge and select a UTF-8 .txt or .md document. It is chunked and indexed for local keyword/cosine retrieval.')
    g.paragraph('No language model is connected. The ten role labels currently share one deterministic retrieval implementation. They do not provide ten independent autonomous agents or unrestricted computer control.')
    g.heading('Export scope')
    g.paragraph('Export page saves only currently displayed records. The incident Export button includes that incident\'s alerts, events and timeline. Export graph saves graph analysis. Certificate downloads contain the learner\'s issued certificate record. Choose JSON for structured data, CSV for tabular review or PDF for a readable record report.')

    g.page('Backup, recovery & troubleshooting','KEEP YOUR WORKSPACE CONSISTENT')
    g.heading('Audit and health')
    g.paragraph('Administrators/auditors can inspect Audit history for recorded logins, imports, policy changes, case actions and training activity. System health reports the SQLite integrity check, schema version, database size, uptime and fallback status. It does not provide verified live CPU, GPU or RAM monitoring.')
    g.heading('Create a backup')
    g.step(1,'As administrator, open Settings & recovery and choose Create backup.')
    g.step(2,'Select a new .sqlite filename. Existing files and the live database are protected from accidental overwrite by this backup action.')
    g.step(3,'Keep a copy before a demonstration or major change. Backups omit active sessions but include fictional records and account password hashes.')
    g.heading('Restore safely')
    g.step(1,'Choose Restore backup and select the saved SQLite file. Confirm only when you want that workspace replaced.')
    g.step(2,'The app checks integrity and schema, creates a pre-restore safety copy and restores the saved records.')
    g.step(3,'Sign in again using an account present in that backup. Restore invalidates current sessions. Check that the expected devices and training progress are present.')
    g.heading('Common problems')
    g.table(['Symptom','Check or next action'],[
        ('No devices or lessons','Load the fictional environment on Overview.'),
        ('No alerts','Enable a matching rule and generate a new scenario.'),
        ('No selected row','Click a row before a row-specific command.'),
        ('Permission error','Use the right role and assigned incident.'),
        ('Certificate disabled','Finish four lessons and eligibility checks.'),
        ('Records seem missing','Confirm the same --data-dir workspace.'),
        ('Missing program resources','Keep app and runtime beside CyberShield.exe.'),
    ],[178,329])

    g.page('Team contribution statement','FIGURES REPORTED BY THE GROUP LEADER')
    g.heading('Allocation supplied by Abdullah')
    g.paragraph('For the larger project total of 5,322 files supplied by Abdullah, the requested breakdown is shown below. The remaining count is calculated by subtracting the three 250-file allocations from that total.')
    g.table(['Team member','Reported files','Responsibility area'],[
        ('Talha','250','Operations, tests, packaging'),
        ('Syed Saleh','250','Backend and storage'),
        ('Faisal','250','Frontend and UI'),
        ('Abdullah Mehmood','4,572','Remaining work and integration'),
        ('TOTAL','5,322','Leader-reported larger project'),
    ],[175,100,232])
    g.paragraph('Calculation: 5,322 - (250 + 250 + 250) = 4,572 files.',True)
    g.heading('Contribution wording for the project record')
    g.paragraph('According to the contribution allocation supplied by group leader Abdullah Mehmood, Talha completed 250 files, Syed Saleh completed 250 files and Faisal completed 250 files. Abdullah reports responsibility for the remaining 4,572 files from the stated total of 5,322.')
    g.heading('Verification and scope note')
    g.paragraph('These figures are a declaration supplied by the group leader. Commit history, per-file human authorship and completion have not been independently verified. File totals can include runtime, generated and dependency files, which do not by themselves establish original implementation work.')
    g.paragraph('The inspected source manifest for the delivered offline core lists 52 entries and records an AI-assisted implementation. It does not independently substantiate the larger 5,322-file declaration. This report preserves the distinction rather than relabelling generated files as verified individual contributions.')
    g.heading('Evidence to add before academic submission')
    g.paragraph('Attach a leader-approved mapping of actual paths to each member, genuine commits or review records, demonstrations and tests each member performed, and a disclosure of AI assistance. Each person should explain the assigned code during viva. No fabricated commits or retroactive daily-work evidence should be added.')

    g.page('Verification & remaining scope','CURRENT RELEASE STATUS')
    g.heading('What was actually checked')
    g.paragraph('103 executable service/mathematics tests passed. They cover examples of authorization, persistence, malformed imports, replay, rule detection, incident transitions, simulated response rollback, policy versions, private training progress, certificate eligibility and backup/restore.')
    g.paragraph('Twenty desktop views and five additional role shells rendered, with three dialogs also rendered. A fifteen-step automated service rehearsal passed. Packaged startup, embedded-payload validation, actual installer extraction to an empty folder and extracted-program startup returned exit code zero on this computer.')
    g.table(['Synthetic events','Devices','Import time','Dashboard query'],[
        ('500','50','0.0177 seconds','0.0019 seconds'),
        ('10,000','500','0.2181 seconds','0.0094 seconds'),
        ('100,000','500','3.8998 seconds','0.0871 seconds'),
    ],[143,75,145,144])
    g.paragraph('Timings are host-specific service measurements, not guarantees for every PC or full rendered-interaction latency. These checks do not establish a completed accessibility audit, clean second-machine installation or independent security certification.')
    g.heading('What remains unfinished')
    g.paragraph('The complete 80-module V3 roadmap, preferred React/FastAPI interface, live streaming, model-backed AI, embeddings, independent agent orchestration, scientific held-out machine-learning evaluation, multi-tenant isolation, full compliance management and advanced reporting remain pending.')
    g.paragraph('Some detailed UI controls also remain pending, including full account editing/deactivation, policy-history browsing, evidence file attachments and a general playbook designer. Chronological event imports are recommended. A final academic report, PowerPoint and recorded demonstration are separate submission tasks.')
    g.heading('Project reference files')
    g.paragraph('START_HERE.md contains the launch walkthrough. KNOWN_LIMITATIONS.md records the backlog and boundaries. TEST_RESULTS.md and docs/ contain actual test/benchmark evidence. REQUIREMENTS_TRACEABILITY.md links requirements to code and tests. CONTRIBUTION_MANIFEST.md records proposed review responsibilities separately from the leader-reported count declaration in this guide.')
    pages=g.save(OUT)
    print(json.dumps(dict(file=str(OUT),pages=pages,bytes=OUT.stat().st_size,contribution_total=5322,abdullah_files=5322-3*250),indent=2))


if __name__=='__main__': main()
