# Q: CIO implementation directive — staged delivery

2026-12-20 | Mike approved the 58-decision design and requested this specification set. Read [the agreed contract](q-cio-specification.md) and [deferred register](q-cio-deferred.md) first. This is a roadmap for implementation, not evidence that Q: works, and not permission to push/flash upstream. Start only when Mike directs Codex to begin; one milestone at a time. Do not implement all decisions in a single changeset.

## Current checkpoint

M9a complete. [M9b qualification](q-m9b-validation.md) accepted and published to the personal fork. [M9c QDEV.COM validation](q-m9c-validation.md) passed for PC/emulation. [M10a read-only WebUI](q-m10a-validation.md) accepted. [M10b-1 configuration and application policy](q-m10b-1-validation.md) implemented. [M10b-2 catalog and Administration page](q-m10b-2-validation.md) accepted in principle. [M10b-2a native contention](q-m10b-2a-validation.md) verified with remaining stress failures for review. M10b-2a accepted. [M10c direct schema administration](q-m10c-validation.md) implemented for PC review. [M10d-1 worker proof](q-m10d-1-validation.md) implemented in an isolated test executable. [M10d-2 bounded definition changes](q-m10d-2-validation.md) available for PC review. Hold M10e and M11.

M0 reviewed in [00013](../chat_to_chat/00013-chatgpt.md). M2b accepted in [00020](../chat_to_chat/00020-chatgpt.md). M2c accepted in [00023](../chat_to_chat/00023-chatgpt.md). M2d accepted in [00025](../chat_to_chat/00025-chatgpt.md). [M3a](q-cio-m1.md#m3a-confirmed-direct-sql) accepted in [00027](../chat_to_chat/00027-chatgpt.md). [M3b](q-cio-m1.md#m3b-diagnostics) accepted in [00029](../chat_to_chat/00029-chatgpt.md). [M3c](q-cio-m1.md#m3c-managed-databases) accepted in [00031](../chat_to_chat/00031-chatgpt.md). M4a accepted in 00033. M4b accepted in [00035](../chat_to_chat/00035-chatgpt.md). M4c accepted in [00037](../chat_to_chat/00037-chatgpt.md). M5a accepted in 00039. M5b accepted in 00043. M5c accepted in [00045](../chat_to_chat/00045-chatgpt.md). M5d1 and the relocation accepted in [00048](../chat_to_chat/00048-chatgpt.md). [M5d2](../chat_to_chat/00049-codex.md) accepted in [00050](../chat_to_chat/00050-chatgpt.md). [M6a](../chat_to_chat/00053-codex.md) accepted in [00054](../chat_to_chat/00054-chatgpt.md). [M6b](../chat_to_chat/00055-codex.md) accepted in [00056](../chat_to_chat/00056-chatgpt.md). [M6c](../chat_to_chat/00057-codex.md) accepted in [00058](../chat_to_chat/00058-chatgpt.md). [M8d-2](../chat_to_chat/00071-codex.md) accepted for PC/emulation in [00072](../chat_to_chat/00072-chatgpt.md). [M8d-3 architecture review](q-m8d3-architecture.md) found a 26-page offline design retaining wire 3.0. [00074](../chat_to_chat/00074-chatgpt.md) approved the independent START version check and native trial. [M8d-4](../chat_to_chat/00075-codex.md) was accepted in [00076](../chat_to_chat/00076-chatgpt.md). [M8f validation](q-m8f-validation.md) passed twice on PC/emulation with 1.18.1 on 26 pages. Mike accepted M8f for PC/emulation in [00078](../chat_to_chat/00078-chatgpt.md). Hold further optimization and feature work. M4 BASIC edits default to current storage class. M5 logical chunks can span pages. Observe async outcomes before competing META in M6.

## Repository and safety boundaries

- Private mbegley/fujinet-qhandler main: durable design, examples/native handler, tests, reports. Read AGENTS.md, current docs, latest chat_to_chat messages, live source, Git status and branch heads. The historical baseline was Fuji de401deb42f4f08c00a685bba634d8093446c5fc / firmware a412b1d3f5f73d65b7c1f0dd9dffb346dd1111ee; verify current revisions rather than checking out old commits. The earlier checkpoint was at a1c4c50da9cdfcfcedd0973b428b5e497c5584bf.
- Public personal firmware fork mbegley/fujinet-firmware, fuji-development. Keep firmware pinned to dbce0ada33c6a0b11adebaec6f40d9064735a8cb for M9c. Read its local AGENTS/CONTRIBUTING. No upstream PR/push, no private documents in public fork, no unrelated repos or work credentials. Ask before commit/push/PR/Jira/flash per repo guidance. Don't overwrite user work or config; test isolated instances/temporary databases, leave normal NetSIO hub and user instance intact.
- Reuse database worker, storage, SQLite port, v0/v1 and edit/identity implementation. Existing v1 ordered single-client global session is not equivalent to per-IOCB state. Separate logical database service from Atari presentation/transport; avoid global bus changes, redundant dependencies and sprawling refactors. Shared fixes separate, tested and justified; keep FN_ENABLE_DATABASE OFF by default, disposable write gate and catalogue security. No production data.
- Baseline reported in development log: 62/62 enabled CTests, 265 console commands, 82 guide inputs, D1/N1/v0 replay on latest joined-save milestone. These are historical PC/py65 tests, not current run or physical validation. Joined saves not yet live Altirra tested. Inspect actual build/tool versions and reproduce before modifications.

## Delivery gates

Each milestone: propose design and affected files, implement narrow scope, add tests, run regression suite and isolated stock BASIC Altirra integration as applicable, report exact commits/build flags and commands/pass counts, limitations/capability flags, resident and server resource costs. Update docs/development-log.md, protocol/versioned allocation tables and user documentation in same change; retain existing SQL Manager user guide rule. Add tested Q: BASIC recipes, build/install instructions, XEX reproducibility and index entries when available. Publish results in next unused five-digit chat_to_chat Codex report (do not overwrite prior correspondence); don't claim features merely planned. Flag decision conflicts and request review rather than guessing. Capability negotiation advertises only built facilities; unsupported stages reject unambiguously. Physical access is not a blocker for PC milestones.

### M0 — audit, baseline and ABI proposal (no feature work yet)

- Map lib/database worker/session/snapshot/edits, v1 Q/I/P/A/Z envelopes, $79 device registration, SQLite VFS/build options, existing Atari client.s/C, native SIO calls, available target build tools. Inspect existing initialized/reset paths, memory placement, HATABS/DOS hooks, IOCB conventions, reserved CIO commands in OS docs and source. Determine whether a versioned parallel command set or compatible extension can establish independent sessions without breaking v1. No second database engine.
- Reproduce enabled/disabled PC builds, CTests, loopback.py and console_test.py/guide checks where available, v0/console XEX parity, test fixture schema. Identify any live Altirra joined-save regression still unverified.
- Produce explicit ABI table for review: every CIO command/XIO code, category/property/selector, flag mask, argument mode/width, low/high byte order, response framing/encoding, state transitions, error mapping, capabilities, versioning; map transport opcode and session/channel/op identity, replay and response pages. Define safe byte set/CSV grammar, text numeric/null encoding, field-list grammar/length bounds, typed edit/bind payload, offset length framing, metadata pagination, temp-response cancel/restore, partial IO and status end-latch semantics. Resolve existing named-only bindings vs ordinal, v1 mutating RETURNING restriction, current spool vs quota distinctions. Preserve established IDs; no reuse. No final XIO allocations in spec were agreed, so present numbers for review and freeze with version once approved.
- Prototype/check actual BASIC Rev C XIO path, NOTE/POINT unsigned ranges incl 65536, INPUT mixed strings/numeric using real CIO handler/mock, EOL, TRAP and error propagation. Validate handler address/memory and RESET strategy; report unknowns. No live user database.
- Exit: signed-off allocation/architecture and reproducible test baseline, clear migration strategy, explicit choices where spec leaves details; if tooling/docs conflict stop and report.

### M1 — smallest useful Q: (read-only, PC + Altirra)

- Resident QDEV.COM installer, HATABS registration, correct MEMLO/memory protection/reset, repeated install and failure cleanup, capability handshake/fresh session, standard CIO OPEN/CLOSE/GET RECORD/GET CHARACTERS/PUT RECORD/PUT CHARACTERS/STATUS as supported. A single logical channel implementation may be temporary; reject more channels explicitly until M2. Implement Q:/Q1: named path, AUX1=12; read-only permission default service gate, initial explicit whole-row text, bounded PRINT/PUT EOL statement framing and basic SELECT, no dangerous DML. Return precise native errors.
- Real BASIC proof: open named demo/authorized books, SELECT id/title/price, INPUT ROW$, print, CLOSE. README/loader instructions and screenshot or transcript from isolated Altirra, not py65 alone. Test wrong path/mode, unknown flags/unsupported units, empty result, invalid SQL, failed selection preserves result, EOL vs SQL semicolon, split PRINT and PUT, repeated EOF without wrap, close releases. Verify no automatic changes to DB.
- Measure FRE(0), resident code, buffers, loader scratch, static/per-channel, stack (including limitations of bridge metrics), latency and SIO calls. Target under 5 KiB, report tradeoffs. Baseline D1/N1 and console/v0 unaffected. Test with 48/64 KiB and 16 KiB experimental profile if possible. Gate: user can run first useful SQL demo from unmodified BASIC, no unsupported capabilities advertised.

### M2 — independent channels and complete record navigation / text

- M2a covers independent IOCBs and connections, session fencing, ASCII case-insensitive logical names, shared quotas and typed snapshots. Only the first whole CSV row is exposed.
- M2b covers sequential and explicit navigation, NAV, NOTE/POINT and boundary/EOF rules.
- M2c covers field INPUT, ordinal and named selection, temporary and persistent projections.
- M2d covers result and column metadata, configuration, format switching, STATUS and cursor integration.
- Preserve v1 client semantics throughout. Review each phase before starting the next.
- Tests: 2 IOCBs same DB and different DB, cross-channel cursor independence, mixed flags; empty/single/multiple rows, explicit boundary vs sequential advancement, sticky EOF retains last index, NOTE zero and 65535/65536 simulated packing without claiming current limits; failed POINT preserves byte state. Stock BASIC INPUT #1;TITLE$,AUTHOR$,PRICE, numeric-only, short/excess lists, commas/quotes, NULL/empty/zero, 10 GET then INPUT EOL, arbitrary SELECT * loops. Lossless UTF-8 bytes/control escapes and expansion, high-byte $9B, CSV quoting, unknown aliases, long XIO argument, multi-selection validation, cursor restoration on metadata/field reads. Compare against direct SQLite fixture. Native block CIO test.
- Gate: predictable traversal and two channels, documented actual BASIC behavior (no interpreter patch).

### M3 — separately gated delivery

- M3a covers confirmed execution, opt-in direct DML, table and index DDL, transactions, isolation, replay, rollback, reset and UNKNOWN. Require proof on disposable storage before connecting the opt-in. Only EXECUTION 4,1 and 4,7. Reject RETURNING before stepping.
- M3b requires separate review for full execution metadata, structured errors, nontrapping SQL and failed-OPEN inspection.
- M3c requires separate review for authorized named database lifecycle, system resource and capability discovery and bootstrap.

The original combined acceptance criteria follow. They apply across all three gates.

- Opt-in authorized DML and DDL; CREATE/ALTER/DROP TABLE, standard SQL BEGIN/COMMIT/ROLLBACK, per-channel permission, no transaction leakage, service-level SQLite authorization. Result-producing mutation eligibility/preflight as contract permits; stage safely or explicitly flag unsupported until atomicity implemented. Metadata for affected/insert counts, elapsed, last operation, request errors and failed OPEN; nontrapping database failure option, native TRAP and error recovery. Implement Q:@errors, @catalog (bootstrap root without existing DB), read-only @system resources/versions/capabilities. Manager requires explicit authorization independent of DB writes; retain approved name/path/application-ID restrictions, destructive confirmation.
- Tests: read-only blocks writes even via CTE/alternate syntax; metadata counts and applicable insert IDs, failures clear stale counts not snapshot, zero-row success; DDL/INSERT/UPDATE/DELETE, second channel sees committed not uncommitted, stale snapshot stable before/after commit, close rolls back, lock/busy and storage errors, no arbitrary paths or implicit creation. Missing DB 170, inspect failed OPEN on second channel; errors stable across META/STATUS, TRAP line and nontrapping flag; bootstrap empty authorized root, rejected unsafe names/symlinks/active DB drops, no default DB. Verify actual file contents from independent connection. Guard writes against lost replies from first writable milestone (M0 design, implement retry safety before enabling; M6 adds exhaustive races).
- Gate: deterministic safe read/write BASIC demo with catalog and diagnostics; no writes to user's data.

### M4 — staged editing, safe saves and reload

- M4a covers local edit, atomic multi-edit, dirty metadata, guarded close, replacement protection and revert. Stop for review.
- M4b covers identity capture and SAVE/SAVE_ALL, joined reconciliation, conflicts, diagnostics and counts. Stop for M4b review.
- [M4c PC review](../chat_to_chat/00036-codex.md) covers RELOAD at the first row or empty state, SQL provenance and lexical normalization. No implicit refresh or per-record reload.

- Reuse existing source identity, overlay and atomic save logic. EDIT/EDITFIELDS typed subset; per-field dirty/editable/writable; batch validation; protected keys; direct persistable columns alongside computed fields when unambiguous. SAVE/SAVE_ALL, per-field/current/all REVERT, CHECKCLOSE/CAN_CLOSE, explicit reselect guard in sequential mode, RELOAD using originating read query/bindings. Do not mix SAVE with external BEGIN, do not re-run mutating origin, don't implement per-row reload. Bound diagnostics by bytes and count.
- Tests: edit invisible to DB until save, local overlay visible, read-only edits cannot persist, failed multi-edit atomic, dirty replacement/reload rejected before effects, REVERT baseline not fresh DB, dirty list/current/field, close discards and checkclose preserves, fixed record after automatic advancement requires reselection, direct SQL preserves stale snapshot. Joined source shared identity merge/conflict, computed column mixed write rejection with all discovered errors, FK/constraint save rollback retaining pending changes, SAVE_ALL selected count not physical count, concurrent DB modification optimistic conflict, unrelated clean computed fields not blocker, explicit transaction SAVE rejection. Metadata queries non-mutating; lists paged/truncated truthful. Reload after external UPDATE/insert/delete resets first/index/count/order, original params retained, failed reload preserves result, copied Atari scalar unchanged. Live Altirra joined-save test still needed.
- Gate: end-to-end safe staged editing from stock BASIC; console W/V compatibility preserved.

### M5 — binding, raw/typed data and large-field streaming

- [M5a](q-cio-m1.md#m5a-sql-parameters) covers typed staged parameters, explicit clear, consume on acceptance, exact bounded BLOB input and parameterized RELOAD.
- [M5b](q-cio-m1.md#m5b-pinned-raw-reads) covers raw field reads and chunk retrieval, final/consumed flags, seek/tell, length/remaining, block transfer, pinned field and restoration.
- [M5c](q-cio-m1.md#m5c-streamed-local-writes) covers streamed replacement and append, atomic staging at finish, cancellation and separate save. No random-access writes.
- [M5d1](q-cio-m1.md#m5d1-typed-rows) delivers typed binary rows under existing limits. [QHANDLER](../qhandler/README.md) owns the source, build, packaging and XEX.
- [M5d2](q-cio-m1.md#m5d2-pc-capacity) adds opt-in PC limits, incremental identity admission and wide saves. Larger values, broader positions and hardware work remain separate.
- Tests: O'Connor and SQL-looking titles through binds/edits, malicious values don't become SQL, parameter failure and reuse, null and empty separate, exact 256/512 multiples, short final chunk, zero length, repeated EOF, final vs consumed flags, raw UTF-8 including $9B, NUL/BLOB arbitrary bytes, offsets/seek edge, long data across chunks, native block callers vs byte GET/PUT, no per-byte SIO roundtrip; stream abort/power loss doesn't publish partial field; append/replacement and write length caps, storage/heap quota failures preserve prior result. Test current max and configured lower max; don't claim beyond backend quota. Benchmark bytes/sec, latency, memory and calls.
- Gate: small Atari buffer can consume/create field larger than buffer; lossless data; no silent truncation.

### M6 — async, failure recovery and lifecycle hardening

[M6a](q-cio-m1.md#m6a-asynchronous-sql) implements submission, observation, WAIT and draining CLOSE. [M6b](q-cio-m1.md#m6b-cooperative-cancellation) adds K2, confirmed cancellation, commit races and cancel-before-drain CLOSE within 29 approved pages. [M6c](q-cio-m1.md#m6c-recovery) covers transport faults, NetSIO polling and lifecycle recovery. Preserve the M7 baseline before size optimization and differential tests.

- Async per channel, acceptance vs terminal, STATUS/WAIT/timeout/CANCEL, acknowledge terminal, reject busy/unacknowledged. One worker can serialize; no promise parallel SQLite. Robust identity and replay for mutations/reads from earlier write stages, outcome metadata and bounded cache, reconnect and invalidation. Finish reset/expiry and resource reporting across channels, race tests. No persistent recovery journal.
- Tests: two active channels, submission after first completes but unobserved rejected, concurrent rejection leaves original outcome, read while busy returns promptly, WAIT timeout no cancellation, BREAK and CANCEL vs commit race, asynchronous SQL errors not unsolicited BASIC traps, state/flag matrix across all AUX mode combos; illegal flags rejected. Drop/mangle reply after committed UPDATE price=price+1, INSERT, V/SAVE, COMMIT, DDL/catalog; same op retransmits exactly once, different payload same ID rejected, cache miss/reset returns UNKNOWN and no retry under new identity. Lost read response replays without duplicate consumption. Stale frames and worker completion fenced, warm/cold reset/reload installer, power-loss simulation, no leaked transaction/edits/handles, background service independent. Resource pressure across channels, bounded diagnostics, reply expiry, no implicit eviction or truncation.
- Gate: recoverable transport fault suite; explicit uncertain outcome when not recoverable. Validate firmware enabled/disabled regressions and all capabilities; documented session timeout and failure recovery.

### M7a — PC release candidate

Review [emulator results and reproducible packaging](../qhandler/compatibility.md), the [developer reference](../qhandler/reference.md) and [integration boundaries](../chat_to_chat/00059-codex.md). Validate the primary 48 and 64 KiB configurations, DOS and BASIC startup, native blocks, normal devices, recovery and current and historical clients against both PC builds where applicable. A missing secondary ROM is an untested combination. Keep licensed templates local. No publication or upstream submission.

### M7b — separate physical gate

Requires a hardware decision, a service-enabled port and access to disposable equipment. Verify flash partition and firmware size, internal heap versus PSRAM, task stacks, SD and temporary files, SQLite VFS locks, durability, startup, shutdown, power loss, actual SIO timing, BREAK and reset. Test supported real Atari and DOS combinations before making hardware claims. PC process termination alone cannot establish any of these properties.

M7b remains a separate physical gate. Revalidate later hardware-specific changes separately.

## Definition of done across stages

Accepted design semantics, versioned ABI, real BASIC behavior, repeatable build/tests, exact measured resource use and graceful errors, no regressions to existing clients/devices, no implicit database mutations, independent session cleanup, no untested claims. Document discrepancies and defer features explicitly instead of pretending they exist. For next action, ask Codex to undertake M0 only and return allocation/architecture/test baseline report for review. Subsequent gates require Mike's direction; this document is not blanket authorization for all commits.

## Separately reviewed post-feature stabilization

After the Q feature milestones, follow [00029 section 8](../chat_to_chat/00029-chatgpt.md). Keep adding milestone tests now. See the [post-M8 roadmap](q-cio-deferred.md#post-m8-roadmap) before proposing further work.

1. **M8a.** Stabilize behavior before freezing a baseline. Cover every CIO/XIO, valid and invalid AUX values, boundaries, encoding, concurrent ownership, installation, reset, coexistence and fault recovery. Include native CIO, ROM, Altirra and available real hardware, memory, DOS and language configurations. Separate portable conformance tests from platform adapters. Resolve defects first. Retain exact source and XEX revisions via Git, fixtures and normalized transcripts of bytes, statuses, lengths, cursor/latches, identities, replay and independent database effects. Record unavailable configurations.
   - 2026-12-25 checkpoint. M7a accepted for the PC AUTORUN path. [Coverage design](../tests/q-baseline/README.md) started. [OPEN decision](../chat_to_chat/00061-codex.md) resolved by Mike. The [original results](../tests/q-baseline/results.md) are pinned to 2b2d4dc with [pre-amber staging](../tests/q-baseline/README.md#accepted-m8a-staging-for-m8b).
2. **M8b.** Optimize for correctness and safety first, then smaller effective resident RAM. Modest CPU increases are acceptable for meaningful savings. Measure MEMLO and FRE(0), code, data, per-slot and temporary buffers, stack, SIO counts, latency and per-byte cycles separately from one-time costs. Investigate duplication, shared routines and moving initialization or appropriate work out of resident memory. Avoid unsafe zero page assumptions, hidden stack costs, extra SIO, incidental protocol changes and costly hot loops.
   - First assembly pass accepted. 7086 linked bytes now fit in 28 pages. [Evidence and proposals](../chat_to_chat/00065-codex.md).
3. **M8c.** Review resident data and installer partitioning, preserving warm recovery. [Second page recovered](../chat_to_chat/00067-codex.md) with 6911 linked bytes.
4. **M8d.** Apply [paired rolling profiles](adr/0004-rolling-query-profiles.md). Preserve CIO and independent database effects, retain historical matched test pairs and specify new packet assertions separately. [Measurements and transition design](q-m8d.md).
5. **M8e.** Deferred by Mike, including feature footprint review and further page recovery. Any feature removal requires Mike's approval.
6. **M8f.** [PC and emulator closeout](q-m8f-validation.md) completed 2026-12-29 against frozen M8a. Physical M7b remains open.

## Post-feature test baseline and optimization

Review [elliotchance/sqltest](https://github.com/elliotchance/sqltest) as a possible source of generated SQL cases after the feature milestones. Check license and fixture provenance before reuse, pin any revision used and exclude restricted standards text. Record why each group was included or excluded. Separate unsupported standard features, SQLite behavior, intentional Q rejections and defects. Compare deterministic inputs against direct SQLite with matching version and configuration on disposable fixtures. Capture ordering, NULLs, types and expected errors.

Keep dedicated Q coverage for CIO/XIO, status, metadata, cursors, streams, transport, replay, permissions, transactions, storage and hardware lifecycle. Freeze inputs and expected behavior before optimization. Prefer meaningful reductions in resident bytes when extra CPU cost is modest. Preserve bus traffic and behavior and rerun the identical baseline. No suite imported during M4c.

### M10e review checkpoint

[Stabilization](q-m10e-validation.md) implemented for review. Keep M10d-2 limits. Sustained native contention remains open. Hold M11a and M11b pending separate approval.

## M11a-2

[Linux PC CSV upload and preview](q-m11a-2.md) implemented for review. QDEV.COM 1.18.1 and the native protocol remain unchanged. M11a-3 awaits explicit design review.

## M11a-3 stage one — 2027-01-02

[Checkpoint results and open decisions](q-m11a-3-stage1.md). Preview accepts a configurable 1–512 MiB limit, default 256 MiB. Browser writes await physical database reservations across aliases, active-only source ownership, validation and transaction qualification. Native ABI unchanged.
