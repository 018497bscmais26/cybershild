# Security model

All response execution changes SQLite device status only. Playbook actions are limited to isolate/restore. The service has no shell or network execution interface. IP validation accepts only IPv4 documentation ranges. Users must import fictional data.

Account hashes use PBKDF2-HMAC-SHA256 with 240,000 iterations and random 16-byte salts. Session tokens use 32 random bytes, store only SHA256 digests, expire after eight hours and revoke on logout/restore. Five failed login attempts block the username for five minutes. New passwords require at least twelve characters. The password education field never reaches the service or storage.

Administrator controls setup, user creation, backup and restore. Analysts manage fictional devices/rules and their assigned cases. Responders approve simulated playbooks only for cases they can access. Compliance officers write policies and knowledge. Learners access their own attempts/progress and cannot read security events. Auditors inspect permitted security records and audits without mutation. Service checks enforce restrictions even if a hidden UI action is invoked directly.

SQLite parameterized SQL protects dynamic values. Table names come from a fixed allowlist. CSV export prefixes formula-like content with a quote. Report text escapes PDF string delimiters. No public listener is started. Installer extraction rejects archive paths outside the selected empty directory.

Local filesystem access is outside these authorization guarantees. Database encryption, tamper-evident audit chains, code signing, penetration testing, concurrent-user load testing and formal security review remain pending. Never expose a future API without reviewing its own authentication, rate limits, request sizes, origin checks and port binding.
