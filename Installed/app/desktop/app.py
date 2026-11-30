import json
import math
import os
from pathlib import Path
import secrets
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog

from backend.service import Service, now
from backend import data
from backend.reporting import export_records, pdf_document
from backend.intelligence import risk_score

BG = '#0c1323'
PANEL = '#141f33'
TEXT = '#e6edf8'
MUTED = '#92a3bd'
ACCENT = '#51dbb7'


class App:
    def __init__(self, root, service):
        self.root, self.service, self.token = root, service, None
        self.current_page, self.page_number = 'Overview', 0
        root.title('CyberShield AI V3 — Educational Security Simulator')
        root.geometry('1280x820')
        root.minsize(950, 650)
        root.configure(bg=BG)
        root.option_add('*Font', ('Segoe UI', 10))
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure('.', background=PANEL, foreground=TEXT, fieldbackground=BG, bordercolor='#293a54', lightcolor=PANEL, darkcolor=PANEL)
        style.configure('TFrame', background=BG)
        style.configure('TLabel', background=BG, foreground=TEXT)
        style.configure('TButton', padding=(12, 8), background='#20314b', foreground=TEXT, borderwidth=0)
        style.map('TButton', background=[('active', '#304a67'), ('disabled', '#172032')], foreground=[('disabled', '#748198')])
        style.configure('Accent.TButton', background='#146e60', foreground='white')
        style.configure('TEntry', padding=8, insertcolor=TEXT)
        style.configure('TCombobox', padding=7, arrowsize=16)
        style.configure('Treeview', background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=32, borderwidth=0)
        style.configure('Treeview.Heading', background='#23334d', foreground=TEXT, padding=10)
        style.map('Treeview', background=[('selected', '#215a67')])
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.login_screen()

    def safe(self, fn):
        def wrapped(*args):
            try:
                return fn(*args)
            except (ValueError, PermissionError, sqlite3.Error, OSError, json.JSONDecodeError) as exc:
                messagebox.showerror('CyberShield', str(exc), parent=self.root)
                return None
        return wrapped

    def clear(self, widget=None):
        for child in (widget or self.root).winfo_children():
            child.destroy()

    def label(self, parent, text, size=11, color=TEXT, **pack):
        widget = tk.Label(parent, text=text, bg=parent.cget('background'), fg=color, font=('Segoe UI', size), anchor='w', justify='left', wraplength=900)
        widget.pack(**(pack or dict(anchor='w', pady=5)))
        return widget

    def button(self, parent, text, fn, accent=False, **pack):
        button = ttk.Button(parent, text=text, command=self.safe(fn), style='Accent.TButton' if accent else 'TButton')
        button.pack(**(pack or dict(side='left', padx=(0, 8), pady=5)))
        return button

    def login_screen(self):
        self.clear()
        panel = tk.Frame(self.root, bg=PANEL, padx=45, pady=38)
        panel.place(relx=.5, rely=.5, anchor='center', width=520)
        self.label(panel, '◈  CYBERSHIELD', 26, ACCENT)
        self.label(panel, 'AI V3 / Security operations academy', 13)
        self.label(panel, 'FICTIONAL SIMULATION • Offline desktop edition', 10, MUTED)
        setup = self.service.setup_needed()
        self.label(panel, 'Create your administrator' if setup else 'Welcome back', 18, pady=(25, 10))
        self.label(panel, 'Username (3–60 letters, digits, dots, underscores or hyphens)', 9, MUTED)
        username = ttk.Entry(panel)
        username.pack(fill='x')
        self.label(panel, 'Password (minimum 12 characters for new accounts)', 9, MUTED)
        password = ttk.Entry(panel, show='•')
        password.pack(fill='x', pady=(0, 15))
        def submit():
            if setup:
                self.service.setup(username.get(), password.get())
            self.token = self.service.login(username.get(), password.get())
            password.delete(0, 'end')
            self.shell()
        ttk.Button(panel, text='Create administrator & enter' if setup else 'Sign in', command=self.safe(submit), style='Accent.TButton').pack(fill='x')
        password.bind('<Return>', self.safe(lambda e: submit()))
        self.label(panel, 'No default password. Real passwords entered for login are hashed; never use your personal account password.', 9, MUTED, pady=(15, 0))
        for child in panel.winfo_children():
            if isinstance(child, tk.Label):
                child.configure(wraplength=420)
        username.focus_set()

    def shell(self):
        self.clear()
        self.user = self.service.user(self.token)
        sidebar = tk.Frame(self.root, bg=PANEL, width=220)
        sidebar.pack(side='left', fill='y')
        sidebar.pack_propagate(False)
        self.label(sidebar, '◈ CYBERSHIELD', 18, ACCENT, padx=15, pady=(20, 0))
        self.label(sidebar, 'SECURITY OPERATIONS / V3', 8, MUTED, padx=18, pady=(0, 18))
        role = self.user['role']
        pages = ['Overview']
        if role in ('Administrator', 'Security analyst', 'Incident responder', 'Auditor'):
            pages += ['Devices', 'Events', 'Alerts', 'Incidents', 'Network topology']
        if role in ('Administrator', 'Security analyst', 'Auditor'):
            pages += ['Detection rules', 'Anomaly analysis', 'Risk intelligence']
        if role in ('Administrator', 'Security analyst', 'Incident responder', 'Auditor'):
            pages += ['Response playbooks', 'Response history']
        pages += ['Policies', 'Training academy', 'Password education', 'Certificates', 'AI assistant']
        if role in ('Administrator', 'Auditor'):
            pages += ['Audit history']
        if role == 'Administrator':
            pages += ['User management']
        pages += ['System health', 'Settings & recovery']
        # Scrollable navigation keeps every destination accessible in smaller windows.
        nav_canvas = tk.Canvas(sidebar, bg=PANEL, highlightthickness=0)
        nav_scroll = ttk.Scrollbar(sidebar, command=nav_canvas.yview)
        nav_scroll.pack(side='right', fill='y')
        nav_canvas.pack(fill='both', expand=True)
        nav_canvas.configure(yscrollcommand=nav_scroll.set)
        nav = tk.Frame(nav_canvas, bg=PANEL)
        nav_canvas.create_window((0, 0), window=nav, anchor='nw')
        nav.bind('<Configure>', lambda e: nav_canvas.configure(scrollregion=nav_canvas.bbox('all')))
        for page in pages:
            ttk.Button(nav, text=page, command=self.safe(lambda p=page: self.show(p)), width=24).pack(fill='x', padx=8, pady=2)
        footer = tk.Frame(sidebar, bg=PANEL, padx=15, pady=12)
        footer.pack(fill='x')
        self.label(footer, self.user['username']+'\n'+role, 9, MUTED)
        self.button(footer, 'Sign out', self.logout)
        main = tk.Frame(self.root, bg=BG)
        main.pack(side='left', fill='both', expand=True)
        banner = tk.Frame(main, bg='#12382f', padx=22, pady=9)
        banner.pack(fill='x')
        self.label(banner, 'SIMULATION ONLY  /  Every device, security event and response is fictional.', 10, ACCENT)
        heading = tk.Frame(main, bg=BG, padx=24, pady=12)
        heading.pack(fill='x')
        self.heading = self.label(heading, '', 24)
        self.status = self.label(heading, 'Local workspace • Persistent SQLite • No paid services', 10, MUTED)
        self.body = tk.Frame(main, bg=BG, padx=24, pady=8)
        self.body.pack(fill='both', expand=True)
        self.show('Overview')

    def logout(self):
        self.service.logout(self.token)
        self.token = None
        self.login_screen()

    def show(self, page):
        self.service.user(self.token)
        if page != self.current_page:
            self.page_number = 0
        self.current_page = page
        self.heading.config(text=page)
        self.clear(self.body)
        self.toolbar = tk.Frame(self.body, bg=BG)
        self.toolbar.pack(fill='x', pady=(0, 10))
        routes = {'Overview': self.overview, 'Devices': self.devices, 'Events': self.events, 'Alerts': self.alerts, 'Incidents': self.incidents, 'Network topology': self.network, 'Detection rules': self.rules, 'Anomaly analysis': self.anomalies, 'Risk intelligence': self.risk, 'Response playbooks': self.playbooks, 'Response history': self.responses, 'Policies': self.policies, 'Training academy': self.training, 'Password education': self.password_lab, 'Certificates': self.certificates, 'AI assistant': self.assistant, 'Audit history': lambda: self.records('audit'), 'User management': self.users, 'System health': self.health, 'Settings & recovery': self.settings}
        routes[page]()

    def text_view(self, text, parent=None):
        frame = tk.Frame(parent or self.body, bg=BG)
        frame.pack(fill='both', expand=True, pady=8)
        widget = tk.Text(frame, bg=PANEL, fg=TEXT, insertbackground=TEXT, wrap='word', relief='flat', padx=15, pady=15, font=('Consolas', 10))
        scrollbar = ttk.Scrollbar(frame, command=widget.yview)
        scrollbar.pack(side='right', fill='y')
        widget.pack(fill='both', expand=True)
        widget.configure(yscrollcommand=scrollbar.set)
        widget.insert('1.0', text)
        widget.configure(state='disabled')
        return widget

    def detail(self, title, content):
        popup = tk.Toplevel(self.root)
        popup.title(title)
        popup.geometry('900x650')
        popup.configure(bg=BG)
        self.text_view(json.dumps(content, indent=2, ensure_ascii=False) if not isinstance(content, str) else content, popup)

    def form(self, title, fields, callback):
        popup = tk.Toplevel(self.root)
        popup.title(title)
        popup.configure(bg=BG, padx=25, pady=18)
        popup.transient(self.root)
        entries = {}
        for label, default, choices in fields:
            self.label(popup, label, 10, MUTED)
            if choices:
                entry = ttk.Combobox(popup, values=choices, state='readonly', width=64)
                entry.set(str(default))
            else:
                entry = ttk.Entry(popup, width=67, show='•' if 'Password' in label else '')
                entry.insert(0, str(default))
            entry.pack(fill='x', pady=(0, 5))
            entries[label] = entry
        def submit():
            callback({label: widget.get() for label, widget in entries.items()})
            popup.destroy()
            self.show(self.current_page)
        self.button(popup, 'Save', submit, True, pady=12)
        popup.bind('<Escape>', lambda e: popup.destroy())
        popup.grab_set()
        next(iter(entries.values())).focus_set()

    def table(self, records, columns, on_open=None):
        self.table_records = records
        frame = tk.Frame(self.body, bg=BG)
        frame.pack(fill='both', expand=True)
        tree = ttk.Treeview(frame, columns=columns, show='headings', selectmode='browse')
        for column in columns:
            tree.heading(column, text=column.replace('_', ' ').title())
            tree.column(column, width=140, minwidth=95, stretch=True)
        for i, record in enumerate(records):
            tree.insert('', 'end', iid=str(i), values=[str(record.get(c, ''))[:250] for c in columns])
        vertical = ttk.Scrollbar(frame, command=tree.yview)
        horizontal = ttk.Scrollbar(frame, orient='horizontal', command=tree.xview)
        tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        vertical.pack(side='right', fill='y')
        horizontal.pack(side='bottom', fill='x')
        tree.pack(fill='both', expand=True)
        self.tree = tree
        def open_selected(event=None):
            record = self.selected()
            if on_open:
                on_open(record)
            else:
                self.detail('Record details', record)
        tree.bind('<Double-1>', self.safe(open_selected))
        tree.bind('<Return>', self.safe(open_selected))
        if not records:
            self.label(self.body, 'No matching records. Load demonstration data or create a record.', 10, MUTED)
        return tree

    def selected(self):
        selection = self.tree.selection()
        if not selection:
            raise ValueError('Select a row first')
        return self.table_records[int(selection[0])]

    def records(self, resource, columns=None, on_open=None):
        search = ttk.Entry(self.toolbar, width=24)
        search.pack(side='left', padx=6)
        def load(reset=True):
            if reset:
                self.page_number = 0
            records = self.service.list_records(self.token, resource, search.get(), limit=100, offset=100*self.page_number)
            for item in self.tree.get_children():
                self.tree.delete(item)
            self.table_records = records
            for i, record in enumerate(records):
                self.tree.insert('', 'end', iid=str(i), values=[str(record.get(c, ''))[:250] for c in cols])
            self.status.config(text=f'Page {self.page_number+1} • {len(records)} rows shown • Double-click or Enter for details')
        self.button(self.toolbar, 'Search', load)
        search.bind('<Return>', self.safe(lambda e: load()))
        def step(delta):
            self.page_number = max(0, self.page_number+delta)
            load(False)
        self.button(self.toolbar, '‹', lambda: step(-1))
        self.button(self.toolbar, '›', lambda: step(1))
        records = self.service.list_records(self.token, resource, limit=100, offset=self.page_number*100)
        cols = columns or list(records[0]) if records else columns or ['id']
        self.button(self.toolbar, 'Export page', lambda: self.export(resource.title(), self.table_records))
        self.table(records, cols, on_open)

    def export(self, title, records):
        path = filedialog.asksaveasfilename(parent=self.root, title=title, defaultextension='.pdf', filetypes=[('PDF', '*.pdf'), ('CSV', '*.csv'), ('JSON', '*.json')])
        if path:
            export_records(path, title, records)
            messagebox.showinfo('Export saved', path, parent=self.root)

    def overview(self):
        if self.user['role'] == 'Learner':
            self.text_view(json.dumps(self.service.progress(self.token), indent=2))
            self.button(self.toolbar, 'Open academy', lambda: self.show('Training academy'), True)
            return
        if self.user['role'] == 'Administrator':
            self.button(self.toolbar, 'Load 50 fictional devices & academy', lambda: self.load_demo(), True)
            self.button(self.toolbar, 'Generate 500 events', lambda: self.generate(500))
        self.button(self.toolbar, 'Refresh', lambda: self.show('Overview'))
        overview = self.service.overview(self.token)
        cards = tk.Frame(self.body, bg=BG)
        cards.pack(fill='x')
        for i, (key, value) in enumerate(overview['counts'].items()):
            card = tk.Frame(cards, bg=PANEL, padx=14, pady=14)
            card.grid(row=0, column=i, sticky='nsew', padx=(0, 10))
            cards.columnconfigure(i, weight=1)
            self.label(card, str(value), 27, ACCENT)
            self.label(card, key.replace('_', ' ').upper(), 8, MUTED)
        self.label(self.body, 'Event distribution by severity', 14, pady=(24, 8))
        chart = tk.Canvas(self.body, bg=PANEL, height=180, highlightthickness=0)
        chart.pack(fill='x')
        severity = overview['severities']
        maximum = max([x['count'] for x in severity] or [1])
        for i, row in enumerate(severity):
            x, height = 55+i*155, 115*row['count']/maximum
            chart.create_rectangle(x, 145-height, x+90, 145, fill=ACCENT if row['severity'] < 3 else '#f1ae6d', outline='')
            chart.create_text(x+45, 160, text=f"Severity {row['severity']} · {row['count']}", fill=TEXT)
        if not severity:
            chart.create_text(300, 90, text='Import synthetic events to see measured statistics.', fill=MUTED)
        self.label(self.body, 'Recent synthetic event volume / UTC hour', 14, pady=(20, 8))
        self.table(overview['volume'], ['hour', 'count'])

    def load_demo(self):
        result = self.service.seed(self.token)
        self.show('Overview')
        messagebox.showinfo('Fictional environment ready', f"{result['devices']} devices and {result['exercises']} exercises. Generate events next.")

    def generate(self, n=500, scenario=False):
        self.root.config(cursor='watch')
        self.root.update_idletasks()
        try:
            records = data.events(n, scenario=scenario, run='run-'+secrets.token_hex(4))
            result = self.service.import_events(self.token, records)
        finally:
            self.root.config(cursor='')
        self.show(self.current_page)
        self.detail('Import result', result)

    def devices(self):
        if self.user['role'] in ('Administrator', 'Security analyst'):
            self.button(self.toolbar, 'Register', lambda: self.device_form())
            self.button(self.toolbar, 'Edit', lambda: self.device_form(self.selected()))
            self.button(self.toolbar, 'Delete', self.delete_device)
        self.records('devices', ['id', 'name', 'ip', 'os', 'group_name', 'criticality', 'status'])

    def device_form(self, device=None):
        d = device or dict(id='SIM-'+secrets.token_hex(3), name='Fictional workstation', ip='203.0.113.10', os='Windows', group_name='Academy', owner='Fictional team', criticality=.5, status='active')
        fields = [(k, d[k], ('Windows', 'Linux', 'macOS', 'Other') if k=='os' else ('active','isolated','offline') if k=='status' else None) for k in d if k in ('id','name','ip','os','group_name','owner','criticality','status')]
        def save(values):
            if device and values['id'] != device['id']:
                raise ValueError('A device ID cannot be changed during editing')
            self.service.save_device(self.token, values, editing=bool(device))
        self.form('Fictional device', fields, save)

    def delete_device(self):
        identifier = self.selected()['id']
        if messagebox.askyesno('Delete fictional device', 'Delete '+identifier+'? Devices referenced by evidence cannot be deleted.'):
            self.service.delete_device(self.token, identifier)
            self.show('Devices')

    def events(self):
        if self.user['role'] in ('Administrator', 'Security analyst'):
            self.button(self.toolbar, 'Import JSON/CSV', self.import_file)
            self.button(self.toolbar, 'Generate 500', lambda: self.generate())
            self.button(self.toolbar, 'Run login scenario', lambda: self.generate(8, True), True)
        self.records('events', ['id','timestamp','device_id','category','severity','actor'])

    def import_file(self):
        path = filedialog.askopenfilename(filetypes=[('Synthetic events', '*.json *.csv')])
        if path:
            self.detail('Import result', self.service.import_file(self.token, path))
            self.show('Events')

    def alerts(self):
        if self.user['role'] in ('Administrator', 'Security analyst', 'Incident responder'):
            self.button(self.toolbar, 'Create case', self.create_case, True)
        self.records('alerts', ['id','rule_id','device_id','first_seen','last_seen','hits','severity'])

    def create_case(self):
        alert = self.selected()
        users = self.service.list_users(self.token)
        eligible = [u for u in users if u['role'] in ('Administrator','Security analyst','Incident responder')]
        names = {u['username']:u['id'] for u in eligible}
        def submit(values):
            identifier = self.service.create_incident(self.token, values['Title'], [alert['id']], names[values['Assignee']])
            self.detail('Incident created', identifier)
        self.form('Create incident from alert', [('Title','Investigate '+alert['rule_id'],None), ('Assignee',self.user['username'],list(names))], submit)

    def incidents(self):
        self.button(self.toolbar, 'Investigate', lambda: self.investigate(self.selected()), True)
        self.records('incidents', ['id','title','status','severity','assignee','created'], self.investigate)

    def investigate(self, record):
        incident = self.service.incident(self.token, record['id'])
        popup = tk.Toplevel(self.root)
        popup.title('Investigation / '+incident['id'])
        popup.geometry('1000x740')
        popup.configure(bg=BG, padx=20, pady=15)
        self.label(popup, incident['title'], 20)
        self.label(popup, incident['id']+' / '+incident['status'], 10, MUTED)
        bar = tk.Frame(popup, bg=BG)
        bar.pack(fill='x')
        def refreshed(fn):
            fn()
            popup.destroy()
            self.show('Incidents')
        if self.user['role'] != 'Auditor':
            transitions = {'New':['Assigned'], 'Assigned':['Investigating'], 'Investigating':['Resolved'], 'Resolved':['Closed','Investigating'], 'Closed':['Investigating']}
            for state in transitions[incident['status']]:
                self.button(bar, state, lambda st=state: refreshed(lambda: self.service.update_incident(self.token, incident['id'], status=st)))
            def add_note():
                text = simpledialog.askstring('Analyst note','Enter a synthetic evidence note:', parent=popup)
                if text:
                    refreshed(lambda: self.service.update_incident(self.token, incident['id'], note=text))
            self.button(bar, 'Add note', add_note)
            if incident['events'] and incident['status'] not in ('Closed','Resolved'):
                def response():
                    identifier = self.service.request_response(self.token, incident['id'], incident['events'][0]['device_id'], 'PB-ISOLATE')
                    self.detail('Approval requested', identifier+'\nOpen Response history to approve the fictional action.')
                self.button(bar, 'Request isolation', response)
        self.button(bar, 'Export', lambda: self.export('Incident '+incident['id'], [incident]))
        self.button(bar, 'AI explanation', lambda: self.detail('Evidence-linked assistant', self.service.assistant(self.token, 'incident response preserve evidence', incident_id=incident['id'])))
        self.text_view(json.dumps(incident, indent=2, ensure_ascii=False), popup)

    def rules(self):
        if self.user['role'] != 'Auditor':
            self.button(self.toolbar, 'Create rule', lambda: self.rule_form())
            self.button(self.toolbar, 'Edit rule', lambda: self.rule_form(self.selected()))
            def toggle():
                record = self.selected().copy()
                record['enabled'] = not record['enabled']
                self.service.save_rule(self.token, record)
                self.show('Detection rules')
            self.button(self.toolbar, 'Enable / disable', toggle)
        self.records('rules', ['id','name','category','threshold','window_seconds','severity','enabled'])

    def rule_form(self, record=None):
        rule = record or dict(id='RULE-'+secrets.token_hex(3), name='Fictional activity threshold', category='login_failure', threshold=5, window_seconds=300, severity=4, enabled=1, pattern='')
        fields = [(key, value, data.CATEGORIES if key=='category' else ['0','1'] if key=='enabled' else None) for key,value in rule.items()]
        def save(values):
            values['enabled'] = values['enabled']=='1'
            self.service.save_rule(self.token, values)
        self.form('Detection rule (pattern is a literal substring)', fields, save)

    def playbooks(self):
        if self.user['role'] in ('Administrator', 'Incident responder'):
            def create():
                self.form('Create safe playbook', [('ID','PB-'+secrets.token_hex(3),None),('Name','Fictional isolation',None),('Action','isolate',['isolate','restore'])], lambda v: self.service.save_playbook(self.token,v['ID'],v['Name'],v['Action']))
            self.button(self.toolbar, 'Create', create)
        self.records('playbooks', ['id','name','action'])

    def responses(self):
        if self.user['role'] in ('Administrator','Incident responder'):
            def approve(rollback=False):
                response = self.selected()
                if messagebox.askyesno('Confirm simulated action','Approve '+('rollback' if rollback else 'execution')+' for '+response['device_id']+'? Only fictional records change.'):
                    self.service.approve_response(self.token,response['id'],rollback)
                    self.show('Response history')
            self.button(self.toolbar, 'Approve & execute', approve, True)
            self.button(self.toolbar, 'Roll back', lambda: approve(True))
        self.records('responses', ['id','incident_id','device_id','status','approved_by','timestamp'])

    def policies(self):
        if self.user['role'] in ('Administrator','Compliance officer'):
            def policy_form(existing=None):
                p = existing or dict(title='Fictional policy',category='Education',body='All operations must remain fictional.',review_date='2027-01-01')
                self.form('Versioned policy', [(k,p[k],None) for k in ('title','category','body','review_date')], lambda v: self.service.save_policy(self.token, **v, identifier=existing['id'] if existing else None))
            self.button(self.toolbar, 'Create', policy_form)
            self.button(self.toolbar, 'New version', lambda: policy_form(self.selected()))
        def acknowledge():
            p=self.selected()
            self.service.acknowledge_policy(self.token,p['id'],p['version'])
            messagebox.showinfo('Policy acknowledged',p['title'])
        self.button(self.toolbar,'Acknowledge',acknowledge)
        self.records('policies',['id','version','title','category','review_date'])

    def training(self):
        academy = self.service.training(self.token)
        self.button(self.toolbar,'My progress',lambda:self.detail('Training progress',self.service.progress(self.token)))
        self.button(self.toolbar,'Certificates',lambda:self.show('Certificates'))
        self.label(self.body,'Read all four lessons, then complete at least ten distinct exercises with an 80% latest-answer mean.',10,MUTED)
        lessons = tk.Frame(self.body,bg=BG)
        lessons.pack(fill='x',pady=8)
        for lesson in academy['lessons']:
            def open_lesson(record=lesson):
                popup=tk.Toplevel(self.root)
                popup.title(record['title'])
                popup.geometry('760x420')
                popup.configure(bg=BG,padx=20,pady=20)
                self.label(popup,record['title'],20)
                self.label(popup,record['body'],12,pady=20)
                def complete():
                    self.service.complete_lesson(self.token,record['id'])
                    popup.destroy()
                    self.show('Training academy')
                self.button(popup,'Mark lesson complete',complete,True)
            self.button(lessons,('✓ ' if lesson['completed'] else '')+lesson['title'],open_lesson)
        self.table(academy['exercises'],['id','title','difficulty'],self.exercise)

    def exercise(self, record):
        popup=tk.Toplevel(self.root)
        popup.title('Fictional recognition exercise')
        popup.geometry('780x430')
        popup.configure(bg=BG,padx=25,pady=25)
        self.label(popup,record['title'],18)
        self.label(popup,record['prompt'],12,pady=20)
        choice=tk.IntVar(value=-1)
        for i, option in enumerate(record['options']):
            tk.Radiobutton(popup,text=option,variable=choice,value=i,bg=BG,fg=TEXT,selectcolor=PANEL,activebackground=BG,activeforeground=ACCENT).pack(anchor='w',pady=7)
        def submit():
            result=self.service.attempt(self.token,record['id'],choice.get())
            messagebox.showinfo('Assessment feedback',str(result['score'])+'%\n'+result['explanation'],parent=popup)
            popup.destroy()
        self.button(popup,'Submit answer',submit,True,pady=20)

    def password_lab(self):
        self.label(self.body,'Fictional examples only. This field is evaluated locally and never saved, logged or sent to AI.',11,ACCENT)
        self.label(self.body,'A character-pool entropy estimate assumes independent uniform random selection. It overestimates human-chosen strings.',10,MUTED)
        example=ttk.Entry(self.body,width=60,show='•')
        example.pack(anchor='w',pady=15)
        result=self.label(self.body,'Type a fictional example above.',13)
        def evaluate():
            value=example.get()
            pool=(26 if any(c.islower() for c in value) else 0)+(26 if any(c.isupper() for c in value) else 0)+(10 if any(c.isdigit() for c in value) else 0)+(32 if any(not c.isalnum() for c in value) else 0)
            bits=len(value)*math.log2(pool) if pool else 0
            common=any(p in value.lower() for p in ('password','12345','qwerty','admin')) or len(set(value)) <= 2
            result.config(text=f'Length: {len(value)} | Pool estimate: {bits:.1f} bits\n'+('Common or repeated pattern detected. ' if common else '')+'Prefer unique long passphrases. No crack-time guarantee is provided.')
            example.delete(0,'end')
        self.button(self.toolbar,'Analyze fictional example',evaluate,True)
        self.button(self.toolbar,'Clear',lambda:(example.delete(0,'end'),result.config(text='Example cleared.')))
        self.text_view('Practice ideas\n\nCompare short repeated characters against a long invented passphrase.\n\nDo not reuse examples from this application as a real credential.\n\nCertificate credit comes from the academy lessons and assessed exercises.')

    def certificates(self):
        progress=self.service.progress(self.token)
        self.label(self.body,progress['criterion'],11,MUTED)
        self.label(self.body,f"Lessons {progress['completed_lessons']}/{progress['total_lessons']} · Distinct exercises {progress['assessed_exercises']} · Score {progress['score']}%",14)
        self.label(self.body,'EDUCATIONAL PROJECT CERTIFICATE • Not an accredited professional qualification.',10,ACCENT)
        def issue():
            self.service.certificate(self.token)
            self.show('Certificates')
        button=self.button(self.toolbar,'Issue certificate',issue,True)
        if not progress['eligible']:
            button.state(['disabled'])
        self.button(self.toolbar,'Download selected',lambda:self.export('Educational project certificate',[dict(**self.selected(),label='Educational project certificate, not accredited',learner=self.user['username'])]))
        def verify():
            identifier=simpledialog.askstring('Verify certificate','Certificate ID:')
            if identifier:
                self.detail('Certificate verification',self.service.verify_certificate(self.token,identifier))
        self.button(self.toolbar,'Verify ID',verify)
        self.table(progress['certificates'],['id','issued','eligibility_version'])

    def anomalies(self):
        result=self.service.analytics(self.token)
        self.button(self.toolbar,'Export',lambda:self.export('Synthetic activity analysis',[result]))
        self.text_view(json.dumps(result,indent=2))

    def risk(self):
        self.label(self.body,'Explainable project heuristic: R = 100 × (0.30S + 0.25C + 0.20A + 0.15F + 0.10I)',12,ACCENT)
        values={}
        for factor in ('severity','confidence','asset','frequency','impact'):
            row=tk.Frame(self.body,bg=BG)
            row.pack(fill='x',pady=6)
            self.label(row,factor.title(),11,side='left',padx=(0,20))
            value=tk.DoubleVar(value=.5)
            ttk.Scale(row,from_=0,to=1,variable=value).pack(side='left',fill='x',expand=True)
            values[factor]=value
        output=self.text_view('Move the inputs, then calculate. Inputs are normalized between zero and one.')
        def calculate():
            result=risk_score(**{k:v.get() for k,v in values.items()})
            output.configure(state='normal')
            output.delete('1.0','end')
            output.insert('1.0',json.dumps(result,indent=2))
            output.configure(state='disabled')
        self.button(self.toolbar,'Calculate contributions',calculate,True)

    def network(self):
        graph=self.service.graph(self.token)
        canvas=tk.Canvas(self.body,bg=PANEL,highlightthickness=0,scrollregion=(-1000,-1000,2000,2000))
        canvas.pack(fill='both',expand=True)
        positions={}
        nodes=graph['nodes']
        for i,node in enumerate(nodes):
            angle=2*math.pi*i/max(1,len(nodes))
            positions[node]=(450+290*math.cos(angle),300+250*math.sin(angle))
        for a,b in graph['edges']:
            canvas.create_line(*positions[a],*positions[b],fill='#34516a')
        for node,(x,y) in positions.items():
            tag='node:'+node
            canvas.create_oval(x-8,y-8,x+8,y+8,fill=ACCENT if node.startswith('SIM') else '#f1ae6d',outline='',tags=(tag,))
            canvas.create_text(x,y+18,text=node,fill=TEXT,font=('Segoe UI',8),tags=(tag,))
            canvas.tag_bind(tag,'<Button-1>',self.safe(lambda e,n=node:self.detail('Graph node',dict(id=n,degree_centrality=graph['degree_centrality'][n],meaning='Membership relationship only; no real network discovery'))))
        canvas.bind('<ButtonPress-2>',lambda e:canvas.scan_mark(e.x,e.y))
        canvas.bind('<B2-Motion>',lambda e:canvas.scan_dragto(e.x,e.y,gain=1))
        def zoom(factor):
            canvas.scale('all',450,300,factor,factor)
        self.button(self.toolbar,'Zoom +',lambda:zoom(1.2))
        self.button(self.toolbar,'Zoom −',lambda:zoom(1/1.2))
        self.button(self.toolbar,'Graph algorithms',lambda:self.detail('BFS / DFS / components / centrality',graph))
        self.button(self.toolbar,'Export graph',lambda:self.export('Fictional group topology',[graph]))
        self.label(self.body,'Select a node for details. Middle-button drag to pan. Relationships show fictional device groups.',9,MUTED)

    def assistant(self):
        self.label(self.body,'Ten logical roles share deterministic educational retrieval. No language model is connected.',11,ACCENT)
        agent=ttk.Combobox(self.toolbar,values=data.AGENTS,state='readonly',width=26)
        agent.set('Cybersecurity tutor')
        agent.pack(side='left',padx=5)
        query=ttk.Entry(self.body)
        query.pack(fill='x',pady=10)
        output=self.text_view('Ask about passwords, phishing, incident response or risk intelligence. Returned citations refer to local educational documents.')
        def ask():
            result=self.service.assistant(self.token,query.get(),agent.get())
            output.configure(state='normal')
            output.delete('1.0','end')
            output.insert('1.0',json.dumps(result,indent=2,ensure_ascii=False))
            output.configure(state='disabled')
        self.button(self.toolbar,'Ask',ask,True)
        if self.user['role'] in ('Administrator','Compliance officer'):
            def add():
                path=filedialog.askopenfilename(filetypes=[('Text document','*.txt *.md')])
                if path:
                    text=Path(path).read_text(encoding='utf-8')
                    ids=self.service.add_knowledge(self.token,Path(path).name,text)
                    self.detail('Knowledge added',ids)
            self.button(self.toolbar,'Add knowledge',add)

    def users(self):
        self.button(self.toolbar,'Create fictional user',lambda:self.form('User account',[('Username','',None),('Password','',None),('Role','Learner',data.ROLES)],lambda v:self.service.create_user(self.token,v['Username'],v['Password'],v['Role'])),True)
        self.table(self.service.list_users(self.token),['id','username','role','active'])

    def health(self):
        self.button(self.toolbar,'Refresh',lambda:self.show('System health'))
        self.text_view(json.dumps(self.service.health(self.token),indent=2))

    def settings(self):
        self.label(self.body,'Local workspace',18)
        self.label(self.body,str(self.service.path),10,MUTED)
        self.label(self.body,'Backups contain fictional records and account hashes. Sessions are omitted. Restore signs everyone out and creates a safety copy.',11)
        if self.user['role']=='Administrator':
            def backup():
                path=filedialog.asksaveasfilename(defaultextension='.sqlite',initialfile='CyberShield-backup.sqlite')
                if path:
                    self.service.backup(self.token,path)
                    messagebox.showinfo('Backup complete',path)
            def restore():
                path=filedialog.askopenfilename(filetypes=[('CyberShield backup','*.sqlite')])
                if path and messagebox.askyesno('Restore backup','Replace this fictional workspace with the selected backup? A pre-restore safety copy will be created.'):
                    safety=self.service.restore(self.token,path)
                    self.token=None
                    self.login_screen()
                    messagebox.showinfo('Restore complete','Sign in again. Safety copy: '+safety)
            self.button(self.toolbar,'Create backup',backup)
            self.button(self.toolbar,'Restore backup',restore)
        def feedback():
            text=simpledialog.askstring('Project feedback','What worked or needs improvement?')
            if text:
                self.service.feedback(self.token,text)
                messagebox.showinfo('Feedback saved','Your feedback is saved locally for the project administrator.')
        self.button(self.toolbar,'Save feedback',feedback)
        self.text_view('OFFLINE EDITION\n\nEssential workflows use the bundled Python runtime, Tk and SQLite.\n\nNo external hosts are contacted. No device discovery or real response commands exist.\n\nAI: deterministic retrieval fallback. Ollama streaming, machine learning libraries and enterprise features remain pending.\n\nUse RUN_TESTS.bat to reproduce the automated checks. See KNOWN_LIMITATIONS.md for the current acceptance gaps.')

    def close(self):
        self.service.close()
        self.root.destroy()


def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--data-dir',type=Path)
    parser.add_argument('--smoke-test',action='store_true')
    args=parser.parse_args()
    directory=args.data_dir or Path(os.environ.get('LOCALAPPDATA',Path.home()))/'CyberShieldAIv3'
    service=Service(directory/'cybershield.sqlite')
    root=tk.Tk()
    app=App(root,service)
    if args.smoke_test:
        root.after(700,app.close)
    root.mainloop()
