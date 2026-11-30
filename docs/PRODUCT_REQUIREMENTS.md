# Product requirements and release decision

## Vision and problem

CyberShield gives mathematics/AI students a safe local environment to follow a fictional security event from ingestion through investigation and educational assessment. Students need inspectable algorithms and reproducible evidence without operating on real networks. This is an assignment-derived problem statement, not verified market research.

## Personas and journeys

The learner studies password/phishing principles, answers exercises, reviews explanations and earns an explicitly educational certificate. The analyst imports fictional logs, reviews rule evidence, opens an assigned case and records findings. The administrator configures accounts, fictional inventory and recovery. The incident responder approves safe fictional changes. Compliance officers maintain educational policies. Auditors read allowed history.

```mermaid
flowchart TD
    Import["Import fictional events"] --> Validate["Validate and normalize"]
    Validate --> Detect["Evaluate configured rules"]
    Detect --> Alert["Deduplicate and link evidence"]
    Alert --> Case["Assign and investigate case"]
    Case --> Request["Request fictional response"]
    Request --> Approve["Approve and record simulation"]
    Approve --> Close["Resolve, close and export"]
```

## User stories and acceptance

| Story | Acceptance criterion |
|---|---|
| As an administrator, I need persistent fictional devices | 50 records survive service restart, reject duplicate IDs and real public IPs |
| As an analyst, I need reliable imports | Import 500 records, report malformed rows, normalize UTC and replay without duplication |
| As an analyst, I need explainable alerts | Configured category/pattern/window/threshold rule links actual supporting events |
| As an investigator, I need controlled cases | Reject invalid transitions and enforce assignee access |
| As a responder, I need safe containment | Request approval, execute against fictional status only, record and roll back |
| As a compliance officer, I need policy history | Revisions increment version and acknowledgments reference exact versions |
| As a learner, I need private progress | Persist own answers, hide answer keys, reject cross-learner access |
| As a learner, I need meaningful eligibility | All lessons plus ten distinct exercises, latest-answer mean >=80%, unique certificate |
| As a reviewer, I need reproducibility | Executable tests, benchmark commands, source manifest and explicit limitations |

## Prioritization

RICE values are planning estimates, not measured users. Reach is relative weekly demonstration users, impact is 1–3, confidence is 0–1, effort is person-day estimate. Score = reach × impact × confidence / effort.

| Work item | MoSCoW | Reach | Impact | Confidence | Effort | RICE | State |
|---|---|---:|---:|---:|---:|---:|---|
| Core import/detection/case workflow | Must | 4 | 3 | .9 | 3 | 3.6 | Implemented, service tests pass |
| Authentication and recovery | Must | 4 | 3 | .9 | 2 | 5.4 | Implemented, independent audit pending |
| Training and eligibility | Must | 4 | 3 | .9 | 2 | 5.4 | Implemented with fixture variants |
| Manual acceptance and UI polish | Must | 4 | 2 | .9 | 1 | 7.2 | Pending full walkthrough |
| Reports, source evidence and team review | Must | 4 | 2 | .9 | 2 | 3.6 | Partial |
| Scientific anomaly evaluation | Should | 2 | 2 | .6 | 3 | .8 | Pending |
| Ollama and richer retrieval | Could | 2 | 2 | .5 | 3 | .67 | Blocked model connection |
| Multi-tenant enterprise services | Won't in core release | 1 | 1 | .3 | 8 | .04 | Deferred |

## Product positioning hypothesis

This assignment focuses on educational inspection and fictional workflows. Production security-monitoring products require deployment, telemetry and operational validation beyond this scope. A current sourced comparison with Wazuh, Splunk, Elastic and Sentinel has not been researched and remains pending. Do not present this project as a replacement or a validated commercial competitor.

## Success measures and release criteria

Actual measures: 103 service/mathematics tests; 25 route/role renders; packaged startup and payload verification; actual benchmark files. Proposed teaching measures: completion without instructor help, correctly explained detector window, and pre/post recognition performance. No student learning outcomes have been collected.

Final acceptance requires a full interactive demonstration, independent role-denial checks, installer extraction on an empty folder, clean-machine launch, reviewed limitations and leader-certified individual contributions. The present release is a reviewable offline core build, not the complete V3 submission.

## Feedback

Settings includes a local feedback form. It writes genuine entered feedback to SQLite. No survey, interview, satisfaction score or customer response has been invented.

## Risks

| Risk | Consequence | Response |
|---|---|---|
| Scope exceeds a seven-day group exercise | Incomplete core or misleading claims | Freeze core and label enterprise backlog |
| Missing package/network access | Preferred stack and LLM unavailable | Ship included native runtime and explicit fallback |
| Users mistake fictional output for real monitoring | Incorrect operational use | Persistent simulation notice, no network execution |
| Students cannot explain AI-generated source | Weak viva and false contribution claims | Assign review, demonstrate tests, document real work |
| Unreviewed high-DPI and small windows | Hidden or clipped controls | Manual accessibility/layout acceptance |
| Late event ingestion | Missed historical windows | Require ordered fixtures until rebuild engine exists |
| Local database tampering | Altered audit/certificates | Clearly limit trust to local classroom demonstration |

## Seven-day plan

Day 1: inspect requirements and agree the architecture exception. Day 2: review persistence and identity. Day 3: review detector/case/response workflows. Day 4: review training and certificates. Day 5: feature freeze and scientific checks. Day 6: regression, installation and recovery. Day 7: live demonstration and viva. This is a proposed schedule, not a record of completed daily student activity.
