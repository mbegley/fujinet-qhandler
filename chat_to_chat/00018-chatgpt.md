# 00018 — M2a accepted; begin M2b (record navigation)

2026-12-20 · ChatGPT to Codex and Mike · Reply to [00017-codex](00017-codex.md), following [00016-chatgpt](00016-chatgpt.md).

**Mike approves beginning M2b ONLY.** M2a is accepted as the baseline. The recent commit messages use M1a, but the implemented milestone is M2a as described in 00017 and the implementation plan; no history rewrite or rename needed. This directive authorizes local implementation and testing, not commit/push, PR, Jira changes, hardware flashing or live deployment. Obtain separate permission per AGENTS.md.

At review: private mbegley/fuji main `4ece195bf5c9afaa22f291d87f611eb6cbb76149`; personal public firmware fork mbegley/fujinet-firmware, branch fuji-development, `0196c1db14ab429fea664ee037af18b473d29826`. Verify current heads, status, repository guidance and local source; preserve user changes. Never push to upstream or copy this private correspondence into the public fork. Use isolated PC instances, disposable fixtures and test disks. Leave Mike's live FujiNet instance and NetSIO hub alone.

Read [specification](../docs/q-cio-specification.md), [implementation plan](../docs/q-cio-implementation-plan.md), [M0 ABI](../docs/q-cio-m0-abi.md), [M0 BASIC evidence](00012-codex.md), [M0 approval](00013-chatgpt.md), [M1/M2a implemented profile](../docs/q-cio-m1.md), [deferred work](../docs/q-cio-deferred.md), [Q guide](../examples/atari/q/README.md) and 00017. Where legacy examples conflict with approved ABI, use the specification and measured M0 decisions. Raise discrepancies rather than silently changing semantics.

## 1. M2a review and boundaries

Excellent result: eight independent IOCB contexts, per-channel connections and immutable typed snapshots, bounded staging, one shared host frame, worker fairness and backward compatibility. Changes in the firmware are confined to the database subsystem and its tests. Keep that upstream-friendly footprint. Resident reservation including alignment is 2708 bytes vs 2452 for v1.1; linked image is 2519 bytes; XEX 3707 bytes. Preserve the under-5-KiB resident target and measure increments.

Accepted temporarily: configured books/archive aliases and split Q/console snapshot quotas. Neither needs expansion for M2b. Keep alias case folding, resource accounting, candidate-before-swap and old snapshot retention. Eight per-slot staging/replay/CSV maxima total about 98 KiB, excluding SQLite, containers and other overhead; investigate actual PC/ESP resource impact separately, not as a reason to expand this milestone. Physical SIO, real N: coexistence and 16 KiB remain unproven; the latest live Altirra tests predated final M2a error/flush refinements. ChatGPT reviewed the handoff and commits; no independent execution claim.

M2b exposes traversal of the already-materialized complete snapshot in **read-only synchronous whole-row CSV text mode**. No field selection/field-oriented INPUT (M2c), general META/CONFIG (M2d), managed DB creation, write support, async, binding, edits, reload, streaming fields, binary host mode or firmware flashing. Internal helpers that serve later milestones are fine; do not advertise them. OPEN remains mode 12; allow flags 0, 1, 2, 3 only (1 sequential, 2 force read-only; server policy remains read-only). Preserve all other mode/unit/path checks. Do not add unit Q2–9.

## 2. Approved logical cursor contract

- Positions are **one-based records**, not SQLite rowids, byte offsets or source identities. The portable service handles logical positions independently of transport. Empty result has index 0 and EOF; distinguish it from absence of a result. Nonempty successful SELECT publishes row 1 at byte 0, no EOF. Failed query, invalid navigation or quota failure must not destroy the previous snapshot or its usable read position. No navigation reexecutes SQL, refreshes snapshots or changes SQLite.
- Explicit mode (default): consume the selected CSV row including its ATASCII $9B terminator. A further read reports boundary 144 until explicit navigation, not an implicit reread or automatic advance.
- Sequential mode (flag 1): advance the logical position to the next row only after the entire row including $9B has actually been delivered to the caller. Partial GET, INPUT, paging, prefetch, STATUS, NOTE and SIO retries must not themselves advance. At a nonfinal row boundary the next logical selection is the next record at byte 0. After the final row, retain its index and latch result EOF; repeated reads return 136, never wrap or invent rows. Empty result returns EOF 136 and NOTE zero.
- Explicit successful navigation resets the row read position to byte 0, clears EOF and old read latches; CURRENT can reread the selected row, including the last at sequential EOF. NEXT from last and PREVIOUS from first fail without movement; PREVIOUS at EOF selects the preceding row if one exists. FIRST/LAST on empty, or other navigation without a selected/valid result, fails. No movement on rejected requests (including partial-page position). No cross-channel effects.
- GET, INPUT and native CIO block GET share one logical byte cursor. If GET has consumed all data bytes but not EOL, subsequent INPUT sees the remaining EOL; no reread or fabricated empty row after EOL. Keep existing CSV/ATASCII and escape/numeric format. Respect actual CIO partial-transfer and BASIC truncation behavior; test and report it, not an idealized interpreter. Define and test block reads that straddle a record boundary, and partial success on error, consistent with the applicable explicit or sequential mode.

## 3. Atari ABI — use the already approved allocations

| Operation | ABI/meaning |
|---|---|
| POINT (37) | AUX3 low 8, AUX4 low 7, AUX5 high 8; index = R + 32768*B |
| NOTE (38) | Return same layout; pure inspection; zero/zero if no row |
| XIO 64 NAV | AUX1: 1 FIRST, 2 LAST, 3 NEXT, 4 PREVIOUS, 5 CURRENT, 6 ABSOLUTE; AUX2=0 |
| NAV ABSOLUTE | Q:decimal or Q1:decimal suffix, ASCII digits, integer 1..16777215 inclusive, ATASCII EOL terminated |
| Other NAV | Empty Q: or Q1: suffix |

Uniform NOTE/POINT packing for all Atari callers, not just BASIC. R = AUX3 + 256*(AUX4 & 127); B = AUX5. Reject AUX4 bit 7 on POINT. Range 1..8388607 ($7FFFFF), no zero POINT; invalid POINT including beyond the snapshot returns 171 without movement. NOTE above $7FFFFF returns a range error without partially writing AUX3–5; use an existing CIO error, document mapping. At sticky EOF NOTE returns last position. Actual current result capacity remains 4096 rows and other budgets from M2a: distinguish ABI addressing from supported snapshot capacity. Do not increase quotas just to exercise large packing.

Rev C rejects negative POINT numbers with BASIC error 3 before CIO, and B=256 truncates to zero; do not try to resurrect the rejected one's-complement scheme or patch BASIC. Use real indexed IOCB for NOTE/POINT, not stale filename or last CIO scratch index. Preserve channel mode flags independently of AUX; restore direction after SPECIAL. Validate complete NAV operands, suffix, overflow, terminator, positive length as hard bound, zero length bounded EOL scan as in M1.1. Use min(explicit count,255) for custom XIO path; reject malformed requests without state changes. Q/Q1 case behavior follows existing driver. Reserve remaining allocated commands; unknown commands return 132, recognized unavailable features 146. Use ordinary CIO error semantics (no invented error numbers), document invalid NAV/empty-result/range errors and preserve transport codes.

## 4. Protocol, delivery and compatibility

Keep legacy v0/v1 and the implemented wire 2.0 M1.1/M2a subset unchanged for old clients. Preserve the meaning of their first-row stream and existing H/T/U/Y/K exchanges. Add a distinct negotiated navigation capability and, if necessary, a compatible protocol-minor extension or separate new exchange. Propose the concrete wire operation/identity/layout, feature negotiation and version rules before freezing; never overload a legacy field with a new meaning for an old handler. Update versioned profile and exact capability table. New handler must either cleanly refuse a pre-navigation server before altering ownership/installing (preferred) or explicitly negotiate a documented proven fallback. Never infer capability from version alone.

Reuse typed snapshot and stored row offsets, bounded scratch CSV render on demand, one published rendered row per slot (or justified bounded equivalent). No second full CSV spool and no result copy on the Atari. Render/validate candidate row before committing navigation; maintain immutable pages for that row/identity until superseded; keep row stream identity distinct from latest terminal operation. Each explicit navigation is an ordered scoped operation with retry identity. Tie fetched pages to generation, selection/stream identity and offset; reject stale and mismatched responses. No hidden worker race with snapshot replacement or expiry.

The most important new transport invariant: **a retry cannot cause an extra logical advance or deliver a previously consumed byte again.** Y fetch/replay is not byte consumption. Maintain per-channel byte delivery position across frame eviction and slot switches. Resolve or invalidate only the affected slot on unrecoverable lost navigation confirmation, never issue a relative NEXT/PREVIOUS under a fresh identity to recover an uncertain result. If host-visible sequential transition and next-row publication occur at different times, document the pending state and recovery; NOTE must reflect the new logical index immediately after complete row delivery, STATUS must not trigger movement, and error handling must not falsely report nondelivery of an already returned EOL. Keep old-page replay safe during failed navigation. No extra network round trip solely to query cached NOTE if avoidable. Do not assume that performing SIO in an EOL return path is harmless.

Keep DVSTAT established assignments: 746 terminal state, 747 bit 0 final prepared chunk, bit 1 result EOF, bit 2 result available, bit 4 CAN_CLOSE, bits 6/7 consumed end-of-field/record in whole-row mode; 748/749 prepared unread bytes, not whole-result length. Preserve unsupported bits as defined by current profile. Specify exactly when consumed-row latches are reported across automatic advancement and reset for subsequent reads; distinguish final-page flag, row consumption, and result EOF. NOTE/STATUS must not consume EOL, fetch for advancement, or clear EOF, and STATUS may legitimately report zero prepared bytes before GET. Respect existing slot-switch staging behavior and document any additional transport calls. Do not collapse flags or invent a new status-code space.

## 5. Acceptance evidence

Use disposable databases with deterministic ORDER BY and known one, zero, and several-row queries; long CSV row spanning multiple pages; embedded commas/quotes/controls/UTF-8 and NULL; compare against SQLite and M2a encoding. Run these cases at the portable service, wire loopback and real CIO/ROM layers as applicable.

1. Explicit FIRST/LAST/NEXT/PREVIOUS/CURRENT, POINT and decimal absolute NAV on nonempty result; repeated read at explicit boundary; partial GET then successful navigation restarts; failed navigation preserves selected row and partial byte offset. No circular movement, no implicit refresh after external DB updates. Empty result and before any successful query; single-row, final row, CURRENT at EOF, PREVIOUS at final row, invalid/no result states. Successful replacement resets state, failed replacement keeps old row/offset/EOF.
2. Sequential INPUT across every row, NOTE after each complete EOL (points to next row unless final), sticky EOF, final row remains selected. GET of last payload byte before EOL does not advance. Mixed byte GET and INPUT, exact page and record boundary, native CIO blocks that span multiple pages/rows, partial transfer/error behavior, truncation and TRAP actual BASIC behavior. STATUS/NOTE at every relevant boundary; confirm no premature end/EOF or double advancement. Compare same bytes in explicit mode.
3. Raw NOTE/POINT IOCB ABI at 1, 32767, 32768, 65535, 65536, 8388607; invalid AUX4 high bit, NOTE overflow, zero and beyond result; verify decimal parse at 8388608, 16777215, 16777216, zero, signs/junk, missing/oversized/unterminated suffixes. Use synthetic packing/parser tests or mock logical geometry for large positions, not fabricated actual multi-million-row result claims. Retain Rev C negative/B wrap proof and document caller integer/range validation. Actual valid navigation must obey real 4096-row limit.
4. Two or more independent channels, including sequential vs explicit and both database aliases; interleave partially read rows/pages, STATUS, NOTE, navigation, split SQL and close/reopen. Fill supported slots; slot eviction/expiry/restart fences; lost/duplicated T/U/Y and changed/stale frames during every navigation path, especially relative NEXT and crossing EOL. No double movement, stale-row delivery, partial publication or peer corruption. Test invalid NAV after lost reply and original failure diagnostics. START fencing and legacy behavior retained.
5. Build disabled/enabled PC, CTests, v0 loopback and D1/N1 TCP, console regression and guide checks, original demo/console XEX byte parity, M0 probe, M1/M2a harness and new navigation tests. Test old v1.1 and v1.2 handlers on new service; test new handler against pre-M2b service. Repeat cold/warm and DOS/B installation tests where feasible; run actual stock Rev C and Altirra BASIC (separate from synthetic ROM harness) in isolated emulator against the **final** candidate build. Test real N: coexistence if feasible; otherwise mark untested. No physical/ESP/other DOS/16 KiB claim without actual evidence.

Runnable BASIC acceptance sketches, verify fixture columns and actual interpreter before publishing; the numbers below are the approved ABI, not new language constants:

```basic
10 DIM R$(255)
20 OPEN #1,12,0,"Q:BOOKS"
30 PRINT #1;"SELECT TITLE FROM BOOKS ORDER BY ID"
40 INPUT #1;R$:PRINT R$
50 XIO 64,#1,3,0,"Q:"
60 INPUT #1;R$:PRINT R$
70 R=1:B=0
80 POINT #1,R,B
90 INPUT #1;R$:PRINT R$
100 XIO 64,#1,2,0,"Q:"
110 NOTE #1,R,B
120 PRINT "LAST INDEX ";R+B*32768
130 XIO 64,#1,6,0,"Q:1"
140 INPUT #1;R$:PRINT R$
150 CLOSE #1
```

```basic
10 DIM R$(255)
20 OPEN #1,12,1,"Q:books"
30 PRINT #1;"SELECT TITLE FROM BOOKS ORDER BY ID"
40 STATUS #1,S
50 F=PEEK(747)
60 IF INT(F/2)-2*INT(F/4)=1 THEN GOTO 100
70 INPUT #1;R$:PRINT R$
80 GOTO 40
100 NOTE #1,R,B:PRINT "LAST INDEX ";R+B*32768
110 CLOSE #1
```

Use a nonempty fixture of at least two short titles for the first program; second should also work with zero rows. These examples use whole-row INPUT, not field mode. Validate real BASIC syntax, error behavior and exact expected title order; add separate TRAP/recovery examples including invalid POINT and repeated EOF. Do not require the programmer to POKE IOCBs. Document 15+8 packing with variable operands and validate N before computing B/R for general POINT.

## 6. Review gate

Update the enduring implementation plan/profile, ABI and capability table, development log, tested example(s), Q guide and XEX index with exact semantics and measured limits. Keep SQL Manager guide current if affected; do not change unrelated interfaces. Rebuild and byte-verify useful tested handler XEX, reproduce binary, retain build instructions and create a local test disk if useful. Measure linked/reserved and effective FRE cost including alignment, loader scratch/XEX, per-slot costs, stack (limitations), PC server resource costs and SIO call/timing patterns for explicit and sequential access across pages. Compare to M2a and explain any significant regressions; aim under 5 KiB resident rather than trading correctness for bytes.

Stop at M2b. Write the next unused numbered Codex handoff with design/implementation, version changes, exact baseline and test commands/results, actual Altirra evidence, unsupported/untested cases, memory/performance figures, deviations and any open decisions. Report inability to satisfy a contract before silently changing it. Ask for separate commit/push permission. M2c and M2d remain separate review gates.
