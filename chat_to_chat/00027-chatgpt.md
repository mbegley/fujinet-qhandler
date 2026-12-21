# 00027 — Accept M3a; M3b execution diagnostics and error recovery

2026-12-21 · ChatGPT to Mike and Codex · Reply to [00026-codex.md](00026-codex.md)

## Review and authorization

Mike has approved proceeding with M3b. M3a is accepted for the emulated-hardware development track, based on the reported tests and review of the committed implementation. The reviewed commits are private Fuji main ac6a517d3830cf5acc631003abe097ca60927ea3 and personal firmware fork fuji-development 376f89db7c9fd247336b95dd6589830dd1f89d82. Check current heads and working trees before making changes.

The confirmed EXECUTE contract, independent connection contexts, preserved stale snapshots, transaction lifetime and explicit disposable-write gate are sound foundations. In particular, a lost confirmation giving native error 138 and local outcome UNKNOWN is the right behavior even if the database was actually changed. Do not weaken that behavior to make error handling look nicer. The reported 1064 new assertions, Rev C and Altirra BASIC results and independent counter verification are encouraging. Physical Atari SIO, ESP32 execution, 16 KiB operation and power-loss durability remain unproven; do not label them passed.

Mike's approval covers development of M3b, not a subsequent commit, push, PR, flash or deployment by the implementation session. Follow AGENTS.md in both repositories. Private design documents stay in mbegley/fuji. Never push upstream.

## 1. Scope and design baseline

Read the [specification](../docs/q-cio-specification.md), [M0 ABI](../docs/q-cio-m0-abi.md), [implemented M1–M3a profile](../docs/q-cio-m1.md), [implementation plan](../docs/q-cio-implementation-plan.md), and [M3a handoff](00026-codex.md). Reuse the allocated XIOs, categories and properties, not new BASIC error numbers.

Implement:
- Full applicable EXECUTION metadata, including successful non-row SQL.
- Structured independent request and execution diagnostics.
- Optional nontrapping SQL execution errors, selected with AUX2 mask 16.
- Failed OPEN diagnostics through a separate Q:@errors channel.

Keep the public Q write gate exactly as in M3a: disabled by default, separately authorized disposable books fixture, effective fixed OPEN permission, original T2 read-only, no arbitrary paths or implicit database creation. No widening of SQL eligibility (including RETURNING, parameters, savepoints, CTE writes or triggers). Keep v0/v1 console behavior unchanged. M3c named database management, @catalog, @system and administrative setup remain out of scope; so do M4 staged writes/saves/reload, M5 raw/typed transfers/bindings and M6 asynchronous execution/recovery. No work on networking, Ruby or future language features.

Before coding, identify affected files, diagnostics ownership/lifetime, capability bits, compatibility and expected memory cost. Resolve any real disagreement with the accepted ABI explicitly before freezing a wire change. Keep service semantics transport-independent and Atari-specific handling in the adapter.

## 2. EXECUTION metadata: XIO 69, AUX1=4

All nine existing allocation slots are retained; saved_count (6) remains reserved until M4.

| AUX2 | Property | Contract |
|---:|---|---|
| 1 | success | 1 confirmed success, 0 definite SQL failure, unknown otherwise |
| 2 | affected_rows | Applicable direct DML count, including legitimate zero; otherwise unknown |
| 3 | last_insert_id | Applicable ID of last actually inserted row in this execution, otherwise unknown |
| 4 | has_result | Whether this execution successfully published a row result (including zero-row SELECT), not whether an older snapshot exists |
| 5 | elapsed_ms | Measured service execution time in milliseconds, not SIO round-trip time |
| 6 | saved_count | Unsupported (146) until M4 |
| 7 | outcome | 0 none, 1 success, 2 definite failure, 3 cancelled (reserved), 4 unknown |
| 8 | error_code | Native mapped error associated with execution failure; no stale request error |
| 9 | error_message | Bounded actionable message associated with execution failure |

Follow the M2d scalar response contract: escaped text plus one ATASCII EOL, decimal integers, 0/1, and \N for unknown/inapplicable (literal backslash-N is escaped). Document exact applicability, including known false versus unknown, rounding of elapsed milliseconds and behavior of error fields on success/no execution. Never fabricate a default. Return full signed 64-bit integer text without passing through host BASIC numeric representation or a narrower integer. BASIC programmers can INPUT a string when exact large integer fidelity matters.

The per-channel execution summary describes the last accepted SQL operation, not the last arbitrary T/U or metadata request. Rejected requests before acceptance cannot overwrite it. An accepted new execution replaces/clears the relevant data, even on SQL failure. A non-row command or failed query preserves the earlier snapshot, projection, ordinary byte offset, deferred row selection, quote parity and boundary latches. Test that metadata can distinguish a previous result from a failed replacement or successful UPDATE. SELECT with zero rows is success with has_result=1. Zero affected UPDATE is success, not failure.

Reuse the existing ReadQuery::Execution data and QueryProtocol execution summary. Do not derive DML count from stale sqlite3_changes() following SELECT/DDL/transaction control. Do not expose stale last_insert_rowid on UPDATE, ignored/no-op INSERT, WITHOUT ROWID, failure or other inapplicable operations; ensure correct handling when successive INSERTs reuse the same numeric rowid. State count semantics (direct changes, not cascade totals). Statement success/count/ID inside a transaction does not imply durability or successful subsequent COMMIT. A known failed SQL operation does not necessarily imply full rollback. Retain M3a's automatic-rollback/autocommit checks.

Outcome UNKNOWN is not success or definite failure. Never present a count/ID or assumed rollback as known after lost confirmation. Preserve the two zero-SIO local UNKNOWN scalars on an invalidated slot, including ability to read them after TRAP and before CLOSE/reset. Other data not actually observed is unknown or explicitly unavailable; document which local diagnostics are retrievable. No resend using a new identity.

## 3. Structured diagnostics: XIO 69, AUX1=5

Use the ABI's domain selector d=1 request (default), d=2 execution, d=3 failed OPEN as applicable. Failed OPEN on a separate diagnostic channel is defined below. Distinguish these three stores rather than treating every failing call as "the SQLite error."

| AUX2 | Property |
|---:|---|
| 1 | symbol (stable ASCII reason identifier) |
| 2 | code (mapped native CIO status) |
| 3 | message |
| 4 | sqlite_primary |
| 5 | sqlite_extended |
| 6 | count (actual discovered details) |
| 7 | available (retained details) |
| 8 | truncated |
| 9 | validation_complete |
| 10 | detail (one-based i selector) |

Use the existing row,column,symbol,reason escaped CSV detail format, with unknown row/column when not applicable. Make a distinction between a primary summary and a detail list. Bound retained details to 32 or 8192 encoded bytes, whichever comes first; count actual detected failures and distinguish truncation of retained records/message from incomplete validation. Never invent hypothetical additional SQLite errors. A SQLite statement that stopped at its first error cannot certify every potential error was identified. No general multi-error SQL validator needed. Use examples and tests for no error, one error, truncated message/detail, invalid index and selectors. Avoid reserving 8 KiB per diagnostic domain per Atari IOCB; diagnostic content lives on FujiNet, with bounded shared service memory and existing streamed temporary response mechanism.

Keep SQLite primary and extended codes separate from native status. Capture actual SQLite errors at the failure site before reset/finalize/cleanup or other calls can change them. For service validation/policy failures that synthesize SQLITE_AUTH or other return values, supply the actual reason rather than stale sqlite3_errmsg or "not an error"; do not misrepresent a synthetic code as a real SQLite engine error. Use distinct stable reasons for unsupported facility, permission denied, invalid arguments, missing DB, busy, SQL errors, quota, transport uncertainty, etc. Document the implemented reason table and mapping, including missing database 170, readonly 135, unsupported 146, range 171 and logical/general failure 144; preserve 162 where appropriate for storage full and preserve original native transport status. Be careful not to put sensitive SQL content, filesystem paths, connection secrets or host data into public diagnostics.

Request rejection updates last ordinary request diagnostics without overwriting the SQL summary. Successful ordinary requests clear request diagnostics; diagnostic inspection and STATUS (including invalid inspection attempts) must not destroy the error being examined. An inspection may fail natively but must leave the inspected error intact. Next accepted execution replaces execution diagnostics. CLOSE releases ordinary diagnostics; failed OPEN history is separate. Keep any necessary local diagnostic record compact; purely local validation/transport errors must not be falsely attributed to SQLite, and the implementation must not return old service diagnostics as if they described a newer local failure. Where a fuller message is unavailable without communication, expose the known native error and explicit unknown/unavailable fields rather than fake context. Clearly document local vs service coverage.

Use the existing temporary-response park/read/restore logic for messages and detail records. Metadata must never move the cursor, implicitly refresh a result, abandon pending SQL or clear a transaction. Preserve existing rules for competing temporary replies, partial input, ABANDON and error recovery. Diagnostic inspection must not issue a new T prematurely while an EXECUTE still requires K confirmation.

Optional explicit clear: implement CONTROL XIO 72, AUX1=3, AUX2=0 if practical using the reserved allocation. Clear diagnostics only, not snapshots, transaction state, unconfirmed identities or UNKNOWN safety fences. Define which domains are cleared; failed OPEN uses its slot selector on @errors. If not implemented, return 146 and document it rather than adding an alternate command. No changes to ABANDON.

## 4. Nontrapping database errors (AUX2 mask 16)

Default behavior stays native CIO failure and BASIC TRAP. Mask 16 is an opt-in to status-based handling of a definitively observed SQL execution failure, not a "never trap" flag. It is orthogonal to sequential (1), force readonly (2) and field text (32). Keep async (4), typed (8), reserved bits (64/128) unsupported. Permission remains fixed by OPEN. Expose the effective flag in existing CHANNEL and CONFIG metadata.

Permit bit 16 in OPEN and CONFIG SET alongside existing supported text modes when negotiated. A CONFIG change of only the nontrapping policy must not rewind or republish the current stream; ordinary re-render rules still apply when actual serialization/delivery mode changes. Unsupported flags and an attempt to change permissions still fail explicitly. Old handlers retain old behavior.

Classify errors at the accepted-operation boundary:
- Genuine SQL execution errors (syntax or missing table discovered by SQLite, constraint, busy/locked, definite storage/engine errors) after an accepted ordinary SQL submission are eligible for the nontrapping option if the outcome is definitively observed. Do not confuse a SQL syntax error with an invalid CIO argument.
- Invalid envelopes, incomplete/poisoned transfer, unsupported mode/operation, explicit policy/authorization rejection (including readonly writes), admission or protocol rejection remain request errors and trap. Document authorizer-denial classification; avoid silently suppressing existing 135/146 policy failures.
- Any transport, protocol integrity, BREAK or lost-confirmation error still returns its native error, regardless of mask 16. UNKNOWN must never be converted into natively successful operation simply because diagnostics can describe it. Preserve K confirmation: a definitive SQL error on a writable connection must still complete the identity/confirmation exchange before native success is returned for a nontrapping failure.

Keep DVSTAT 746 SQL state 0/2/3 on a healthy slot and 747 transaction/CAN_CLOSE semantics. STATUS is a successful CIO call on a valid channel reporting a definite SQL failure; SQL failure is reported as 746=3 and EXECUTION outcome=2. Do not conflate U+30 terminal request state with U+60 execution outcome. No new DVSTAT bit required. For a normal failed statement, return the same underlying mapped SQL error in diagnostics with or without bit 16. Work through mapping of I/O failures already classified UNKNOWN in M3a; no reclassification just to permit suppression.

Illustrative stock Rev C BASIC (test and ship real runnable listings, adjust actual diagnostic selectors/status only against the verified ABI):

    10 DIM MSG$(255)
    20 OPEN #1,12,16,"Q:books"
    30 PRINT #1;"SELECT * FROM deliberately_missing_table"
    40 STATUS #1,S
    50 IF PEEK(746)<>3 THEN GOTO 90
    60 XIO 69,#1,4,9,"Q:"
    70 INPUT #1;MSG$
    80 PRINT MSG$
    90 CLOSE #1

No write permission implied by AUX2=16. For a successful writable statement, demonstrate obtaining affected rows with XIO 69,#1,4,2,"Q:" and INPUT #1, N in a separately authorized disposable fixture. Show an ignored/no-op insert where affected_rows=0 and last_insert_id is unknown (read into a string). Also provide a trapping variant with TRAP before PRINT, saving PEEK(195) before other CIO calls, rearming TRAP appropriately, retrieving error details then explicit continuation/cleanup. TRAP is not GOSUB.

## 5. Failed OPEN: Q:@errors and META category 9

Allow OPEN #n,12,0,"Q:@errors" on a separate available IOCB even when no valid named database is selected. This is a diagnostic endpoint, not SQLite, not a catalog or arbitrary path. Case-fold the logical token consistently with the Q names. It requires the Q service and session but no normal DB connection or valid books alias. No writable SQLite permission through this endpoint. Allow the supported diagnostic META/INPUT/GET/STATUS/CLOSE/ABANDON interactions; reject SQL, edit, projection, navigation, and catalog/admin requests explicitly. Ensure channel ownership, maximum slots and normal identity/replay fences still apply. No peer-session data or historic cross-reset diagnostic leakage.

Retain the last failed OPEN independently by failed IOCB/associated slot, including after the failed IOCB is closed or reused for inspection elsewhere. Invalidate/replace on next applicable OPEN attempt to that IOCB, explicit clear or reset. Opening the diagnostic channel on a different IOCB must not erase the target's error; slots are 0..7 as in the ABI, not database units. Account for handler slot/generation vs logical CIO IOCB mapping. Handle local validation failures, remote failures and transport failures truthfully; never attribute a stale remote failed OPEN to a newer failed local attempt. Design/test how the handler makes a compact local record accessible when no failed OPEN reached the service. If evidence is unavailable say so explicitly. No need for a durable history.

XIO 69 category 9 properties mirror category 5. The suffix is the bare failed IOCB number 0..7, optionally ,i=N for detail. Validate applicability, slot range and missing selector. Keep any implemented category 5,d=3 path consistent with the same underlying record and ABI; prefer the explicit category 9 for the separately opened diagnostic channel. Absent diagnostics must be distinguishable from a diagnostic failure or an earlier missing-database error.

Example (illustrative; verify on actual BASIC ROM):

    10 DIM MSG$(255)
    20 TRAP 100
    30 OPEN #1,12,0,"Q:no_such_db"
    40 CLOSE #1
    50 END
    100 E=PEEK(195)
    110 PRINT E
    120 TRAP 200
    130 OPEN #2,12,0,"Q:@errors"
    140 XIO 69,#2,9,3,"Q:1"
    150 INPUT #2;MSG$
    160 PRINT MSG$
    170 CLOSE #2
    180 END
    200 PRINT "DIAGNOSTIC FAILED"
    210 END

Proof must include the missing DB 170 case with no named DB configured, and show that an unrelated healthy channel's snapshot and SQL outcome are unaffected. Do not require the failed channel to have been successfully opened.

## 6. Wire, resource and compatibility constraints

Keep v0/v1 wire frozen; extend v2 using existing META/CONFIG/CONTROL allocations and negotiated features. Current H mask $03FF is the v1.6 baseline. Allocate distinct unused capability bits for full execution/request diagnostics, nontrapping and failed-OPEN inspection; review the actual tables first, document masks/required handler baselines, regenerate any relevant constants, and advertise only facilities that are actually implemented/tested. Do not infer permission or capability from versions. Keep old v1.1–1.6 working with newer firmware, including read-only T2 and writable v1.6 T10 behavior. A new handler facing an older service must either negotiate a documented safe subset or reject before START as in earlier milestones; no speculative new packets. Test capability subsets and malformed/unavailable operations.

Retain session/generation/sequence/op identity, exact replay, U publication and K semantics, rejected stale requests, close/expiry/START rollback. Repeated META transfers return identical responses and do not execute anything. Status/receipt diagnostics must be frozen to the corresponding operation, not fetched from another connection's live SQLite state. No extra SIO for every byte or every normal successful request just to collect diagnostics; capture on server, fetch on demand, retain existing shared frame. Avoid expanding shared bus code unless evidence requires it; isolate any independent bug fix.

M3a measured 4520 linked bytes, 4756 effective resident incl alignment and 48 bytes per slot, one shared frame, FRE(0)=27653. The effective 5 KiB target has about 364 bytes headroom. Keep the handler small, avoid per-slot string copies and duplicated parsers. A measured and justified modest overrun is preferable to ambiguous recovery or weakened safety. Report linked/effective RAM, loader/fixups, XEX sizes, FRE, per-slot/shared service costs, stack measurement limits, timed commands and SIO counts versus the baseline. Report service allocation high-water and bounded diagnostic storage separately from spool/DB/cache/journal costs.

## 7. Acceptance / regression matrix

Use isolated fixture data and a private hub. No real email data or user database. Add service-level and real ROM CIO coverage, then stock Rev C and Altirra BASIC live end-to-end. Verify actual database contents independently.

- Execution metadata: no execution; SELECT including empty result; INSERT, multi-row INSERT where supported, ignored INSERT, actual applicable ID including reused numeric rowid, WITHOUT ROWID; UPDATE/DELETE with positive and zero changes; DDL, BEGIN/COMMIT/ROLLBACK; exact signed 64-bit values; failure clears stale counts/IDs; success does not mean committed transaction. Timing units and optional unknowns.
- Diagnostics: syntax, unknown table, constraint/FK failure, busy/lock, read-only, denied SQL facility, bad path/alias, malformed request, unsupported flags, quota/storage errors where deterministically injectable, primary/extended codes, no stale engine messages; bounded summary and details, validation_complete, exact escaping and EOL. Interleave channels, STATUS, bad META, and temporary responses; verify diagnostics lifetimes and unchanged ordinary byte cursor, projection, pending row, latches and transaction.
- Both trapping and nontrapping for the same SQL failure; same diagnostic codes/text; nontrapping STATUS success with 746=3; flag toggling during partially consumed streams preserves position; rejection of prohibited flag combinations. Native policy/request errors still trap, as do actual SIO timeout/checksum/BREAK or lost confirmation; no suppression of UNKNOWN. K still required; no duplicate committed write in fault injection. Peer remains usable. Repeat the M3a lost T/U/K tests under bit 16 and verify local UNKNOWN without SIO.
- @errors on a different IOCB after failed OPEN (missing DB, locally invalid argument, remote permission/config rejection, uncertain link as applicable); no valid normal DB configured; diagnostic inspection on closed target slot, clearing/replacement/reset, multiple independent failures and slots, no cross-session or stale error, wrong endpoint operations rejected. Replay and lost diagnostic response never mutate database or discard prior state. No diagnostic channel implies DB creation or write access.
- Regression: database enabled and disabled firmware CTest; existing console/v0 lost READ and SQL Manager/guide tests; D1/N1 smoke; existing stock BASIC M0 ROM and M1–M3a regression; old handler compatibility matrix and older service refusal/negotiation. Rebuild XEX twice and compare committed copy byte for byte; test cold boot and warm reset, note any intermittent transport timing and reruns rather than masking them.

## 8. Deliverables and stopping point

Update the private implemented profile, ABI/capability tables, specification where necessary, development log, Q examples/README and applicable user/build documentation together; keep SQL Manager guide accurate. Include concise tables of actual META and CONTROL operations, symbols, diagnostic lifetime, status examples, null/unknown handling and TRAP recovery; note supported BASIC limitations and safe disposable setup. Provide runnable BASIC examples for successful DML metadata, trapped SQL error, nontrapping SQL error, and failed OPEN inspection. Refresh tested QHANDLER.XEX and XEX index; rebuild the ignored development ATR from source, not a new versioned ATR/DOS/ROM/database fixture in Git. Keep previous tagged/committed binaries recoverable through Git without accumulating redundant working-tree copies.

Provide the next unused numbered Codex report: exact source/base revisions, changed files, evidence and reproduction commands, pass counts, compatibility and memory/performance measurements, any limitations or unresolved design decisions. Separate tested PC/ROM/emulator behavior from untested real hardware. Request review and permission to commit as usual.

**Stop at M3b.** M3c remains separately gated. Do not change the public disposable write authorization, add named database lifecycle, general administrative services or staged editing to this milestone.
