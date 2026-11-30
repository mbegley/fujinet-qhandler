# Roadmap

Proposed milestones, not scheduled commitments. Jira is intended to track implementation work; no tickets are created by this document.

| Milestone | Deliverable | Exit criterion |
|---|---|---|
| M0: Feasibility | Hardware and toolchain spikes | Measure FujiNet resources; demonstrate SQLite on SD and native Atari build |
| M1: Data service | Minimal key/value or SQL request | Atari retrieves a known persistent value with bounded memory |
| M2: Compiler slice | CLI, minimal grammar and native backend | Fuji source builds to runnable Atari XEX; automated smoke test |
| M3: Developer workflow | VS Code integration and deployment | Repeatable build/run in Altirra and on physical hardware |
| M4: Data abstractions | Typed queries, cursors, streaming and errors | Large result set processed without unbounded host allocation |
| M5: Email demo | IMAP sync, index/show UI and notifications | New mail appears reliably; body can be read offline |
| M6: Portability | Second target and transport | Same portable sample builds and runs on both targets |

M0 should resolve SQLite filesystem and memory feasibility, N: integration, PROCEED signaling and compiler backend options. M1 and M2 can proceed in parallel after their interfaces are agreed. Prefer small end-to-end demonstrations over a complete language specification upfront.

## Deferred
Full mail composition/sending, attachments, remote function execution, broad CPU coverage, advanced graphics and optimization are candidates rather than commitments.
