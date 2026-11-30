# Bug and acceptance register

| Item | State | Evidence or consequence |
|---|---|---|
| Administrator-only authorization originally treated empty role list as false | Fixed | Explicit allowed-is-not-None guard, learner-create/analyst-backup tests pass |
| Event savepoints committed each row independently | Fixed | Explicit outer transaction reduced import overhead; benchmark repeated |
| Initial SQL insertion placeholder counts | Fixed before first successful integration check | Schema-aligned insertions, entire suite passes |
| Rehearsal attempted to delete an evidence-referenced device | Fixed in rehearsal script | Application correctly rejected deletion; restore rehearsal now changes a device label |
| Login explanatory labels could clip within panel | Fixed in source | Wrap length set to panel width; packaged UI needs fresh visual recheck |
| Late/out-of-order events can miss evaluated windows | Open | Require chronological imports until rebuild/replay support |
| Toolbars at minimum window width may crowd controls | Open | Manual 950px and high-DPI acceptance required |
| No comprehensive interactive role walkthrough | Open | View render checks do not prove every button workflow |
| Installer folder-picker not exercised interactively | Open | Payload verification, actual empty-folder extraction and extracted startup passed; clean second-machine testing pending |
| PDF exports not rendered by a dedicated PDF engine | Open | Structure tests pass; no renderer installed |
| Full advanced V3 features absent | Backlog | See KNOWN_LIMITATIONS.md |
