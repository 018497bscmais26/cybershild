"""Reproducible, explicitly fictional data only."""
import random
from datetime import datetime, timezone, timedelta

ROLES = ('Administrator', 'Security analyst', 'Incident responder', 'Compliance officer', 'Learner', 'Auditor')
CATEGORIES = ('heartbeat', 'login_success', 'login_failure', 'policy_violation', 'service_failure', 'configuration_change')
AGENTS = ('Detection analysis', 'Event correlation', 'Anomaly analysis', 'Risk assessment', 'Investigation assistant', 'Compliance assistant', 'Reporting assistant', 'Evidence verification', 'Cybersecurity tutor', 'Training assessment')
LESSONS = [
    ('Passwords', 'Use a unique long passphrase. Length helps, but entropy estimates assume random selection. Never enter a real credential in an educational tool.'),
    ('Phishing recognition', 'Check the actual sender domain, urgency, requests for credentials and unexpected attachments. Verify through a separately known channel. All examples here use reserved .invalid domains.'),
    ('Incident response', 'Preserve evidence. Assign an investigator. Document findings. Approve simulated containment. Resolve and close with a recorded timeline.'),
    ('Risk intelligence', 'The project risk heuristic combines normalized severity, confidence, asset criticality, frequency and simulated impact. It is not a validated probability.'),
]


def devices(n=50):
    if not 1 <= n <= 500:
        raise ValueError('Device count must be 1–500')
    return [dict(id=f'SIM-{i:04}', name=f'Fictional workstation {i:03}', ip=f'192.0.2.{i}' if i < 255 else f'198.51.100.{i-254}', os=('Windows', 'Linux', 'macOS')[i % 3], group=('Research', 'Academy', 'Operations')[i % 3], owner=f'Fictional team {i % 8}', criticality=round(.2+(i % 9)/10, 1), status='active') for i in range(1, n+1)]


def events(n=500, device_count=50, seed=42, scenario=False, run='demo'):
    if not 1 <= n <= 100000 or not 1 <= device_count <= 500:
        raise ValueError('Dataset bounds exceeded')
    rng = random.Random(seed)
    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for i in range(n):
        suspicious = scenario or i % 100 < 8
        yield dict(id=f'{run}-{seed}-{i}', timestamp=(base + timedelta(seconds=i*4)).isoformat(), device_id='SIM-0001' if suspicious else f'SIM-{rng.randint(1, device_count):04}', category='login_failure' if suspicious else rng.choice(('heartbeat', 'login_success')), severity=4 if suspicious else 1, actor='fictional-user', synthetic=True, attributes={'expected_suspicious': suspicious})


def exercises():
    # Forty authored variants across different signals. Keys remain server-side.
    signals = [
        ('urgent credential request', 'Urgent: send your password to verify@support.invalid.', 1, 'Credential requests and urgency are suspicious.'),
        ('known class notice', 'Class schedule is available in your usual student portal. No action or attachment.', 0, 'This fictional message has no credential request, link or urgency. Context still matters.'),
        ('unexpected attachment', 'Open the unexpected invoice attachment to avoid immediate suspension.', 1, 'Unexpected attachments and threats of suspension require independent verification.'),
        ('routine maintenance', 'Planned fictional maintenance: Sunday. Contact your usual help desk with questions.', 0, 'Routine information without a credential request has fewer phishing indicators.'),
        ('domain mismatch', 'Campus notice from payroll@unrelated.invalid asks you to confirm your login.', 1, 'The unrelated domain and login request are warning signs.'),
        ('prize pressure', 'Claim a surprise scholarship immediately by sending account credentials.', 1, 'Prizes plus requests for secrets are a strong warning sign.'),
        ('verification advice', 'Never share a password. Visit your bookmarked portal for account notices.', 0, 'Independent access via a known bookmark avoids message-supplied links.'),
        ('unusual payment', 'The fictional dean urgently requests gift cards; do not call to confirm.', 1, 'Unusual payment and discouraging verification indicate social engineering.'),
        ('password principle', 'A unique long passphrase is preferable to reusing one short password.', 0, 'Unique long passphrases reduce reuse risk; use a password manager where appropriate.'),
        ('MFA secret request', 'Send the one-time login code to this message sender immediately.', 1, 'One-time codes are secrets. Never disclose them to a message sender.'),
    ]
    return [dict(id=f'EX-{i+1:03}', title=f'{("Beginner", "Intermediate", "Advanced", "Review")[i//10]} • {signals[i%10][0]}', prompt=f'FICTIONAL EXERCISE {i+1}: '+signals[i%10][1], options=['No obvious phishing indicator', 'Suspicious: verify independently'], answer=signals[i%10][2], explanation=signals[i%10][3], difficulty=1+i//10) for i in range(40)]
