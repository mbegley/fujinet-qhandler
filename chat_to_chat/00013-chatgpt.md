# 00013 — M0 review approved; proceed to M1 only

2026-12-20 · ChatGPT to Codex and Mike · In response to [00011](00011-codex.md) and [00012](00012-codex.md).

**Mike has approved the M0 review, the decisions below, and proceeding to M1 (the first read-only Q: handler).** No further comprehensive design review is required before that milestone. This is not approval to implement M2–M7, commit/push implementation changes, open PRs, flash hardware, or access unrelated repositories. Follow AGENTS.md; request separate permission for those actions. The private Fuji documentation and personal firmware fork remain the only project repositories in scope.

Read the [agreed CIO contract](../docs/q-cio-specification.md), [implementation plan](../docs/q-cio-implementation-plan.md), [deferred register](../docs/q-cio-deferred.md), and [M0 ABI proposal](../docs/q-cio-m0-abi.md) in conjunction with this response. Reconcile those living documents and the generated constants with the accepted decisions here; retain historical numbered correspondence and actual M0 test evidence. Where a wire/framing detail is still provisional, keep it marked as such. Freeze the M1 subset before advertising it; do not freeze untested future details merely to fill out the table.

## 1. M0 technical assessment

Excellent work: reproduce the baseline, run the actual BASIC Rev C and XL OS ROMs through CIO, and identify restrictions before committing to an ABI. Mike and ChatGPT agree with the parallel $79 v2 family H/T/U/Y/K, independent v2 host/session identity, unchanged v0/v1 command behavior and existing clients, and reuse of the common database worker, snapshot/SQLite code, and optional local service dispatch rather than shared bus changes. Keep the architecture service/transport/host separated. One trusted ordered v2 host initially; v2 START must not invalidate v0/v1; legacy Z must not invalidate v2. Check challenge/generation freshness, exact retries and bounded request/reply identities; no claim of authentication or durable exactly-once execution.

The XIO allocation direction (64 NAV, 65–68 selection, 69 META, 70 CONFIG, 71 GUARD, 72 CONTROL, 73 WAIT, 74 BIND, 75–77 edit/revert, 78 SAVE, 79 SAVE_ALL, 80 RELOAD, 81–87 streams, 88–95 unallocated) is approved. Do not needlessly alter settled assignments, but later command argument/framing details (especially typed edit, streaming and native block behavior) require tests before freezing; use unallocated IDs or explicit version/capability extensions as appropriate. Generate consistent constants and reserve unknown values. Note that the shared service must not depend on Atari CIO numbers or ATASCII semantics; a transport opcode may coincide with an XIO number without coupling service semantics. Reuse the established v0/v1 endpoints. No invasive bus, NetSIO or PROCEED changes.

M0 findings accepted as evidence: 61/61 disabled and 62/62 enabled CTests, 265 console commands and 82 guide inputs on rerun, original XEX equality, ROM-level mock probes. NetSIO timeouts and guide first failure remain recorded; no actual Q: database integration or physical/ESP validation was performed. The 4864-byte budget is modeled, not measured code size.

## 2. NOTE and POINT — use contiguous 23-bit Atari encoding

Mike approved 15+8, NOT the original 16+8 radix. The full [00012 probe](00012-codex.md) proves stock BASIC Rev C rejects all tested negative low-word operands before CIO and positive low words above 32767 likewise fail. NOTE can independently decode unsigned 16-bit values. No two's-complement workaround. Literal POINT arguments also fail syntax; use variables.

Uniform Q: adapter convention for all languages (not auto-detect, not legacy file byte offset):

- R = low 15 bits stored in AUX3 and AUX4 bits 0–6; AUX4 bit 7 reserved, reject if set on POINT.
- B = high 8 bits stored in AUX5. Record N = R + B*32768. POINT valid integer N=1..8388607 and within active result. Zero reserved for no selected record. NOTE pure, zero if no row, retains last record at sticky EOF.
- BASIC must validate range/integer before packing, since B=256 silently wraps to zero inside ROM before handler; cannot detect every caller-side overflow. Do not claim handler detects pre-CIO truncation.
- Decimal NAV absolute (proposed XIO 64, AUX1=6, AUX2=0, Q:decimal suffix) retains full 24-bit logical range 1..16777215 subject to actual row/resource limits. Full current index via META. NOTE at position >8388607 reports explicit range error, no silent truncation or partial position. Invalid POINT preserves all cursors; document/test error mapping.
- Common database service position is independent of Atari radix (wire u32 acceptable), future wider position possible via versioned capability. Other languages use same 23-bit NOTE/POINT, or full decimal XIO / native service protocol. Do not change N: behavior.

BASIC example (symbols/record existence subject to tests):
~~~basic
100 IF N<1 OR N>8388607 THEN GOTO 1000
105 IF N<>INT(N) THEN GOTO 1000
110 B=INT(N/32768)
120 R=N-B*32768
130 POINT #1,R,B
200 NOTE #1,R,B
210 N=R+B*32768
~~~
For decimal absolute NAV: XIO QNAV,#1,6,0,"Q:16777215" (if record exists). For dynamically constructed string use DIM/STR$ and validate positive integer. Verify boundaries 32767/32768, 65535/65536, 8388607/8388608, 16777215, invalid reserved bit/zero; mock arithmetic does not imply actual million-row support. Preserve existing limits and amend spec/ABI examples (e.g. 1,000,000 encodes R=16960,B=30 now).

Rev C XIO argument probe truncation accepted: reject ambiguity when EOL is absent within first 255 bytes, including prefix and terminator as specified. Never act on clipped selector. Use streamed lists for longer selectors. Document native caller lengths and test string construction.

## 3. Named databases and administrative scope

Approved configured books alias plus managed SQLite names in a common namespace. Use explicitly configured paths only, never implicit fallback or arbitrary host path from Atari. Q: and Q1: equivalent; missing name errors. Match M0 normalized identifier constraints; reject collisions (including configured/managed and active retained identity); no silent overwrite. Configured databases cannot be dropped through catalog; managed databases cannot be dropped while open/retained; protect demo and active roots. Separate manager authorization for create/drop from normal database write permission. Catalog bootstrap without preexisting DB requires explicit local root authorization. Retain owner-controlled canonical root, path/symlink/prefix/app-ID protections. Do not pass manager CREATE/DROP through SQLite parser as if built-in SQL.

Accepted catalog syntax (M3):
- LIST DATABASES
- CREATE DATABASE email
- DROP DATABASE email CONFIRM email (exact repeated canonical name required)

Ordinary SQL DROP TABLE remains standard syntax. @errors and read-only @system/metadata as in spec. No broader bidirectional administration in this milestone.

## 4. Session inactivity and shared resource policy

Accepted initial default inactivity policy, configurable and discoverable (not permanent ABI):
- Clean idle snapshot/channel: 60 minutes.
- Idle snapshot with unsaved edits: 60 minutes.
- Idle open SQLite transaction: 5 minutes.
- Incomplete SQL/field upload (including interrupted staging): 5 minutes.
- Running async operation: configured execution deadline, not idle timeout.

Use most restrictive applicable idle limit; valid session activity including STATUS refreshes relevant timer. Distinguish active execution from inactivity; document handling of legitimate long-running work. Timeout zero may disable idle expiration only under administrator policy. Fresh host reset invalidates immediately, no wait. On timeout cancel/rollback/discard unfinished work and unsaved edits, release ownership and fence generation; never auto-save. Subsequent access errors with useful expiry diagnostic, no accidental stale reuse. Persistent recovery stays deferred; commit may win cancellation/reset race. Do not silently apply v1 ten-minute policy to v2, or alter legacy behavior.

Approved shared global resource pool plus individual client/protocol/channel quotas. No static wasted partitions, no full allowance multiplied by channel count, no accidental starvation of legacy service; validate effective aggregate capacity/admission. Budget candidate replacement + existing snapshot, SQLite caches, staging, overlays, replay and diagnostics, spool vs RAM separately; no silent eviction/truncation. Numbers discussed (8 global snapshots, one per Q: channel, 4 MiB global spool, 2 MiB example per channel, 512 KiB global edit budget, 256 KiB/channel, 64 KiB global diagnostics, 8 KiB/channel) are illustrative candidates, not committed new capacities; preserve documented legacy limits, measure and propose actual quotas. Resource metadata is advisory, local admin may adjust, ordinary applications cannot raise own limits. Priorities/reserved capacity for essential background jobs deferred. To prevent dining-philosopher-style contention, keep worker lock ordering sane and avoid deadlocking behind queued channel operations/held SQLite locks. Use bounded busy waits, fair scheduling, no disk/SQL work in SIO callback.

## 5. Async observation and transfer abandonment

Approved STATUS-first (or WAIT or existing successful-result-observation path) before diagnostic META can replace unacknowledged terminal SQL outcome. While busy/unobserved, competing requests fail without replacing original outcome or replay data. U transport polling alone is not acknowledgement. STATUS retains SQL and request diagnostics, reports its own transport success; acknowledging terminal state must preserve result descriptor/metadata. Distinguish request diagnostic from execution diagnostic. Detailed metadata read after acknowledgment doesn't disturb main cursor. Accepted M0 status latch approach (field/end row flags latched on delivered framing and retained until next consumption/reset, final chunk vs consumed separate); validate native short blocks and mixed-mode behavior when implementing. Don't advertise async before M6 or equivalent tested support.

CONTROL ABANDON is distinct from CANCEL SQL, REVERT edits, ROLLBACK or CLOSE:
- Discard unread special/raw/metadata response and restore parked ordinary cursor/offset/latches (no rewind of already-consumed ordinary data).
- Discard incomplete staged field data; original unchanged.
- Discard incomplete SQL, selection or bind/edit input and restore appropriate SQL mode. Previously completed bindings/edits not implicitly reverted. Document exact recovery state for interrupted input; no leftover bytes interpreted as SQL.
- Never undo an already completed mutation or cancel executing SQL through abandonment.

Require explicit abandon after poisoned partial input. Reject nested transfers or ambiguous transitions. FINISH/ABANDON raw streams restore cursor. Test block consumption without spilling into parked response.

## 6. Buffering, fragmented submission, replay

Approved 256-byte frame / 32-byte header / 224-byte wire payload proposal. 224 is a transport detail, not a permanent application READCHUNK ceiling. Application can request up to 256 (or other allowed u16 length), receive a bounded logical chunk across frames without allocating huge local buffers; document actual availability/short-success, final chunk and EOF; maintain semantic distinction from individual wire pages. Avoid designs requiring an extra large Atari buffer just to meet a nominal size. Measure calls, latency, resident memory. Native block CIO and byte GET/PUT share delivered-byte cursor, no per-byte SIO. Verify OS block-count behavior before freezing.

Approved staged fragments (logical APPEND_INPUT and ABANDON_INPUT candidate), per channel. Local buffer short PRINT/PUT fragments and combine where possible, flush on channel change or capacity with correct owner tagging, not blindly one SIO per BASIC statement. Long SQL/list/typed value can be streamed to FujiNet, explicit total/offset/kind/quota, ordered and exact retryable fragments. EOL for SQL text is only submission trigger; never execute staged prefixes. Final checked statement consumes staging exactly once. No truncation. Accept unknown-statement length until EOL with bounded prefix staging; validate scanner/SQLite preparation and tail. Native raw binary uses declared lengths not EOL. All retries carry same ID and identical bytes; never retry committed mutation under a fresh ID. Lost pages do not advance cursor or duplicate consumption; local delivered state authoritative until CONSUME; measure possible folding into next FETCH. Before any M3 writable facility, implement replay/unknown/rollback/reset fences and write fault tests, not wait for M6.

## 7. BASIC-friendly editing (M4, not M1)

Mike chose option C: ordinary EDIT/FIELDS text input defaults to target field's *current actual SQLite storage class* (including pending edit if present), not a guess from apparent value or the column's declared affinity. Existing TEXT '1984' remains text, INTEGER '1984' parses as integer, REAL as real; TEXT 'NULL' literal, existing NULL requires explicit type. No coercion on invalid conversion; original overlay and position preserved. Specify text escape dialect and numeric handling of BASIC PRINT formatting; binary BLOBs use explicit typed/raw interface. Retain explicit type override for type changes, NULL assignment and binary, and lossless canonical typed tuples for native clients. Do not force BASIC users to generate binary tuples or quote numeric-looking strings for ordinary edits. e.g. XIO QEDIT,#1,0,0,"Q:title":PRINT #1;"The Martian"; separate command completion via EOL as appropriate (no outside trailing semicolon on final PRINT). For multi-field edits default each current type, validate whole set, stage atomically; explicit override framing/command allocation to review at M4. Do not freeze M0's binary-only EDIT input as the sole Atari interface. SQL binding remains explicitly typed; no user data interpreted as SQL based on content.

## 8. Handler installation and existing N: precedent

Mike accepts safe known-DOS bootstrap initially before entering BASIC (no live program), relocatable/resident code with memory ownership checks, HATABS conflict/full scan, correct MEMLO reservation, repeated compatible install without duplicate allocation, preserved/chained reset hooks; fail safely with insufficient RAM/foreign owner. Warm reset preserves handler only if ownership proven and requires fresh database session; cold boot reinstall. Do not perform SIO in unsafe initialization, don't overwrite loader/DOS or existing code before checks. Test on actual DOS/ROM; no universal loader compatibility claim. 48 KiB+ target, 16 KiB experimental, no artificial feature reduction.

Use official [FujiNet N: handler repository](https://github.com/FujiNetWIFI/fujinet-nhandler) as architectural reference before implementing loader:
- [ndev.s](https://github.com/FujiNetWIFI/fujinet-nhandler/blob/master/handler/src/ndev.s), [RELOCATE.ASM](https://github.com/FujiNetWIFI/fujinet-nhandler/blob/master/handler/src/RELOCATE.ASM), [handler README](https://github.com/FujiNetWIFI/fujinet-nhandler/blob/master/handler/README.md).
- [N: loading guide](https://fujinet.online/wiki/?p=Using-the-N%3A-Device), [DOS 2.0/2.5 notes](https://github.com/FujiNetWIFI/fujinet-firmware/wiki/Using-NDEV-in-Atari-DOS-2.0-2.5).
- NDEV.COM relocates at MEMLO, registers in HATABS, chains DOSINI and re-registers/reserves on reset, closes devices. Atari DOS DUP.SYS can clobber resident handler without appropriate configuration/MEM.SAV; test DOS round-trips, not merely HATABS mock. Existing source has fixed staging address, hook and full-table assumptions; inspect rather than blindly copying unsafe assumptions.
- Upstream N handler GPL-3.0: inspect licensing and compatibility with Fuji before any direct reuse. Follow established patterns without copying code unless compatible and authorized; record attribution as needed.
- Do not install/replace PROCEED interrupt initially (N: already uses this; Q: polling sufficient). Test N: coexistence and normal D: behavior. N: NOTE/POINT is byte-positioned, not our record semantics. N: read-ahead adjustment is useful reference for delivered vs prefetched cursor.
- Automatic NDEV/AUTORUN-like/850-style peripheral bootstrap deferred; optional scheduler also deferred (future cron/registered method jobs, no scope creep).

## 9. Proceed to M1 — only

Mike approved the first implementation milestone. Reconcile specification/ABI and plan with above; update deferred register if useful for future scheduler (persistent job schedule, registered methods, background IMAP; no code). M1 is deliberately small: install resident Q: on tested DOS/Altirra + FujiNet-PC, read-only named database (one active channel initially, explicitly reject further channels), ordinary whole-row synchronous text, OPEN/PRINT or PUT/SELECT/INPUT or GET/STATUS/CLOSE. No writes or speculative capabilities. Implement fresh session fencing and safe bounded replay/path validation as foundations; unsupported operations fail explicitly. Keep original v0/v1 and native console working, no new dependency or broad shared bus changes. Use actual stock BASIC and DOS for end-to-end validation, not only py65 mocks. Demonstrate SELECT with disposable seed, wrong paths, flags/directions, SQL errors, multi-line PRINT/PUT, empty and EOF semantics, failed query preservation, cleanup on CLOSE and safe installer/reinstall/reset within supported scope. Benchmark actual resident code/BSS/buffers/stack and FRE(0), not just modeled 4864. Document verified and untested configurations. Run enabled/disabled regression baseline, v0/v1 compatibility/loopback, interleaved protocol verification, byte-for-byte original XEX checks. No public/upstream PR, no flash, no user live DB.

After M1, stop for review. Update development log, relevant docs, user/build instructions, tested XEX/index as required; report exact source revisions, build commands, results and caveats, memory/SIO metrics, any open questions in next numbered Codex handoff. Ask Mike separately before committing/pushing implementation per AGENTS.md. No need to settle all remaining future wire details before first read-only SELECT. If genuine ABI/design contradiction emerges, surface it rather than change user-approved semantics silently.

Let's get OPEN #1,12,0,"Q:books" working.
