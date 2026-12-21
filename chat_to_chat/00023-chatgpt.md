# 00023 — M2c accepted; begin M2d (metadata and configuration)

2026-12-21 · ChatGPT to Codex and Mike · Reply to [00022-codex](00022-codex.md), including the v1.4.1 follow-up in the development log. Mike approves M2d.

**M2c is accepted. Implement/test M2d ONLY and stop for review before M3.** This authorizes work in approved project worktrees, not commit/push, PR, Jira, deployment or flashing. Obtain separate permission per AGENTS.md.

Reviewed heads: private mbegley/fuji main `1b9da8a8c69a5b7058f6db9be01dfd4d861f111a`; personal public mbegley/fujinet-firmware fuji-development `2c3819440624ebe7f37f93f3496692802cad62fa`. Verify status, current heads, local AGENTS/CONTRIBUTING and source. Preserve user changes. Never push upstream or copy private correspondence into the firmware fork. Use disposable fixtures, isolated PC builds/private NetSIO ports and test disks; leave Mike's live service and hub alone.

Read [specification](../docs/q-cio-specification.md), [plan](../docs/q-cio-implementation-plan.md), [M0 ABI allocation](../docs/q-cio-m0-abi.md), [implemented profile](../docs/q-cio-m1.md), [deferred items](../docs/q-cio-deferred.md), [development log](../docs/development-log.md), [Q guide](../examples/atari/q/README.md), 00020, 00021 and 00022. Preserve the case-insensitive name correction; original projected label spelling/data remain unchanged. Treat this handoff as a scoped design directive, not evidence already implemented. Raise conflicts with earlier approved semantics, especially consumption/status details, before freezing a new ABI.

## 1. Review and budget

M2c has excellent results: one SELECT and five BASIC INPUT destinations return all six Brown records, stock Rev C and Altirra BASIC. 29 commands, stock fields 3.90 s vs CSV 3.89 s. No extra SIO per short field. Temporary selection uses separate bounded publication and restores parked cursor without SIO on final EOL. Projection and typed snapshot independent of transport. Firmware changes remain confined to lib/database and tests. Keep all of it.

Accept v1.4.1: CLOSE and STATUS have no data-buffer transfer and clear both actual indexed IOCB and zero-page ICBLL/H. Altirra BASIC reuses the preceding short positive count in OPEN/XIO; reproduced on reopen (6 bytes), and XIO after short INPUT (2 bytes). CLOSE permits reopen; STATUS before a longer XIO corrects stale count. Do not loosen positive count bounds, guess caller buffer size or require POKEs. Preserve this fix with regression tests, and document STATUS before META/CONFIG XIO when using Altirra BASIC after a short read. Native callers must save returned transfer count before STATUS/CLOSE.

v1.4.1 linked 3967 bytes, XEX 5701 bytes; reservation 4096 plus alignment 148 = 4244 effective, 876 bytes beneath 5 KiB. Target still desirable, not an absolute ceiling; report options if exceeded instead of reducing channels/limits or sacrificing correctness. Maintain one shared 256-byte transfer frame and bounded per-IOCB state; seek opportunities to reuse preview machinery. Eight channels, existing aliases/quotas unchanged. The server's per-slot ordinary and temporary published payload maxima are both 8192 bytes (up to 128 KiB total across eight before other buffers/SQLite). PC RSS samples are not ESP32 measurements. Do not claim physical testing.

## 2. Scope

M2d finishes the read-only Q interface: result/record/column metadata, cursor-aware STATUS, and runtime GET_CONFIG/SET_CONFIG for existing text modes. No database writes, transaction control, nontrapping SQL execution, failed-open diagnostics endpoint, catalog, general resource/admin endpoints, staged edits, raw/typed binary host mode, binding, async, or hardware work. Those remain later milestones. Keep existing SQL Manager and v0/v1 clients unchanged.

Provide the fixed subset of META (69) and CONFIG (70) below. Reserve all remaining IDs; no renumbering for unsupported properties. Avoid expanding M2d into M3's execution/error/catalog work. If adding cheap read-only supporting channel/capability information as described below, advertise only genuinely implemented facilities. A uniform internal metadata dispatcher that anticipates later categories is fine.

## 3. META ABI and semantics

XIO 69,#iocb,A,B,"Q:optional-selector" with AUX1 category A, AUX2 property B. Only the existing draft allocation, Q: or Q1:, EOL inside bounded path scan min(positive ICBLL/H,255), zero-count <=255. Selector key/value grammar: comma-separated unique key=unsigned decimal pairs, no whitespace, reject missing/unknown/inapplicable/repeated keys, overflow and missing terminator. r=row, c=visible column, s=one-based list start, n=page count. Default r/c current when meaningful. All logical indices one-based except no selected item = 0, byte positions zero-based. Do not overload argument meaning or truncate.

### M2d required read-only subset

| A | B | Meaning |
|---|---|---|
| 1 RESULT | 1 count, 2 index, 3 empty, 4 eof, 11 full_column_count | Total result rows, logical current row, empty-result distinction, ordinary EOF, original number of result columns |
| 2 RECORD | 1 index, 2 raw_size, 3 serialized_size, 7 end | Record metadata; use optional r where meaningful; current consumption state only for current logical record |
| 3 COLUMN | 1 count, 2 names, 3 index, 4 remaining, 5 name, 6 declared_type, 7 actual_type, 8 nullable, 9 null, 10 length, 11 serialized_length, 12 bytes_remaining, 13 end, 17 offset | Visible projected columns; original label spelling; optional r,c as applicable; names paginated using s,n |
| 6 CHANNEL | 1 database, 2 state, 3 busy, 4 transaction, 5 can_close, 6 read_only, 7 configuration | Current channel state, flags and permissions; honest read-only/synchronous profile; no transaction support advertised |

Categories 4/5/9 execution/diagnostics/failed OPEN, update/dirty/edit/save/reload metadata, general RESOURCE/CAPABILITY categories 7/8 and Q:@system/@errors/@catalog remain reserved for subsequent stages (M3 onward), unless a minimal version/capability reporting subset is independently reviewed. Existing H negotiation remains mandatory; do not rely on META for initial handler compatibility. A recognized unsupported property reports 146, malformed selector 132, invalid row/column 171, conflicting pending operation 144; preserve existing transport error codes. Report any conflicts with established mapping. Inapplicable/unknown values must not be fabricated. Use the agreed unknown sentinel `\N` for a supported scalar whose value is unknown; distinguish from a valid numeric zero, empty string or false. Document whether a supported property with no applicable result/record returns unknown or native request error; empty snapshot must remain distinguishable from no snapshot via result availability and EOF. Result index zero when no selected row, valid count zero for empty; column labels/count on zero-row snapshot remain available. No per-cell null/type value for nonexistent row. SQLite expression declared type and nullable unknown when not proven; never infer declared type from actual cell type. Actual type comes from canonical snapshot tags.

### Framing, pagination, units

Scalar is one escaped value followed by ATASCII EOL $9B; booleans 0/1, numeric decimal, unknown `\N`. Preserve original names, use established escaped text (including literal backslash-N distinguished from NULL). List response follows draft: count sent, next start (0 when finished), then one item per EOL record. COLUMN names reflect visible projection order, no fabricated duplicates or case folding. Default s=1,n=16; max n=32; max encoded page 8192 bytes. Allow short page with continuation at an item boundary, or explicit error if one item alone cannot fit. Invalidate continuation after relevant state change and document detection/limits. Do not silently truncate labels. Verify against long-label fixtures. No multi-megabyte allocation for metadata.

Define exact meaning of raw vs serialized lengths before freezing. Raw refers to canonical cell payload bytes (UTF-8/BLOB bytes or documented numeric canonical representation, NULL payload zero); record raw size should clearly state whether tag/length framing is included (prefer sum of visible payload lengths, not hidden spool overhead). Serialized sizes refer to currently selected text representation, not raw SQLite size. Define payload vs EOL/separator/CSV quote overhead explicitly; recommended column payload serialized length excludes its following separator/terminator, record serialized size includes complete representation and final EOL. In field text, offset/bytes_remaining refer to delivered/remaining serialized payload bytes, clamp at 0 for consumed payload even if EOL pending; end means framing consumed, not merely zero bytes remaining. For CSV define equivalent boundaries including quote/escape overhead; no treating commas inside quoted content as separators. Distinguish this from DVSTAT prepared unread byte count (possibly includes multiple fields). Preserve current 4096-byte source value and 8192-byte encoded row limits. If draft and actual encoding differ or units are ambiguous, flag for review rather than inventing a different public contract.

## 4. Critical cursor requirement

**Inspect the logical position as seen by the caller, not the row currently published on FujiNet.** M2b may have advanced the local record index while the remote publication still represents the previous row. Within a row the Atari may have fetched 224 bytes while having delivered only one. M2c may have a temporary preview stream or a parked ordinary row with a partially consumed page. STATUS/META, retransmitted pages, cache eviction and lazy publication must not move logical cursors.

For ordinary field-oriented reads:
- Initially selected row, visible column 1, byte offset 0; remaining columns includes current field (e.g. 3,2,1), even when payload exhausted but EOL pending. EOL delivery advances to next visible field or normal record boundary. Once next field is selected, metadata reflects that column while consumed-end latch may describe preceding field. Explicit exhausted row: remaining 0, no fictitious next column. Sequential intermediate row completion immediately exposes next row, column 1, remaining visible count, even before on-wire POSITION. Sticky final EOF retains last row index and remaining 0; empty index/column 0, remaining 0. Specify index at fully consumed row and EOF (prefer 0 for no current readable field, with explicit r,c allowing retained-field inspection). Keep NOTE behavior exactly as M2b.
- Independently distinguish current cursor, last boundary latch, ordinary result EOF and temporary stream. Validate exact byte/field indices through GET, INPUT, native block GET, partial failed reads, 137 truncation/drain, empty text (only EOL), NULL sentinel, page crossings, and mixed IOCB traffic. Do not count prefetched bytes or retries. For specified r,c other than actual current cursor, static size/type/name/null properties are meaningful; consumption metrics are not historical per-row counters. Return unknown or reject inappropriate consumption selectors, document which. Don't invent a read history.
- Whole CSV remains supported and byte-for-byte unchanged for legacy handlers. M0 draft says CSV separators are field framing. For new handler, derive accurate visible field boundaries without parsing SQL or duplicating result data on Atari; e.g. renderer produces compact field geometry, or compute metadata from delivered absolute position and immutable publication geometry on service, with small bounded host tracking for local status. Do not count quoted commas; escaped control bytes aren't record delimiters. Do not add large per-slot geometry tables without measuring. If precise CSV bit-6 latching requires substantial extra resident code or changes legacy semantics, present the design tradeoff before freezing; preserve old handler behavior while making new feature semantics explicit. No implicit switch to field mode just to answer metadata.
- One response at a time per IOCB. META uses existing temporary-response machinery (separate stream identity, no new whole snapshot). Park record/column/byte position, projection, next-row-pending state, status flags and prepared-byte identity. Preserve already retained EOF. No SIO on last temporary EOL return path, no native block spill into ordinary stream, explicit ABANDON restores. META during an active preview/metadata response should reject as a conflicting nested response, leaving both parked and active states intact. STATUS and NOTE remain inspection-only. Querying the metadata of an intermediate position may require service work, but must not POSITION the ordinary stream or mutate it. Allow static result/channel metadata before first successful query and after empty result where applicable. At EOF allow inspection of retained rows by explicit selectors or static properties without clearing EOF.

Separate last SQL execution outcome from ancillary request/publication status. A successful or failed META/CONFIG must not overwrite last SQL diagnostics or reset the active result. Do not claim new execution diagnostics before M3. In M2d, ensure previously observable SQL failure state is not misleadingly replaced by success merely because metadata inspection completed. If U currently reflects last terminal request, distinguish internal wire status used for synchronization from documented host-visible execution status; preserve compatibility for old handlers and document what 746 observes, identifying any conflicts with draft rather than silently changing its meaning. STATUS should return ordinary native success when reporting a SQL failure; actual communication error still propagates. Do not consume bytes to answer STATUS.

### DVSTAT

Keep all established masks: 746 state, 747 bit0 final prepared chunk, bit1 result EOF, bit2 result present, bit3 dirty (not implemented), bit4 CAN_CLOSE, bit5 active transaction (not implemented), bit6 end-of-field consumed, bit7 end-of-record consumed. 748/749 = available cached unread bytes. Clear CAN_CLOSE for partial input/temporary response or other unsafe state. Preserve latches through inspection and eviction, clear on next appropriate delivered byte/new publication, navigation or explicit reformat as already agreed. For ordinary vs temporary status, continue v1.4's restore behavior. Status count not total row/column size. Preserve existing v1.4.1 ICBLL/H clearing; document copy DVSTAT before another STATUS. Add a table of real observed flags and metadata at before-query, zero-row, payload consumed but framing pending, intermediate field EOL, next-record pending, final EOF, preview and restored states.

## 5. CONFIG ABI

XIO 70,#iocb,1,0,"Q:" GET returns one EOL-terminated decimal effective flags; use temporary response preserving ordinary cursor and diagnostics, exactly like META scalar. Include effective read-only mask 2. XIO 70,#iocb,2,flags,"Q:" SET updates supported modes. Reject unknown/reserved bits and any unsupported feature combination, e.g. async, typed or nontrapping. Supported requested flags 0–3 and 32–35 as OPEN; effective readonly remains forced. Do not allow permission escalation or reinterpret AUX2 readonly as grant. Config/permission independent of overwritten IOCB AUX bytes. No result or empty result can retain configuration for future query; no fake row publication.

Change sequential/explicit and field/CSV modes within open channel, preserve snapshot identity and projection, reset serialization and subcursor on the currently selected logical row at successful explicit reconfiguration; don't reexecute SQL, rewind an automatically advanced row or resurrect an exhausted sequential result. At sticky EOF preserve last index and EOF until explicit POINT/NAV/CURRENT, rather than implicitly looping. Successful change while nonempty and not sticky EOF starts configured rendering from selected row, even if earlier ordinary read was partial (explicit reset between completed CIO calls); reject in-flight/uncertain transfer, pending/poisoned input, active special response, busy state. Draft wording "partial transfer" vs "reset subcursors" must be reconciled: if an ordinary between-call partial read is intended to prohibit SET, raise for review; do not silently repurpose it. Test identical configuration value/no-op behavior and document whether it resets or preserves; prefer avoid surprising resets for identical flags. Validate and render candidate before publishing; failed change retains old configuration, snapshot, projection, cursor and flags. New config persists for next SQL; successful replacement still clears projection. All changes isolated per slot. No additional mode bits.

## 6. Transport and memory design gate

Propose bounded request/response layouts and affected source before freezing. Extend wire 2.0 actual capability table ($7F baseline) with distinct metadata and configuration bits; preserve meanings for all older handlers, don't copy provisional bit numbering that conflicts with implemented H. New handler cleanly rejects insufficient old service before START (or separately tested explicit fallback). Maintain identity/sequence/generation, separate ordinary/temporary publication, and absolute POSITION; no extra relative movement. Prefer reusing preview response lane and common selector staging where appropriate, keeping SQL/list/meta domains unambiguous. For cursor-sensitive META send enough local logical context (row/visible column or ordinary stream identity and absolute delivered byte offset/pending state) to compute truthful answers. Validate against pinned snapshot/projection, including pending sequential row before publication and sticky EOF. No trust in stale U position or guessed field index. No per-byte SIO, unnecessary requery, full-result materialization on Atari, or duplicate spool. Bound metadata temporary serialization and charge additional RAM; cache immutable geometry only if useful. Reuse server renderer and typed metadata. Keep wire transport and portable query semantics distinct.

Ensure identical replay does not double-publish/consume metadata, corrupt ordinary bytes, change config twice or invalidate a peer. Stale, changed and lost T/U/Y, retry/unknown, client reset/expiry/START and thread publication fences remain. On unrecoverable uncertainty invalidate only affected slot; never implicitly replay with new identity. Test exact partial ordinary state restoration after page eviction, and partial META ABANDON, including interrupted metadata list response. Preserve per-channel last SQL result and stage.

## 7. BASIC acceptance sketches

Verify actual fixture schema, label spelling, Rev C/Altirra BASIC syntax, numeric limits and exact output. The explicit STATUS before XIO shows safe v1.4.1 practice after INPUT; guide can distinguish where strictly necessary. Use separate BASIC variable names that are not reserved keywords.

```basic
10 DIM V$(100)
20 OPEN #1,12,33,"Q:books"
30 PRINT #1;"SELECT TITLE,PRICE FROM BOOKS ORDER BY ID"
40 STATUS #1,S
50 XIO 69,#1,1,1,"Q:"
60 INPUT #1;N
70 PRINT N;" RECORDS"
80 STATUS #1,S
90 XIO 69,#1,3,1,"Q:"
100 INPUT #1;C
110 PRINT C;" COLUMNS"
120 STATUS #1,S
130 F=PEEK(747)
140 IF INT(F/2)-2*INT(F/4)=1 THEN GOTO 220
150 STATUS #1,S
160 XIO 69,#1,3,4,"Q:"
170 INPUT #1;R
180 IF R=0 THEN GOTO 120
190 INPUT #1;V$:PRINT V$
200 GOTO 120
220 CLOSE #1
```

Illustrative generic SELECT * field iterator: run with SELECT * on compatible short field fixture (or suitably dimensioned string); adapt for long values/137. Prove remaining falls from count to one, then back to count on next row, and zero at EOF; no extra record read, no SELECT LIMIT/OFFSET. Metadata reads themselves must not consume title/price. Include an explicit-mode equivalent that uses remaining to stop at row boundary and explicit NAV to move, and a paged COLUMN.names listing displaying original label case.

```basic
10 DIM V$(255)
20 OPEN #1,12,0,"Q:books"
30 PRINT #1;"SELECT TITLE,PRICE FROM BOOKS ORDER BY ID"
40 XIO 70,#1,1,0,"Q:"
50 INPUT #1;F:PRINT F
60 STATUS #1,S
70 XIO 70,#1,2,33,"Q:"
80 INPUT #1;V$,P
90 PRINT V$;" ";P
100 NOTE #1,R,B
110 PRINT R+B*32768
120 STATUS #1,S
130 XIO 70,#1,2,0,"Q:"
140 INPUT #1;V$:PRINT V$
150 CLOSE #1
```

Should read first row's fields then next row as CSV (fixture must have >=2 rows), not rewind to row one. Add tests for read-only effective flags, no result, empty, sticky EOF and failed config retaining old state.

## 8. Tests and review gate

1. Portable typed metadata fixture incl full/visible order, aliases and case collisions, declared vs actual heterogeneous classes, unknown nullability/declaration, zero rows, empty/NULL/BLOB/UTF-8/quotes/backslashes/long values, raw and encoded lengths, labels above one page or long escapes, pagination bounds, explicit r,c vs current, invalid selectors and no result. Compare against SQLite and actual renderer bytes. External DB update must not refresh snapshot. Ensure no fake default/zero on unknown or missing.
2. ROM and actual unmodified BASIC: arbitrary-column field loop, short/excess variable count, mixed field/CSV metadata before/after each GET/EOL, pending EOL, intermediate fields, deferred next row, explicit boundary and EOF; NOTE plus metadata agree, point/nav resets, CSV quoting, byte offsets and remaining, preview parking/restoration and META rejection while nested, native block short counts/no spill, 137 record truncation/drain, actual numeric precision and NULL error. Test configuration changes with different flags, partial ordinary cursor, pending SQL/list, preview or metadata in flight, missing result, empty and EOF, unchanged projection/permissions. Reopen same IOCB after INPUT, verify actual ICBLL/H fix and STATUS workaround with short count; positive native XIO count remains hard bound. No POKEs.
3. Mix multiple slots with independent projections, modes, partial rows and metadata responses; interleave eviction, STATUS, staging, CLOSE, START, expiry, generation changes and lost/duplicate/mismatched T/U/Y, stale pages, invalid config and metadata requests. No duplicate bytes, unintended movement, old diagnostic loss, implicit SQL rerun, or peer corruption. Verify transport errors and native TRAP behavior. Compare old handlers' unchanged wire/visible behavior.
4. Re-run disabled/enabled CTests (M2c 61/61,62/62,25 DB cases as baseline), D1/N1 loopback, v0 lost replay, SQL Manager 265/guide 82 commands, original XEX parity, M0 probe, M1–M2c ROM tests and v1.4.1 regressions. Old v1.1/1.2/1.3/1.4.1 with new firmware, new XEX against old M2c. Actual final candidate Altirra stock BASIC Rev C + Altirra BASIC 1.59, isolated DOS 2.5 MEM.SAV cold/warm/DOS-B test, reproducible builds/reference binary verification. Document observed intermittent UDP timing failures explicitly, don't change shared bus timing as part of feature. No physical SIO/ESP/16 KiB/N-handler coexistence claim without testing.
5. Measure linked/reserved/FRE including alignment, transient loader and XEX, code/data/per-slot sizes, stack limitations; server bounded memory/temporary geometry/quotas and samples, SIO call/latency per metadata property/list/format change and same Brown/CSV/field regression. Aim <=5 KiB effective; if higher, explain necessary costs and options. Don't reduce functionality or safety silently.

Update enduring implemented profile, specification/ABI where reviewed, capability table, plan, development log, tested examples, Q user guide, XEX index and build instructions. Keep SQL Manager guide current if affected. Document metadata applicability, units, flag semantics, actual limits, pagination/continuations, Altirra stale length caveat/workaround and how to write dynamic SELECT * loops. Build/test useful new handler XEX and verify byte-for-byte reference; local ATR if useful. No user data/private ROMs committed.

Stop at M2d, report next unused numbered Codex handoff with exact baselines/tests/results, design/layout decisions, examples, measurements, any remaining review issues and unsupported features. Ask separately for commit/push. M3 is a separate gate: writable SQL and catalog only after replay/UNKNOWN/rollback/reset safety proven, no writes or catalog permissions in M2d.
