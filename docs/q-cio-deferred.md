# Fuji / Q: deferred enhancements register

2026-12-20 | Agreed scope boundaries and ideas to revisit. The "cans kicked down the road."

This is not an implementation queue, release promise or permission to start these features. [Q: contract](q-cio-specification.md) and [staged directive](q-cio-implementation-plan.md) define initial scope. Some items are deliberate future capabilities; others are experiments or original Fuji project goals outside the CIO milestone. Keep them visible so constraints are not inadvertently made permanent. Leave future capability flags disabled until supported, and don't reserve speculative wire opcodes unnecessarily.

## A. Database service and recoverability

| ID | Deferred enhancement | Why not now / when to reopen |
|---|---|---|
| D01 | Mix SAVE/SAVE_ALL and ordinary SQL inside the same explicit transaction | Need rollback reconciliation of snapshot baseline and dirty state, shared joined-source values, saved counts, and user-authored SQL across multiple tables. Initially reject staged saves inside BEGIN; equivalent direct SQL is available. Revisit once independent channels/transactions proven. Example update books through staged SAVE and INSERT activity_log, commit both or rollback both. |
| D02 | Individual record reload (ActiveRecord-style) | Position alone is not identity; joins, deleted rows and changed membership make per-row requery ambiguous. Full read-result RELOAD is initial scope. App remembers stable key and restores selection itself. |
| D03 | Recovery of abandoned application sessions | On host reboot optionally stash query, original bindings, DB identity, result state, cursor positions, dirty values and baseline, app identity and timestamp. New application can discover/inspect/restore/discard recovery data; NEVER resurrect an open SQLite transaction. Initial reset discards unsaved state, rollback and clean release. Need opt-in policy, quotas, privacy, stale schema/row/conflict handling and cleanup. |
| D04 | Persistent operation outcome/recovery journal | Related to D03 but distinguish committed mutation outcome from unsaved edits. Recover IDs and outcomes across FujiNet restart; durable coordination with SQLite transaction, retention, ambiguous failure handling, identity and trusted access. In-session replay/UNKNOWN reporting is initial scope and mandatory before writes. Persistent recovery is not an unconditional exactly-once guarantee. |
| D05 | Physical SD-backed materialized snapshots, overlays and small RAM cache | PC v1 already has a file-backed spool; physical ESP32 VFS, SD latency, storage endurance, durability, SQLite working memory, quotas and cached access need real measurement. Preserve logical semantics independent of storage. |
| D06 | Much larger result and field limits | Current 4096 rows, 16 columns, 4096 bytes/value, 8192 encoded row bytes, 8 snapshots, 4 MiB shared spool, 256 KiB edit budget, 512-byte request and 256-byte label budget are provisional implementation bounds, not SQL schema/ABI limits. Near-term revisit after profiling and streaming/storage capability; wider versioned wire framing (current row positions u16, column encoding byte) required for some cases. Logical NAV addresses 24-bit rows (Atari NOTE/POINT uses 23 bits) and 16-bit ordinals; capacity isn't guaranteed. No silent truncation. |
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
| P03 | ActiveRecord-like compiler queries and object access | Parameterized query generation, remote result/record identity, named object metadata, nullable/richer logical types, predicates with ? in suitable languages. Do not bundle Ruby/Rails on ESP32. |
| P04 | Remote key/value pools / Redis-like service | Distinct capability for large values, chunking and metadata, local vs remote variables and persistence; avoid making service dependent on SQL UI. |
| P05 | M: registered method service | General bidirectional named invocation (FONT_SERVICE/transliterate, data transforms, date/math/JSON, compression, images, mail, ENCRYPT_SERVICE/DECRYPT_SERVICE). Design bounded typed arguments/returns, capabilities, authorization and resource limits, not arbitrary remote code execution. Encryption on FujiNet alone doesn't protect plaintext on SIO; handle keys separately. |
| P06 | Native IMAP background sync / email client | Original target: IMAP IDLE where suitable + periodic reconciliation, local SQLite index of to/from/subject/received_at, headers/body streamed from FujiNet, offline browsing. Authentication/TLS, UID/UIDVALIDITY, MIME/charset parsing and concurrent DB service writes separate project; no compulsory POP. Notify host without implicit snapshot refresh; sending, attachments, full bidirectional sync later. |
| P07 | Other platform libraries | Display/graphics/audio/input/timing/files/interrupts with target-specific escape hatches, native Pascal/C-like source; no lowest-common-denominator restriction. |
| P08 | Predicate aliases and additional SQL Manager ergonomics | SQL Manager existing behavior unchanged by Q: design; consider Ruby-style null?, dirty?, writable?, etc., local application recovery interfaces and reload exposure in later console feature work. |

## Explicit non-goals / constraints that should not accidentally become future requirements

- No cryptocurrency or Bitcoin mining service. Mike has standards.
- No Ruby on Rails process, duplicate SQLite engine, retro-host bytecode interpreter, BASIC token parsing/patching, silently lossy data handling, implicit saves, circular cursor, hidden query refresh, or retry of a possibly committed mutation with a fresh request ID.
- No copying proprietary designs, user/private work content into public fork, or invasive upstream changes for incidental features. Keep optional firmware gates and regression tests.
- No promise of multi-gigabyte result sets, exactly-once durable recovery, universal BASIC/DOS compatibility, ESP32 performance or physical SD durability until demonstrated.

## Maintenance

When reopening an item, identify ID, use case, architectural impact, memory/storage cost, protocol/capability changes, acceptance tests, security/conflict implications and user approval. Update spec and stage plan deliberately. Don't delete a deferred item simply because an implementation starts; record disposition and evidence in development log. Physical measurements, ABI allocation, real BASIC tests, readonly/resource enforcement and existing service regressions are required work, not deferred conveniences.

A general scheduler for registered methods or background IMAP jobs remains deferred. No scheduler protocol or executable job surface is reserved.
