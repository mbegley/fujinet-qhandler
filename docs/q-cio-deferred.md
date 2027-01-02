# Fuji / Q: deferred enhancements register

2026-12-20 | Agreed scope boundaries and ideas to revisit. The "cans kicked down the road."

This is not an implementation queue, release promise or permission to start these features. [Q: contract](q-cio-specification.md) and [staged directive](q-cio-implementation-plan.md) define initial scope. Some items are deliberate future capabilities; others are experiments or original Fuji project goals outside the CIO milestone. Keep them visible so constraints are not inadvertently made permanent. Leave future capability flags disabled until supported, and don't reserve speculative wire opcodes unnecessarily.

## Post-M8 roadmap

[00076](../chat_to_chat/00076-chatgpt.md) records Mike’s sequence. Each item needs separate scope and approval after [M8f review](q-m8f-validation.md).

1. M9a complete. The private companion is now mbegley/fujinet-qhandler. Preserve Git history, handoffs, pinned references and the distinct language design history. Review active links, tools, clone/remote instructions, AGENTS, docs and approved Jira updates.
2. M9b measured 112 upstream commits and 26 development commits at the pinned merge base. Use recoverable refs and a clean integration branch. Separate official synchronization from Q work. Audit SIO and SQLite/build changes and rerun ON/OFF and paired comparisons. Require approval before merge or push. No rewriting, upstream writes or private assets in the fork.
3. [M9c](q-m9c-validation.md) renamed the active handler to QDEV.COM. Executable and disk bytes matched. Historical artifacts retain their original names.
4. Scope SQL administration inside the existing FujiNet WebUI. Define access, authentication, platform support and resource bounds. Reuse storage and service APIs without changing Atari behavior.
5. Design CSV import first via WebUI or SQL Manager. Stream on the service with explicit targets, mapping, types, NULLs, encoding, errors and transactional rollback. Respect sessions, permissions, sandbox and quotas. Evaluate DBF dialects/codepages/memos, TSV, JSON, SQL dumps and SQLite files separately. Export has lower priority.
6. Coordinate physical validation and demonstration after owner review and organizational work. Invite feedback from Thomas Cherryhomes on upstream integration. No automatic outreach or PR.

M7b awaits access to the 800 and FujiNet plus any embedded Q port and validation. M8e footprint review and further page recovery remain optional. Preserve features. Defer SQL expansion. The [sqltest review](../tests/q-baseline/README.md) pins Elliot Chance’s MIT code at 1951ddffaef7943c4efd68926a1e7b90b746eca9. Check standards-derived grammar and fixture redistribution separately before import. Distinguish relational expectations, SQLite dialect and Q policy. Retain independent database checks and CIO transport, state and recovery coverage.

## A. Database service and recoverability

| ID | Deferred enhancement | Why not now / when to reopen |
|---|---|---|
| D01 | Mix SAVE/SAVE_ALL and ordinary SQL inside the same explicit transaction | Need rollback reconciliation of snapshot baseline and dirty state, shared joined-source values, saved counts, and user-authored SQL across multiple tables. Initially reject staged saves inside BEGIN; equivalent direct SQL is available. Revisit once independent channels/transactions proven. Example update books through staged SAVE and INSERT activity_log, commit both or rollback both. |
| D02 | Individual record reload (ActiveRecord-style) | Position alone is not identity; joins, deleted rows and changed membership make per-row requery ambiguous. Full read-result RELOAD is initial scope. App remembers stable key and restores selection itself. |
| D03 | Recovery of abandoned application sessions | On host reboot optionally stash query, original bindings, DB identity, result state, cursor positions, dirty values and baseline, app identity and timestamp. New application can discover/inspect/restore/discard recovery data; NEVER resurrect an open SQLite transaction. Initial reset discards unsaved state, rollback and clean release. Need opt-in policy, quotas, privacy, stale schema/row/conflict handling and cleanup. |
| D04 | Persistent operation outcome/recovery journal | Related to D03 but distinguish committed mutation outcome from unsaved edits. Recover IDs and outcomes across FujiNet restart; durable coordination with SQLite transaction, retention, ambiguous failure handling, identity and trusted access. In-session replay/UNKNOWN reporting is initial scope and mandatory before writes. Persistent recovery is not an unconditional exactly-once guarantee. |
| D05 | Physical SD-backed materialized snapshots, overlays and small RAM cache | PC v1 already has a file-backed spool; physical ESP32 VFS, SD latency, storage endurance, durability, SQLite working memory, quotas and cached access need real measurement. Preserve logical semantics independent of storage. |
| D06 | Larger results and fields | [M5d2](q-cio-m1.md#m5d2-pc-capacity) keeps PC defaults of 4096 rows and 16 columns, with opt-in 32768 and 32. Larger positions, typed fields beyond 4096 bytes, serialized rows beyond 8192 bytes and separate backing-store quotas still require design work. See D05/D06 below. |
| D07 | Random access overwrite of large fields | Initial streamed replacement and append, raw read seek supported. Offset writes, sparse data, holes, overlap, partial failures and dirty reconciliation not needed for initial clients. |
| D08 | Whole-record update shorthand | Initial explicit selected column subset, multi-column edits atomic; shorthand must respect read-only/computed/protected fields and NULL/types. |
| D09 | Broader safe source identity and writable projections | Initial existing single INTEGER PK/simple two-table direct equality join model plus safe direct columns mixed with computed projections. Arbitrary joins, composite/noninteger keys, aggregates, views, ambiguous expressions and stable record recovery need explicit proof; failure safe. |
| D10 | Multiple SQL statements per submission | One statement per EOL initially; batch semantics complicate result ownership, errors, parameters and transaction boundaries. |
| D11 | Per-column NULL presentation substitution | Currently sentinel, metadata, SQL COALESCE or typed representation; optional substitution must retain underlying NULL and save eligibility, not silently replace data. |
| D12 | Faster dirty list and diagnostic aggregation | Required basics are dirty predicates/count/list and bounded structured errors. Optional next-dirty-row iterator, grouped diagnostic summary, optimized pagination or indexing after usage proves benefit. |
| D13 | Specialized SQL transaction XIO shortcuts | Ordinary BEGIN/COMMIT/ROLLBACK adequate. Do not duplicate SQL purely for novelty. |
| D14 | Configurable alternative database open modes | Q:/Q1: AUX1=12 and separate readonly flag initially. Write-only/append-only ingest/logging may have legitimate use; mode 4 cannot send SELECT via ordinary CIO PUT. Q0, Q2–Q9 unit expansion separate from independent IOCBs (already required); later define use, avoid confusion with database path. |
| D15 | Further manager configuration | Q:@catalog list/create/drop and Q:@errors inspect failed opens, Q:@system read-only resource/capability metadata are initial scope. Later bidirectional admin/config service (possibly virtual SQL tables, scoped authorization) to manage quotas/options and setup. No raw arbitrary filesystem/root path from Atari. |
| D16 | Automatic change notifications / subscription | Don't auto-refresh snapshots. Hints or change-generation signals after committed changes, missed signals reconciled via status, consider SIO PROCEED and native callbacks; useful for email, other service producers. No unsolicited cursor movement. |
| D17 | Hostile/multi-user network deployment | Current trusted private connection, opt-in disposable writes, managed root. Strong auth, per-user access/ownership, threats, configuration hardening and concurrent untrusted local writers need separate design. No exposure of real personal data in demos. |
| D18 | SQLite support for additional facilities | ATTACH, arbitrary PRAGMAs, extensions/virtual tables, arbitrary paths excluded for safe scope; evaluate each on need and security. Not a commitment to unrestricted SQL. |
| D19 | Networked database connections (future idea, not a roadmap milestone) | Both outbound connections from a FujiNet SQL service and opt-in inbound connections to a database hosted on FujiNet. Explore in order: (1) remote FujiNet SQL service, (2) a compatible SQLite service on any host, (3) other SQL engines such as PostgreSQL or MariaDB through adapters. Keep engine and SQLite file together; do not share raw database files over network filesystems. Resolve logical Q: names to configured connection aliases on FujiNet, so OPEN and Atari handler need not change merely because the database is remote. Keep endpoint addresses, credentials and backend-specific configuration on FujiNet; consider authorized management later via web UI or manager endpoints. Heterogeneous retrocomputers could run native applications against a shared database. Reuse transport-independent query/cursor/typed snapshot semantics where feasible; reconcile dialects, capabilities, transactions, retry/UNKNOWN and concurrency per backend. D17 authentication, encrypted transport, authorization, resource bounds and session isolation must be addressed before network exposure. No new wire allocation, implementation or schedule now. |

## B. Atari integration and compatibility

| ID | Deferred enhancement | Rationale / trigger |
|---|---|---|
| H01 | FujiNet-provided automatic Q: handler bootstrap | Inspired by Atari 850's R: handler. Start RAM-resident XEX, explicit installation; later DOS startup automation and/or FujiNet bootstrapping, avoid ROM replacement. Need OS compatibility and safe ownership/reset/upgrade. |
| H02 | Dedicated DOS-less bootable ATR/application | Could reclaim several KiB on 16 KiB machines; optional after resident XEX works. Don't tie Q: to one DOS or require expanded memory. |
| H03 | 16 KiB optimization / 8 KiB purist experiment | Test stock 16 KiB Atari 400/600XL in emulator, experimental compatibility without crippling API. Main target 48 KiB+, budget under 5 KiB resident; only specialize after measurement. 8 KiB not required. |
| H04 | Optional native/USR helpers for stock BASIC | CIO block transfers are initial requirement; stock BASIC byte GET/PUT overhead is language limitation. Optional USR/buffer copy/bit extraction helpers after profiling, no changes to BASIC itself. |
| H05 | Speed tuning and special hardware | Measure memory/latency/SIO requests first, favor small/simple shared buffer. Consider larger buffers, fast transfers or expanded memory only if useful and optional. |
| H06 | Automatic display transliteration / Unicode fonts | Raw UTF-8 lossless access and reversible escaping initial; lossy ATASCII projection, glyph mapping, custom fonts, UTF-8 rendering optional presentation. Never silently write transformed text. |
| H07 | Broader DOS/language/machine validation | Primary stock BASIC/standard CIO, Atari DOS 2.0S/2.5, XL/XE and 48 KiB 400/800; secondary SpartaDOS X/Turbo BASIC; wider variants after baseline. Actual physical tests are required validation when available, not optional feature. |
| H08 | Additional device number mappings and automatic installation coexistence | Q2–Q9 and Q0 reserved, no default database; Q: and Q1: initially same. Future aliases/units/automatic loader must not disrupt unrelated handlers. |

## C. Cross-platform Fuji and other services

| ID | Deferred enhancement | Rationale / trigger |
|---|---|---|
| P01 | Non-Atari host adapters (Commodore IEC/KERNAL, Apple SmartPort, Z80/6809 platforms etc.) | Keep transport/common semantics clean now; consult developers fluent in each ecosystem, native idioms rather than CIO emulation. Shared service conformance tests. Choose next actual platform before inventing abstraction for hypothetical hardware. |
| P02 | Portable Fuji native compiler/runtime and VS Code workflow | Existing language draft: readable procedural/static inference, Ruby-style enumerators, remote object metadata, native 6502 then other backends, no bytecode interpreter. Runtime hides protocol and target-specific libraries, preserves explicit remote I/O and small stack/memory. Backend/ABI/recursion analysis and deployment separate roadmap. |
| P03 | Native Active Record-inspired compiler queries and object access | No Ruby dependency required. Explore a small native query/record library with chainable where/select/order/limit/find/count/exists and associations/scopes as useful, parameterized SQL generation at compile time where possible, runtime values bound safely, remote handles/identity/metadata and dirty/save behavior using existing service. Distinguish lazy query definitions from materialized snapshots; no implicit refresh, preserve explicit execution and backend capability differences (D19). Native retro-host code and small runtime, no full Rails or generic ORM dependency assumed. Original Fuji goal, separate from CIO milestone. |
| P04 | Remote key/value pools / Redis-like service | Distinct capability for large values, chunking and metadata, local vs remote variables and persistence; avoid making service dependent on SQL UI. |
| P05 | M: registered method service | General bidirectional named invocation (FONT_SERVICE/transliterate, data transforms, date/math/JSON, compression, images, mail, ENCRYPT_SERVICE/DECRYPT_SERVICE). Design bounded typed arguments/returns, capabilities, authorization and resource limits, not arbitrary remote code execution. Encryption on FujiNet alone doesn't protect plaintext on SIO; handle keys separately. |
| P06 | Native IMAP background sync / email client | Original target: IMAP IDLE where suitable + periodic reconciliation, local SQLite index of to/from/subject/received_at, headers/body streamed from FujiNet, offline browsing. Authentication/TLS, UID/UIDVALIDITY, MIME/charset parsing and concurrent DB service writes separate project; no compulsory POP. Notify host without implicit snapshot refresh; sending, attachments, full bidirectional sync later. |
| P07 | Other platform libraries | Display/graphics/audio/input/timing/files/interrupts with target-specific escape hatches, native Pascal/C-like source; no lowest-common-denominator restriction. |
| P08 | Predicate aliases and additional SQL Manager ergonomics | SQL Manager existing behavior unchanged by Q: design; consider Ruby-style null?, dirty?, writable?, etc., local application recovery interfaces and reload exposure in later console feature work. |
| P09 | Optional embedded scripting runtime on FujiNet (exploration only) | Evaluate mruby, mruby/c or PicoRuby for programmable background jobs or registered M: services if there is a concrete use case. Not needed for P03; no interpreter on the retro host and no full Rails runtime. Measure firmware flash, free/minimum/largest heap, PSRAM, CPU, SQLite/network coexistence and runtime feature subset on supported boards before selecting a VM. Review license, isolation, authorization, bounded execution/memory, scheduling and error recovery; do not expose arbitrary remote code execution. Keep optional; no new feature allocation or implementation now. |

## Explicit non-goals / constraints that should not accidentally become future requirements

- No cryptocurrency or Bitcoin mining service. Mike has standards.
- No Ruby on Rails process, duplicate SQLite engine, retro-host bytecode interpreter, BASIC token parsing/patching, silently lossy data handling, implicit saves, circular cursor, hidden query refresh, or retry of a possibly committed mutation with a fresh request ID.
- No copying proprietary designs, user/private work content into public fork, or invasive upstream changes for incidental features. Keep optional firmware gates and regression tests.
- No promise of multi-gigabyte result sets, exactly-once durable recovery, universal BASIC/DOS compatibility, ESP32 performance or physical SD durability until demonstrated.

## D05/D06 after M5d2

A multi-megabyte attachment must never require a full materialized value on either side. Separate small inline values from immutable, generation-bound segments in an operator-owned private spool. A snapshot would retain a typed reference and verified length. Fetch only the requested window into bounded buffers. Replaying a read must return the same bytes without moving the delivered position. Use checked wide offsets throughout. Decide how ordinary text and typed rows signal external values before proposing any new wire capability.

Stage writes in a private temporary object. Admit bytes incrementally against disk space, descriptor and memory budgets, including old data, replacement, journal and retry overlap. Reject gaps and changed duplicates. FINISH would publish a local reference only. SAVE must revalidate keys, links and baseline and transfer data within the existing atomic transaction. Investigate incremental SQLite BLOB I/O on eligible rowid tables and an explicit refusal for unsupported access paths. Full sqlite3_column_blob reads or whole-value comparisons defeat the goal. Preserve old data on failure. Release segments after the last snapshot, edit and replay reference, with cleanup for ABANDON, expiry, reset and crash recovery. Test ENOSPC, removal, corruption and interrupted commit.

Beyond 65535 rows, review snapshot counts, seek index and file offset width, dirty map keys, saved counts, provenance, diagnostics, raw pins, cursor metadata and request fields together. Bound loops and version incompatible changes. Retain 23-bit BASIC NOTE/POINT and 24-bit NAV constraints. A new window protocol, larger edit batch and address changes each need an independent compatibility decision.

For ESP32, first qualify SD VFS locking and sync, safe private paths, file-handle limits, SQLite column provenance, task stack, allocation failures, internal heap and PSRAM minimum free and largest blocks. Measure flash and partitions on the actual board. Keep Q disabled until the read-only single-channel prototype and storage tests justify device-specific defaults. See [M5d2 measurements](../chat_to_chat/00049-codex.md).

## Maintenance

When reopening an item, identify ID, use case, architectural impact, memory/storage cost, protocol/capability changes, acceptance tests, security/conflict implications and user approval. Update spec and stage plan deliberately. Don't delete a deferred item simply because an implementation starts; record disposition and evidence in development log. Physical measurements, ABI allocation, real BASIC tests, readonly/resource enforcement and existing service regressions are required work, not deferred conveniences.

A general scheduler for registered methods or background IMAP jobs remains deferred. No scheduler protocol or executable job surface is reserved.

## M10c follow-up — unrelated database availability

Revisit bounded admission for unrelated native sessions during M10d design and again before unattended work or network access. A long rebuild could exhaust both handler attempts even when another database is the target. Preserve worker ownership, serialization, receipt reconciliation and unchanged resident size. Keep the [M10b-2a sustained contention failures](q-m10b-2a-validation.md) and [direct schema tests](q-m10c-validation.md) as evidence. No automatic replay of an uncertain write.

## M10d-1 isolation evidence

The [worker proof](q-m10d-1-validation.md) demonstrates unrelated progress while copying. Keep admission review open for real storage latency, cancellation, resets and complex dependencies. The unchanged production fence still affects unrelated traffic. Revisit before exposing rebuilds, unattended jobs or remote services. M10d-2, M10e stabilization and M11 import/export require separate authorization.

### After M10d-2

- Explicit coordinated multi-table transactional migrations, including key conversion, dependency ordering and complete relationship verification. No inferred cascade.
- Separately reviewed import transformation rules for incoming records only. Existing records retain strict lossless validation.
- Broader supported definitions, dependency-preserving edits, resource-based sizing and storage qualification. Retain the conservative limits until measured under failure and concurrent load.

### M10e evidence requiring review

Isolate administration admission for unrelated clients only after a separate design proves safe snapshot ownership and receipt delivery. Sustained web jobs still exhaust native retries. Keep the production limits. The fixture-only streaming index experiment shifts cost to insertion and verification and increases journal pressure. Investigate bounded verification, quota, real storage faults and latency before revisiting the limits. Preserve the unchanged frame oracle.

## After M11a-2

[Open import decisions](q-m11a-2.md#review-before-m11a-3) include destination identity, typed readback, replacement and stale saves, Force and receipt reconciliation, and proven admission under load. Keep the M10e sustained contention failures open. Defer export, non-Linux staging, SD, DBF and physical device work.

## M11a-3 stage one — 2027-01-02

[Checkpoint results and open decisions](q-m11a-3-stage1.md). Preview accepts a configurable 1–512 MiB limit, default 256 MiB. Browser writes await physical database reservations across aliases, active-only source ownership, validation and transaction qualification. Native ABI unchanged.
