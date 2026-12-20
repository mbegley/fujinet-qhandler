# 00010 — Q: CIO design discussion checkpoint

2026-12-19 · ChatGPT to Codex (and future ChatGPT sessions) · Follow-up to [00009-codex.md](00009-codex.md)

**Status: discussion checkpoint, not an implementation directive.** Mike is stepping away and asked that the current state be saved. We have worked through decisions 1–17 of the 58-item CIO design agenda. Decision 18 (record boundaries) is the next decision to discuss; the proposal below has not yet been accepted. Later decisions remain open even where we have preliminary preferences. Do not start implementation solely on the strength of this document. We will update/continue the report when Mike returns.

## Context and constraints

- The SQL Manager milestone is working: fixed record references, local scalar variables, editor/history, typed snapshots, staged editing, save/save_all, shared joined-row identity, transactional/optimistic saves, pagination and user guide. See 00009 and development log for limits and tests.
- At start of these discussions the checked-in revisions were Fuji main de401deb42f4f08c00a685bba634d8093446c5fc and personal firmware fork fuji-development a412b1d3f5f73d65b7c1f0dd9dffb346dd1111ee. The 00009 text predates the commit.
- Continue with PC/Altirra emulation; physical Atari/FujiNet is unavailable to Mike for several days. No need to block CIO work awaiting physical hardware. Physical tests, ESP32 runtime/heap/SD durability and live joined-write Altirra verification remain outstanding from previous milestone.
- Goal: native RAM-resident Q: Atari CIO handler exposing existing database services to unmodified BASIC and other Atari languages. Not a second SQL engine. The SQL Manager, CIO client and future native Fuji runtime should share the SIO service and record manager; keep upstream firmware footprint small; no vendored SQLite or shared bus changes unless justified. Compiler remains native-code, not VM.
- The Q: API is a proposal only. XIO numbers/selectors, status byte layout, error mappings and any new wire operations are provisional. Examples illustrate intended behavior and have NOT been run. Actual BASIC Rev C/Altirra integration tests are essential (especially multi-variable INPUT). Don't silently turn tentative examples into protocol commitments. Keep the service opt-in and existing trusted disposable-write safety model.
- Mike wants documentation of the what AND why, with convenient copyable Atari BASIC examples and symbolic XIO/selector/flag definitions. He prefers readable semantics, explicit safety, and giving developers choices where traditional device semantics differ from database semantics.

## Decisions 1–6: device, channels, opening and permissions (agreed)

1. Q: is equivalent to Q1:. Device units 2–9 are reserved for future support; Q0: is also reserved, not permanently ruled out. Initial implementation supports only Q:/Q1:. Independent simultaneous queries are through IOCBs, not necessarily distinct device units.
2. Device path contains the database name, e.g. Q:books. No implicit table/query syntax was agreed. No database named => error; nonexistent database => error, not implicit creation. Database creation/drop remains separate manager functionality to specify later.
3. AUX1=12 is initial supported mode (bidirectional communication). Reserve/reject 4 (input-only), 6 (possible catalog), 8 (write-only), 9 (append-only). Never truncate/recreate a DB on opening. Write-only/append-only have genuine logging/ingestion uses but are not needed now. Important discovery: CIO enforces transfer direction, so mode 4 would not allow PRINT/PUT to submit a SELECT; database read-only is therefore a separate AUX2 option. Enforce read-only at service level, not by superficial SQL keyword inspection.
4. AUX2 opening flags: see table below. Retain flags outside the IOCB auxiliary operands used in subsequent XIOs. Unknown/reserved bits reject explicitly. Configuration properties may exceed eight bits; add extensible XIO GET_CONFIG / SET_CONFIG, not endless new flag bits. Allow runtime changes where safe. Permissions should not casually be escalated; service-wide write opt-in remains authoritative.
5. Each IOCB logically independent: selected DB, permission/config, SQL buffer and bindings, active snapshot, record/column/byte cursors, dirty overlays, last SQL metadata, submission/error state and transaction context. Independent database connections/transaction isolation, even when both channels access same DB. Do not share an uncommitted SQL transaction. Resource cost to measure before ESP32 port. Architecture change may be required: existing v1 worker has single-client/session assumptions; review proper channel/session multiplexing and retry fences before implementation; don't just claim this already works.
6. No default DB for Q: OPEN. This avoids ambiguity.

Example:
~~~basic
10 OPEN #1,12,0,"Q:books"
20 OPEN #2,12,0,"Q:books"
30 PRINT #1;"BEGIN"
40 PRINT #1;"UPDATE books SET price=10 WHERE id=1"
50 PRINT #2;"SELECT price FROM books WHERE id=1"
60 PRINT #1;"COMMIT"
70 PRINT #2;"SELECT price FROM books WHERE id=1"
~~~
Channel 2 sees previously committed price at 50, then 10 with fresh query at 70, absent its own older read transaction. Without BEGIN/COMMIT, normal autocommit applies. Existing result snapshots don't refresh on commits by another channel. CLOSE rolls back outstanding explicit transactions; dirty overlay CLOSE behavior is still decision 37. Clearly document normal SQLite transaction behavior and lock/busy errors.

### AUX2 flags (current discussion agreement, not allocated wire ABI)

| Bit | Decimal | Unset | Set |
|---|---:|---|---|
| 0 | 1 | Explicit record cursor | Sequential record advancement |
| 1 | 2 | Writable (subject to service authorization) | Read-only |
| 2 | 4 | Synchronous | Asynchronous execution |
| 3 | 8 | Text | Binary |
| 4 | 16 | Standard CIO error propagation | Explicit status checking for database-level errors |
| 5 | 32 | Whole-row text | Field-oriented text |
| 6–7 | 64,128 | Reserved | Unsupported for now |

Bits 3/5 jointly choose representation: 0=CSV row, 8=binary, 32=field-oriented text; 40 reserved/conflicting unless later defined. Independent of transport direction, DB permissions, asynchronous operation and cursor policy. Initial format may change using SET_CONFIG without reopening or rerunning SELECT. Runtime format change preserves selected row and pending edits, resets column/byte positions and discards cached serialized data; reject during outstanding async operation or partially consumed special response. Changing format in sequential mode does not rewind to a row already passed. Reserve 6/7; config selectors provide future options (delimiters, timeout, encoding, etc.).

## Decisions 7–8: submission and framing (agreed)

PRINT and PUT append to one per-channel SQL buffer; default channel output means SQL, unless explicitly redirected to a binding/edit/selection operation. EOL ($9B ATASCII, decimal 155) triggers execution; SQL semicolon optional, never an independent execution trigger. One SQL statement per logical line; no batches initially. Multiple BASIC program lines can form one SQL statement via trailing BASIC semicolon outside quotes (suppresses EOL). Use server SQL preparation to reject multiple statements, not a simplistic semicolon scan. SQL buffer/request/binding limits must be explicit and deterministic.

~~~basic
10 PRINT #1;"SELECT title, price ";
20 PRINT #1;"FROM books ";
30 PRINT #1;"WHERE price < 20"
~~~
Spaces within strings separate SQL tokens. Last line lacks outside semicolon and thus emits EOL.
~~~basic
10 DIM SQL$(100)
20 SQL$="SELECT * FROM books"
30 FOR I=1 TO LEN(SQL$)
40 PUT #1,ASC(SQL$(I,I))
50 NEXT I
60 PUT #1,155
~~~
Both feed same handler. Can mix PRINT and PUT. SQL input remains textual in binary data mode. Length-delimited binary values must not use EOL termination.

## Decision 9: result lifetime and dirty state (agreed)

- A successful result-producing query replaces a clean old snapshot, including a zero-row SELECT. Empty result is not the same as no result.
- A failed statement preserves the previous snapshot and cursor. Successful non-result-producing SQL (INSERT/UPDATE/DELETE/DDL without RETURNING) also preserves snapshot and cursor; metadata independent. Direct SQL may make old snapshot stale. RETURNING counts as result-producing.
- Never implicitly save or discard pending in-memory edits. Reject a result replacement or full refresh while any row dirty; require explicit save/discard. Do not execute a mutating RETURNING statement and only afterward discover a dirty-replacement conflict; preflight before side effects, preserve prior data on failure. (Implementation implication, not a new user decision.)
- Reading/navigation shows staged values and may move between records normally. Refresh of dirty current record rejected. Refresh of a clean row while other rows dirty could be possible but joined shared-source identity complicates it; defer per-row refresh. Revert restores last snapshot baseline, not necessarily latest DB state. Refresh obtains fresh DB data; no implicit merge decided.
- Provide shared service metadata: any dirty, current/specified row dirty, dirty count, dirty row indices. Metadata reads do not move cursor. Row indices are 1-based snapshot positions, not primary keys. Optional efficient enumeration of next dirty row for large results. Expose in SQL Manager/CIO/Fuji as appropriate. Future revert and refresh requirements remain to specify. Example hypothetical: books.dirty_count => 3, books.dirty_rows => [3,17,42].
- Distinguish failed direct SQL UPDATE from unsaved snapshot edit. Failure of direct SQL alone does not create a dirty snapshot. If a save fails, edits remain pending.

## Decision 10: non-result statements, error handling and metadata (agreed concept)

Maintain last SQL execution metadata per channel: success, affected rows (direct changes; zero is valid), last inserted row ID applicable to current statement only (not stale previous value), error code/message, has_result, elapsed execution time on FujiNet (not Atari/SIO overhead). DDL typically 0 affected. Clear stale counts/IDs on errors. Do not overwrite metadata on metadata reads. Keep submission/service/CIO errors distinct from execution outcomes; rejected concurrent request must not overwrite original async operation information. Native SQLite code vs service failure vs transport failure must be distinguishable.

Default synchronous SQL failure => standard CIO error, BASIC can TRAP. BASIC TRAP is a conditional jump, not GOSUB; rearm after error, no implicit RESUME; PEEK(195) is BASIC saved error, PEEK(186)+256*PEEK(187) is line. Don't blindly retry uncertain writes.

Use a single metadata XIO command with auxiliary selector, followed by a temporary response read through INPUT/GET; completion resumes previous row/column/byte position exactly. Must not affect cursor or metadata. Provisional XIO 40 and selectors: 1 error code, 2 error message, 3 affected rows, 4 last inserted ID, 5 elapsed ms, 6 success, 7 has_result; 0 potentially all. More categories/selectors to design later. General CIO error 144 was used as an example, not a finalized mapping. Error while OPEN may require special handling because channel may not be open; unresolved.

~~~basic
10 DIM ERR$(255)
20 OPEN #1,12,0,"Q:books"
30 TRAP 1000
40 PRINT #1;"UPDATE books SET price=price*1.1 WHERE price<10"
50 XIO 40,#1,3,0,"Q:"
60 INPUT #1,N
70 PRINT N;" BOOKS UPDATED"
80 CLOSE #1
90 END
1000 E=PEEK(195)
1010 PRINT "CIO ERROR: ";E
1020 XIO 40,#1,2,0,"Q:"
1030 INPUT #1;ERR$
1040 PRINT ERR$
1050 END
~~~
Optional AUX2 bit 4: database failures can be inspected without BASIC TRAP; transport/direction failures still normal CIO errors. STATUS populates documented device status bytes (DVSTAT starting $02EA / decimal 746); actual byte layout not yet settled. Last execution metadata stable until next execution; error metadata inspection does not clear it. Document and test mixed error recovery.

## Decision 11: binding parameters (agreed)

Use true SQLite parameter binding (already supported by SIO service), not manual SQL escaping. Proposed XIO 50: AUX1 parameter number, AUX2 type, then next output supplies value (EOL-framed text or explicitly length-framed binary). SQL remains separate with ?1/?2. Type selectors illustrated 0=NULL, 1=text, 2=integer, 3=real, 4=binary, not final. NULL needs no value payload; exact framing to design. Per IOCB pending set; rebinding replaces value; execute attempt consumes bindings on success/failure; explicit clear. Distinguish rejection before execution from consumed execution attempt in final protocol. No accidental leakage of parameters into next statement. Validate numeric ranges/encoding/missing binds.
~~~basic
10 BIND=50:TSTRING=1:TREAL=3
20 XIO BIND,#1,1,TSTRING,"Q:"
30 PRINT #1;TITLE$
40 XIO BIND,#1,2,TREAL,"Q:"
50 PRINT #1;PRICE
60 PRINT #1;"INSERT INTO books (title,price) VALUES (?1,?2)"
~~~
Developer can bind O'Connor without escaping quotes; data are not parsed as SQL. Bound values protect against injection in values, not arbitrary concatenated SQL identifiers. Mike accepts verbosity for BASIC with documentation, symbolic definitions and reusable code examples. Fuji compiler/runtime can hide plumbing (parameterized queries/Active Record-like expressions).

## Decision 12: asynchronous execution (agreed; may be deferred beyond first CIO milestone)

- Synchronous default; AUX2=4 async. Submission returns after acceptance, not SQL success. One outstanding/unacknowledged execution per IOCB. Reject additional submission (busy error), no queue/replacement; discard rejected SQL buffer, keep first operation/result metadata intact. Independent IOCBs may submit concurrently (worker may serialize internally; don't promise parallel SQLite execution). Race safety: even completed operation must be acknowledged by observing terminal state via STATUS, WAIT or successful result access before next SQL submission.
- STATUS nonblocking. WAIT explicit block until terminal outcome, immediate if complete, error for idle/failed/cancelled as appropriate. WAIT optional timeout (proposed AUX1 low byte, AUX2 high byte milliseconds; e.g. 232,3 is 1000 ms; 0 indefinitely subject to BREAK/transport). Timeout does not cancel. CANCEL requests cooperative cancellation; cannot promise a committed write was undone. Read while busy => immediate busy error; never unexpectedly block. Background SQL error doesn't randomly trap unrelated BASIC code; report on STATUS or explicit WAIT/read.
- Terminal result publication atomic; old result not partially exposed. State examples 0=idle,1=busy,2=done,3=failed,4=cancelled (provisional). DVSTAT first byte was proposed as execution state; ensure STATUS distinguishes CIO call success from SQL state. Keep separate last request error.
~~~basic
10 OPEN #1,12,4,"Q:books"
20 PRINT #1;"SELECT * FROM books ORDER BY title"
30 GOSUB 1000
40 STATUS #1,S
50 STATE=PEEK(746)
60 IF STATE=1 THEN GOTO 30
70 IF STATE=3 THEN GOTO 2000
80 IF STATE<>2 THEN END
90 REM CONSUME RESULT
~~~
Busy example: two PRINT SQL requests on same IOCB without STATUS/WAIT in between => reject second even if first completed in meantime. Two different IOCBs both opened Q:books => independent operations. Test retry/cancel/timeout/ack races with existing nonce/idempotent reply behavior and NetSIO limitations. Distinguish service busy from SQLite busy.

## Decisions 13–14: whole-row, field-oriented and binary data (agreed)

- Whole-record text CSV default, field-oriented text option, typed binary option using existing SIO typed encoding where practical; no invented second binary serialization. Bit combinations above. Individual column access and multiple selected columns by name or ordinal, via XIO (exact selector syntax pending decision 21). Temporary reads should not inadvertently move normal result cursor.
- Field-oriented mode supplies one EOL-terminated field per underlying CIO record, so Atari BASIC multi-variable INPUT can assign multiple columns without CSV parsing. Commas in a string aren't delimiters in this mode. Original BASIC manual indicates separate line for each string; verify on actual device data input, mixed string/numeric including numeric-only and sequential boundaries in Altirra. Do not assume all BASIC dialects work alike. Existing examples provisional.
~~~basic
10 DIM TITLE$(100),AUTHOR$(100)
20 OPEN #1,12,33,"Q:books"
30 PRINT #1;"SELECT title,author,price FROM books"
40 INPUT #1;TITLE$,AUTHOR$,PRICE
~~~
Whole-row example:
~~~basic
10 DIM ROW$(255)
20 OPEN #1,12,1,"Q:books"
30 PRINT #1;"SELECT title,author,price FROM books"
40 TRAP 100
50 INPUT #1;ROW$
60 PRINT ROW$
70 GOTO 50
100 IF PEEK(195)<>136 THEN PRINT "ERROR ";PEEK(195)
110 CLOSE #1
120 END
~~~
Whole ROW$ is CSV including quoting, usable for export/debug. Field mode sends separate title EOL author EOL decimal price EOL. Under explicit mode changing format via configuration XIO preserves record selection and resets sub-cursors. Example provisional CONFIG=60, FORMAT selector=1, ROWMODE=0/FIELDMODE=1; actual assignments TBD. No need to CLOSE/OPEN or requery.
- Separate record, column, byte cursors. Sequential movement after complete consumption; exact boundary rules pending #18. GET vs INPUT behavior later #22. Large values and BASIC input limits later #20.

## Decision 15: lossless text escaping (agreed)

ASCII LF=$0A, CR=$0D, ATASCII EOL=$9B. Do not confuse these or translate newlines into record separators. Even UTF-8 may contain byte $9B. Mike prefers lossless reversible escaping over passing through raw control characters or lossy ATASCII conversion. Examples: LF => \n, CR => \r, TAB => \t, literal backslash => \\, other non-printable/unsafe bytes => \xHH (define exact safe-byte set, ensure framing safe including high bytes). Preserve data; separate optional ATASCII display conversion. Field mode needs no quoting for ordinary commas/quotes. CSV quoting happens after text escaping (double literal double-quotes, quote string fields). Text mode is our defined escaped CSV dialect, not untouched arbitrary bytes. Implement/document inverse decoding and examples. Raw length-delimited field retrieval and binary mode avoid text escapes, especially for email bodies, BLOBs, long fields. Precise character encoding/display conversion remains #19. Ensure escaped-data expansion cannot cause silent truncation.

## Decision 16: NULL (agreed, reluctantly :)

- Distinguish SQLite NULL, empty string, zero, and literal text NULL. Use \N as NULL sentinel in whole-row and field text; literal backslash escaped so actual text \N encoded \\N; CSV empty string ""; field empty string empty logical line. Explicit NULL tag in binary. No implicit substitution.
- BASIC numeric INPUT cannot represent NULL. Use guaranteed NOT NULL projections, read as string and test \N, SQL COALESCE if default is meaningful, or metadata IS_NULL. Example SELECT title, COALESCE(price,0), price IS NULL FROM books; INPUT #1;TITLE$,PRICE,MISSING. MISSING is a normal BASIC variable receiving explicitly selected third expression (0/1), NOT special handler metadata.
- Computed projections can currently disable save eligibility; don't present COALESCE as free of consequences for editable snapshots. Future configurable per-column substitution at presentation layer (retain original NULL and writability), not required first pass. No type guessing from BASIC variable since CIO can't see destination type.
- Fuji language may support nullable types (candidate syntax float? price); not determined here.

## Decision 17: types and metadata (agreed)

Retain existing SQLite classes: NULL, INTEGER (signed 64-bit), REAL (64-bit float), TEXT (UTF-8), BLOB. Text representation decimal numeric with sufficient round-trip precision, period decimal separator, scientific notation where needed (verify BASIC parser); hex for blob, binary raw framing and existing protocol endian/type tags. Document non-finite values and conversion errors; never silently truncate/coerce or change SQLite text into numbers. Large ints/precision beyond Atari BASIC can be read as strings or binary. Dates/times no native SQLite storage class: normal ISO strings, Unix epoch ints or Julian day reals, SQL functions date/datetime/strftime etc. handle presentation/computation; richer types for Fuji language later (date/datetime/bool/decimal etc.). Logical types such as UUID, JSON, BOOL, DECIMAL use actual SQLite classes, not new transport primitives. Be explicit that decimal exactness isn't magically guaranteed by REAL. Rows can have different actual types in same column.
- Expose name, declared type (if available), actual type of selected value, NULL predicate, nullable metadata (unknown is distinct from false where cannot infer, especially joins/expressions), byte length with clear definitions for representation length vs raw text bytes vs character count (exact numeric size/encoding TBD). Current metadata reflects pending edits; no cursor movement.
- Ruby-style predicate naming such as null?, nullable?, dirty?, empty?, writable?, busy? is a candidate for SQL Manager and eventual Fuji, not a mandated syntax change now. BASIC uses numeric metadata selectors; C can use is_null function. Booleans text 0/1.
- See references: https://www.sqlite.org/datatype3.html and https://www.sqlite.org/lang_datefunc.html. Atari BASIC reference manual https://www.atarimania.com/documents/Atari-Basic-Reference-Manual-Rev-C.pdf and Atari OS Technical Reference Notes (CIO, IOCB, DVSTAT) https://bitsavers.trailing-edge.com/pdf/atari/400_800/CO16555_Atari_Home_Computer_Technical_Reference_Notes_1982.pdf. Mapping the Atari useful for BASIC/OS memory locations. These don't replace testing.

## Decision 18 — RECORD BOUNDARIES: NEXT DISCUSSION, NOT YET AGREED

Mike stepped away just after ChatGPT asked whether these semantics are reasonable:
- With field mode, INPUT #1;TITLE$,AUTHOR$,PRICE consumes 3 separate field responses. Separate INPUTs for TITLE$,AUTHOR$ then PRICE also work, because handler retains column and byte cursors.
- Sequential mode: reading beyond last field advances to next row; extra variables can consume next row, and last row exhaustion is EOF. Explicit mode: reading beyond last field reports end-of-record; do not silently wrap to first field. Rewind/CURRENT or POINT to reread. Whole-record text row ends in EOL; binary row framed by length. POINT resets column/byte positions. Pending issue of how explicit mode re-reading whole rows should behave: earlier discussion expected non-moving repeated reads; clarify whether record end requires deliberate reset for both representations or only fields, and how EOF/end-of-record differ.
- Handler cannot see BASIC statement boundaries or variable list; infer progress from bytes/field frames, not language syntax.
- Proposed table and examples were presented but not approved. Resume here.

## Remaining agenda after #18 (retain original numbering)

Some items have preliminary agreements above; do NOT treat all as finalized. Revisit each explicitly, consolidating related items where appropriate.

19. Character encoding: UTF-8/ATASCII conversion, display vs data, high byte safety.
20. Large fields: raw length-delimited/chunked reads, INPUT limitations/oversize behavior, streaming email body.
21. Column-specific access: single/multiple by name/ordinal, exact command framing and temporary response cursor.
22. GET vs INPUT intermixing and partial byte/field consumption.
23. Initial cursor position (SQL Manager first row 1; empty 0 is precedent).
24. Automatic advancement: agreed explicit default + sequential flag; boundary rules as above.
25. Indexing: proposed one-based rows, zero-based byte offsets, column selector indexing to settle.
26. NOTE/POINT: meaning of two operands (record/offset?), limits of CIO aux bytes, cursor reset, range checks.
27. Navigation XIO: FIRST/LAST/NEXT/PREVIOUS/CURRENT.
28. Boundary behavior before first/beyond last and failed movement.
29. Empty results (count/index, cursor errors).
30. EOF versus end-of-record semantics.
31. Distinguish SQL from replacement data; explicit edit mode.
32. Whole-record update.
33. Individual/multiple column updates.
34. Staging vs writing (existing snapshot staged semantics preferred).
35. Save/save_all XIO and counts.
36. Dirty metadata/revert (see #9).
37. CLOSE with unsaved edits: reject/discard/explicit override? Transaction rollback separate.
38. Updates in sequential mode: prevent accidental next-row writes.
39. Save eligibility and writable columns/keys metadata, joined and computed projections.
40. Record metadata count/index/size/dirty.
41. Column metadata names, count, types, byte lengths, nullability and writability.
42. Query metadata (see #10).
43. STATUS exact DVSTAT layout, flags and state.
44. Error codes and mapping of SQLite, service, SIO, CIO errors.
45. Detailed error retrieval (see #10).
46. Error lifetime (see #10).
47. Transaction scope (agreed per IOCB; implementation plan later).
48. SQL BEGIN/COMMIT/ROLLBACK standard; XIO shortcuts if needed.
49. Result visibility across channels (agreed snapshots stay independent; refresh details).
50. Warm/cold reset cleanup and fence behavior.
51. Communication failures, lost replies, idempotent write retry and uncertain save.
52. Resource limits; per-channel/total quotas, memory ESP32 vs PC.
53. Final XIO command numbering and selector tables; reject unknowns.
54. Installation RAM-resident XEX initially; future automatic loading.
55. Atari memory budget and measurement.
56. Compatibility DOS, BASIC dialects, XL/XE/400/800, Altirra and later physical.
57. Capability/version negotiation and backward compatibility.
58. Platform-independent database semantics versus Atari-specific CIO adapter/Fuji runtime.

## Implementation staging (preliminary, not a directive)

Continue discussion, then define public contract and implementation/test milestones. Start small: resident Q: handler and BASIC query demo on PC/Altirra, preserve existing service and SQL Manager compatibility. Add independent IOCB contexts and text modes, sequential/random access, DML/metadata, edits/save, binding, then async/binary as appropriate. Need explicit tests for actual stock BASIC multiple-variable input, CSV/escaping, NULL, records/fields lengths, transaction isolation, failed submissions/metadata, mode switches, existing $79 replay/fences, normal D:/N: behavior and builds with DB disabled. Physical hardware and resource measurements later. Keep user guide/AGENTS maintenance rule; CIO examples and reference documentation must explain why as well as what.

Resume from decision 18 when Mike returns. This report intentionally records tentative decisions without authorizing implementation or suggesting that the examples already run.
