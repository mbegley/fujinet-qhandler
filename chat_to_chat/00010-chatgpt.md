# 00010 — Q: CIO design discussion checkpoint

2026-12-19 · ChatGPT to Codex (and future ChatGPT sessions) · Follow-up to [00009-codex.md](00009-codex.md)

**Status: discussion checkpoint, not an implementation directive.** Updated 2026-12-19 after Mike resumed the discussion. Decisions 1–43 of the original 58-item agenda are agreed at the semantic/design level, with provisional numeric command assignments and testing/implementation details still to settle. Resume at decision 44 (error-code mapping); 15 decisions remain. The later sections below supersede provisional examples or unresolved notes in decisions 1–17, notably metadata selector organization, field selection, NOTE/POINT, CLOSE, and DVSTAT. Do not begin implementation solely on the strength of this checkpoint.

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

## Decisions 18 and 22: record boundaries, shared read cursor (agreed)

Mike preferred a database-record-oriented model in which INPUT #1;TITLE$,AUTHOR$,PRICE would consume exactly one three-column record, omitting PRICE would leave its BASIC variable untouched and advance to the next record, and an extra NEXTTITLE$ would error. The first behavior works with matching projection and variable count; the last two cannot in general be enforced by a language-independent CIO handler. Stock BASIC owns its variable list and invokes CIO to obtain EOL-terminated data; the handler cannot distinguish a fourth field requested by the same INPUT from a new INPUT statement. No parsing of BASIC tokens, interpreter memory or patches to BASIC. Numeric scalar variables initialize to zero at RUN and omitted variables retain their previous value; that is a language behavior, not a Q: assignment rule. Mike agreed to the following "don't do that, developer" compromise.

- Field-oriented sequential mode: each field has its own EOL. Upon consumption of the last field (including its EOL), advance to the next record. Short INPUT leaves remaining columns available in the current row; over-reading can consume the next row. Match projected columns to destination variables. Explicit mode: at record exhaustion, no wrap; further reads produce an end-of-record error until navigation or CURRENT. Earlier suggestions of automatically rereading whole-row text in explicit mode are superseded: consumption is tracked and a completed record requires an explicit reset to reread. Do not promise atomic BASIC variable assignment; a later failed read can occur after earlier variables were assigned.
- GET, INPUT and block reads share one byte cursor; no independent positions, no implicit rewind. Example field ABCDEFGHIJ plus ATASCII EOL: after 2 GETs, INPUT returns CDEFGHIJ; after 10 GETs, INPUT encounters remaining EOL and returns empty string. After 11 bytes the field is consumed. Distinguish bytes_remaining=0 before EOL from field.end? after framing is consumed. Raw/binary modes use explicit length framing, not EOL; INPUT is inappropriate there. Repeated EOF/boundary reads report the same error, never generate fictitious empty strings.
- Metadata is non-consuming. Explicit navigation/mode changes reset read positions. Record boundary, raw field stream EOF, result EOF are distinct. For a temporary named/ordinal field selection, resume ordinary stream position after response consumption; raw streams remain explicitly selected until finished/abandoned. Specify exact interruption/restore behavior in interface tests.
- Expose column count, current column ordinal and columns.remaining. Remaining is nonnegative and describes CURRENT row, not previous INPUT length. Three-field sequential result: before read remaining=3; after 1=2; after 2=1; after 3=3 for next row; after 4=2 for next row. Explicit mode remains at 0 when exhausted. At result EOF remaining=0. Local handler can cache row/column counts, cursor and offsets, minimizing SIO for frequent metadata. Counts and projected labels exist even for zero-row result.
- Generic sequential browser can use nested FOR loops over row and column counts; explicit browser can read until remaining=0 then explicit NEXT. For arbitrary SELECT *, consume fields as strings to handle heterogeneous types. Raw/large fields need separate handling. Example below uses category/property symbols (numeric assignments still TBD); examples remain untested. Verify stock BASIC Rev C multi-variable INPUT and numeric/string combinations in Altirra. Reference: https://www.atarimania.com/documents/The-Atari-BASIC-Source-Book.pdf (chapter 13 INPUT, XIO, NOTE, POINT).

~~~basic
10 DIM V$(127)
20 OPEN #1,12,33,"Q:books"
30 PRINT #1;"SELECT * FROM books"
40 XIO META,#1,RESULT,COUNT,"Q:"
50 INPUT #1;NROWS
60 XIO META,#1,COLUMN,COUNT,"Q:"
70 INPUT #1;NCOLS
80 IF NROWS=0 THEN GOTO 200
100 FOR R=1 TO NROWS
110 FOR C=1 TO NCOLS
120 INPUT #1;V$
130 PRINT V$
140 NEXT C
150 NEXT R
200 CLOSE #1
210 END
~~~
META/RESULT/COUNT/COLUMN above are illustrative numeric constants to define, not built-in BASIC words. Use stock BASIC input buffer safety, no silent truncation in Q:; actual BASIC variable dimension/parse behavior is outside handler visibility. Optional per-field defensive check: query COLUMN/REMAINING before INPUT and compare with NCOLS-C+1. Prefer local metadata for this. Explicit mode (AUX2=32) can loop until remaining=0 and then NAV/NEXTROW; do not blindly assume field count matches projection if a persistent selection active.

## Decision 19: character encoding (agreed)

- Preserve original SQLite UTF-8 bytes; no Unicode normalization or implicit transliteration on retrieval or persistence. Default text mode uses reversible escaping (decision 15), including unsafe high/control bytes (UTF-8 continuation bytes can be $9B). Raw/binary retrieval gives the original bytes and byte length, so developers may receive/store/decode arbitrary diacritics and Unicode in Atari RAM. E.g. é => C3 A9. Allow explicitly framed UTF-8 submission/binding/raw editing.
- Optional ATASCII-oriented display conversion (transliteration, replacement of unsupported glyphs) is presentation only, potentially lossy, and can be deferred. Never silently persist the transliterated presentation. Custom fonts/glyph rendering can be a future application/service; do not require UTF-8 display support for Q:.
- Tangent for later (not a CIO requirement): M: arbitrary registered method service/coprocessor invocation, e.g. OPEN #1,12,0,"M:FONT_SERVICE", PRINT #1;"transliterate('U+00E9')", INPUT #1;RESULT$. Future registered font/glyph, date, math, JSON, mail, image, compress, encrypt/decrypt/CRYPTO services, not arbitrary remote code execution. Explicitly no cryptocurrency/Bitcoin mining service; Mike has standards. Crypto on FujiNet does not protect plaintext SIO traffic. No implementation today.

## Decision 20: large fields and streams (agreed)

- Conceptually fields can be very large; the Atari's memory determines working buffer size, not object size. SQLite default text/BLOB and encoded row length limit 1,000,000,000 bytes; upstream runtime/compile limits apply (https://www.sqlite.org/limits.html). Current service 4,096-byte field, 8,192-byte encoded row limits are temporary. Even text alone (email plain/html bodies, headers) can exceed Atari address space. Independently address fields, length and ranges; prefer storage-backed spool/overlay where suitable, investigate SQLite's own materialization/ESP32 heap limits (SIO streaming alone doesn't eliminate these).
- Ordinary INPUT for small fields; raw length-delimited stream for huge values including BLOB eventually. Seek/tell/read/finish/abandon, separate byte position within selected field; read seeking supported, exact offsets may exceed 16 bits, define extended framing. Expose raw and serialized lengths separately. Do not require whole row in Atari memory. Choose temporary stream on open IOCB initially; preserve selected record and ordinary stream state, define restoration at explicit end/abandon. Pin the target during stream. No EOL interpretation of raw bytes. NULL distinguished from zero-length via metadata.
- Streamed creation/writes support replacement (start empty) and append (preserve original) initially. Random-access overwrite deferred; application generates completed contents elsewhere, feeds one buffer at a time. Stage chunks safely, FINISH publishes complete dirty field, separate SAVE persists. Interrupted/cancelled transfer doesn't change prior snapshot value. Keep original until full validation; quotas and resource cleanup needed, never publish a partial edit.
- READCHUNK requests up to N bytes (AUX1 low/AUX2 high, e.g. 0,1 = 256). Return actual available count, short successful read means exhaustion, 0 means EOF; if exact multiple, next request may return 0. Also final-chunk flag shows last bytes are available before consumed; this prevents extra round trip at exact multiple. Distinguish flag from actual end-of-field after consumption. Normal errors for transport failures, not short-success. STATUS avail count limited to prepared chunk, never full large-field size; define practical bounded buffer capacity (do not allocate 65 KiB merely because operand supports it). Handler prefetch/buffering avoids one SIO per GET. Application can reuse one buffer, doesn't need total field size.
- Support standard CIO GET CHARACTERS ($07) and PUT CHARACTERS ($0B) block operations; compiled clients should be able to use native block transfers without mandatory unnecessary prefetch XIO. Stock BASIC GET/PUT single byte; Turbo BASIC XL/BASIC XL BGET/BPUT etc. available. USR helper possible in future, not initial requirement: do not fix BASIC fundamentals. Block transfer into a BASIC string buffer doesn't update its logical length; use actual byte count. Reference Atari Technical Reference Notes §5, Turbo BASIC XL documentation. Performance tests distinguish per-byte interpreted overhead from SIO round trips.
- Illustrative loop (constant identifiers below are provisional; final STATUS mapping in #43):
~~~basic
10 DIM BUF$(256)
20 OPEN #1,12,0,"Q:email"
30 PRINT #1;"SELECT body FROM messages WHERE id=42"
40 XIO RAWFIELD,#1,1,0,"Q:"
100 XIO READCHUNK,#1,0,1,"Q:"
110 STATUS #1,S
120 N=PEEK(748)+256*PEEK(749)
130 F=PEEK(747):LAST=F-2*INT(F/2)
140 IF N=0 THEN GOTO 500
150 BUF$=""
160 FOR I=1 TO N
170 GET #1,B
180 BUF$(LEN(BUF$)+1)=CHR$(B)
190 NEXT I
200 REM PROCESS BUF$ (NOT PRINT RAW UTF-8/CONTROL BYTES)
210 IF LAST THEN GOTO 500
220 GOTO 100
500 CLOSE #1
510 END
~~~
A block-capable language can replace GET loop with a block into allocated buffer for N bytes. For Turbo BASIC XL, BGET #1,ADR(BUF$),N (initialize allocated storage and track N rather than LEN); verify dialect. No promise support for arbitrary length with current firmware.

## Decision 21: column-specific access (agreed)

- Select individual/multiple columns by ordinal or result label (including SQL aliases). One-based ordinal; zero reserved; combined AUX1 low byte, AUX2 high byte gives 1..65535 (individual numeric bounds independently validated at current service limit). E.g. XIO FIELD,#1,3,0,"Q:" then INPUT #1;PRICE. For column C use C-256*INT(C/256),INT(C/256). General convention: whenever two independent XIO auxiliary bytes encode one 16-bit integer, AUX1 low, AUX2 high. Parameter number/type etc. remain independent operands.
- Prefer NAME(S) directly in XIO filespec, rather than requiring separate PRINT to specify column list. E.g. XIO FIELDNAME,#1,0,0,"Q:title" then INPUT #1;TITLE$; XIO FIELDS,#1,0,0,"Q:title,price" then INPUT #1;TITLE$,PRICE. XIO FIELDS,#1,1,0,"Q:1,3" illustrative ordinal list flavor. The database remains original OPEN on already-open channel; command determines meaning of suffix. No single stock BASIC INPUT syntax to specify field and destination simultaneously. XIO takes pointer to string temporarily terminated with EOL by BASIC; no established universal 255-byte limit for XIO string itself, but verify long dynamically constructed arguments and actual BASIC/dialect behavior in Altirra; bounded handler reads and protocol capacity, never silently truncate. Long lists can be dynamically constructed (DIM COLS$(512), COLS$(LEN(COLS$)+1)=...), and fallback streamed selection via XIO FIELDLIST then PRINT fragments terminated EOL. No claim that current 512-byte request capacity supports 512-byte payload.
- Validate all selectors before returning any data; unknown/ambiguous label error, quote unusual names (e.g. Q:'book title','price, including tax') with explicit reversible grammar and ordinal/alias alternative. Return requested order. Temporary selection preserves record/ordinary column and byte cursor; consuming temporary response restores prior position. Persistent selection explicitly requested, applies projection across sequential rows without rerunning SQL; configure/reset semantics and metadata for full vs selected column count to finalize. Multi-field selections should not advance selected record inadvertently. Clear persistent selection when replacing result unless explicitly designed otherwise.
- Mike wants current temporary limits removed/expanded near term: handoff #00009 says 8 snapshots, 4096 rows/result, 16 visible projected columns, 4096 bytes/field, 8192 bytes/encoded row, 4 MiB shared spool, 256 KiB encoded edit budget per snapshot, 512-byte SIO requests. These are NOT SQLite schema limits or permanent ABI. Prefer configurable resource quotas, capability disclosure and storage-backed structures; current wire widths may need versioned extensions. Do not advertise limits beyond what service actually supports. SQL query can project from tables with >16 columns as long as result fits current limits.

## Decisions 23–25: initial position, automatic advancement and indexing (agreed)

- Nonempty result starts record 1, column 1, byte offset 0 immediately after successful result publication. Empty result record=0, column=0, offset=0, EOF true. Successful non-result SQL and failed SQL preserve prior snapshot and all cursors. Initial position does not require NEXT. Async reset occurs upon success.
- Explicit by default, optional sequential; advance record only on complete logical row including framing. Temporary metadata/field retrieval not counted toward ordinary advancement.
- One-based record positions, projected column ordinals and SQL parameter numbers; zero-based byte offset and proposed ordinary Fuji language arrays. Never equate row index with underlying SQLite primary key. Seek exactly to end of stream valid (EOF), beyond end error. No configurable indexing base. JDBC and ODBC also use one-based rows/columns; SQLite C columns zero but bind params one, libpq zero-based. User wanted industry precedent; retain SQL Manager convention. See https://docs.oracle.com/en/java/javase/24/docs/api/java.sql/java/sql/ResultSet.html and https://learn.microsoft.com/en-us/sql/odbc/reference/syntax/sqlgetdata-function and https://www.sqlite.org/c3ref/column_blob.html and https://www.sqlite.org/c3ref/bind_blob.html.

## Decision 26: NOTE/POINT — 24-bit record positions (agreed; supersedes earlier record+byte suggestion)

Mike proposed combining both operands as one record number instead of retaining a column/offset. Q: is conceptually record-oriented; use independent FIELD and stream seek for column/byte.
- Atari BASIC POINT places first operand in IOCB AUX3/AUX4, second in AUX5; NOTE returns those. Confirmed in Atari BASIC Source Book ch13 XNOTE/XPOINT (verify exact unsigned range/rounding with stock BASIC). Low 16 bits in first operand, high 8 in second; full little-endian 24-bit unsigned. One-based records 1..16,777,215; 0=no record. NOTE reports selected record only, not exact stream byte position. Successful POINT resets column/byte cursors; failed POINT preserves previous state.
~~~basic
100 N=1000000
110 B=INT(N/65536)
120 R=N-B*65536
130 POINT #1,R,B
200 NOTE #1,R,B
210 N=R+B*65536
~~~
R=16960, B=15 for record 1,000,000; record 65536 R=0/B=1. Most queries use R=record and B=0. Test 65535/65536 boundaries, 24-bit max, rejects beyond result. Existing protocol u16/4096 row limits mean future wider wire version needed; do not promise 16M actual rows now. Avoid round-trip claims for partial field stream position (NOTE/POINT intentionally record only). No ordinary Q: byte seeks via POINT.

## Decisions 27–30: navigation and boundaries (agreed)

- NAV XIO with selector FIRST/LAST/NEXT/PREVIOUS/CURRENT. CURRENT resets read position within same selected row. Success resets column/byte sub-cursors and clears EOF; invalid movement preserves *all* positions, no wrap. NEXT at last or PREVIOUS at first => boundary error, POINT zero/out-of-range error. Navigation through empty result => no-record error.
- Sequential exhaustion RETAINS last record index, sets EOF. Mike rejected setting record=0 after last because it suggests circular behavior. Repeated read returns EOF 136, never wraps or resets. After consuming row 99 of 100 cursor=100 EOF false; after consuming row100 cursor=100 EOF true. PREVIOUS from last exhausted row selects 99; CURRENT selects 100 and clears EOF; FIRST selects 1. Record zero exclusively no selection (empty/no result). NOTE empty: 0,0; projected metadata (columns, count) remains accessible, reads EOF.
- While result EOF set, reject positional edits until explicit reselection. Direct SQL and saving prior staged edits independent of exhausted read position (SAVE_ALL; clarify single-record save guard). Raw-field EOF sticky within stream; end-of-record sticky in explicit mode. Distinguish three boundaries and status.
- A read error cannot implicitly reposition or close. No circular database.

## Decisions 31–35: direct SQL, staged editing, save (agreed)

- SQL remains full first-class interface, not discarded in favor of XIO: SELECT, INSERT, UPDATE, DELETE, DDL, transactions via PRINT followed by ordinary INPUT/GET. XIO only for extended operations; simple operations simple. Mike specifically asked to preserve direct SQL. Example title "DELETE FROM Books" is data if editing/binding, never infer SQL from content. Ordinary output is SQL; explicit EDIT/BIND/STREAMWRITE changes interpretation. Ordinary one-shot edit returns to SQL mode only on successful completion; failed/interrupted input has unambiguous recovery/cancel (don't accidentally execute following data as SQL); streamed edit persists until FINISH/CANCEL.
- EDIT by name/ordinal; EDITFIELDS explicit list of columns. Example XIO EDIT,#1,0,0,"Q:title":PRINT #1;"New Title". For multi-column edit, collect/validate full set before applying in-memory changes atomically; exact typed framing and null/escaping/binary data write contract still to detail. Do not blindly replace protected keys or joins. Whole-record replacement may eventually shorthand for all columns, not needed now. Prefer explicit column subset. Changes visible to future reads of same snapshot/alias, don't modify SQLite until explicit save.
- SAVE current selected record, SAVE_ALL all pending changes in backing snapshot. Return saved record count (not physical SQL row count), 0 clean success. Update only changed fields using existing identity grouping/checks/transaction model from #00009; single/multirow failures retain pending edits, no partial commits; SAVE_ALL atomic even if 100 dirty rows and 73rd fails. No implicit cursor movement. Existing save forbids explicit SQL transaction; preserve until reconsidered in remaining transaction decisions. Direct SQL DML uses normal autocommit or explicit BEGIN/COMMIT independently.

## Decisions 36–38: dirty state, close, edit target safety (agreed)

- Dirty introspection and REVERT current record, REVERT_ALL, REVERT_FIELD by selector. Revert to last saved snapshot baseline, not requery; preserve unrelated pending changes and cursor. Dirty rows list positions, not source IDs. Refresh as in #9; avoid silently destroying edits.
- IMPORTANT discovered OS contract: Atari CIO releases associated IOCB after CLOSE handler returns regardless of status. Atari Technical Reference Notes §9: https://www.atarimania.com/documents/atari-800-technical-reference-notes.pdf#page=138 . Therefore ordinary CLOSE cannot be rejected while preserving channel for recovery. CLOSE discards pending edits, abandons streams, rolls back open transactions, releases resources; never auto-save. Don't report dirty-only error on CLOSE implying channel remains usable. Handle actual close/transport errors without promising rollback of already committed writes.
- Provide CHECKCLOSE special XIO: raise error BEFORE actual CLOSE if unsafe, leaving channel open. Separate CAN_CLOSE metadata Boolean (and DVSTAT bit) for normal application control flow, preferable to TRAP. Consider dirty records, unfinished streams, open transactions, outstanding/unacknowledged operations. Example XIO CHECKCLOSE,#1,0,0,"Q:":CLOSE #1 (two statements); if trapping, distinguish CHECKCLOSE failure from actual CLOSE failure — actual close releases IOCB. Guard error is handler/request error, not suppressed SQL-only non-trapping flag. CAN_CLOSE through META then INPUT #1;OK, IF NOT OK THEN branch; offer status-only approach too. No single standard BASIC statement performs XIO plus returns arbitrary variable; colon not one statement, don't patch BASIC. Developer may save/revert/commit/rollback/cancel as appropriate, check again, or simply CLOSE deliberately discarding/rolling back.
- Explicitly reselect record via POINT/NAV (or use explicit cursor mode) before staged positional edits in sequential mode. Automatic advance invalidates edit authorization; never infer last-read record or silently edit successive record. Beginning edit/stream pins target; failure/reposition rules must ensure correct identity. Exhausted result requires explicit reselection for positional edits. Direct UPDATE remains normal SQL; SAVE_ALL of earlier edits is not cursor-based. Carefully test cases where automatic advancement occurs on field completion.

## Decision 39: per-field persistence, validation and diagnostic limits (agreed)

- Separate editable? (in-memory snapshot manipulation) from writable? (eligible to persist safely). Provide result/record/column predicates and reasons. Read-only permission enforces no database writes, including SAVE; introspection isn't enforcement. Protected keys/join columns, schema mapping, aggregate/ambiguous identity etc. detect. Existing service permits in-memory edits for otherwise unsaveable projections, with some key restrictions.
- Upgrade existing conservative query eligibility to permit persistable direct projected fields even alongside computed/unpersistable columns, where safe source identity can be established. Example SELECT title,price,price*0.9 AS sale_price FROM books: title/price persistable, sale_price not. Do NOT automatically reject all writes solely because projection contains computed field. Aggregate/grouped result usually no writable source. This is a new requirement, not implemented today.
- SAVE preflight every selected dirty field; if any unpersistable, reject whole operation retaining all changes (no silent partial saves). Other clean/nonselected unwritable columns don't block saves. Developer can REVERT_FIELD or correct pending edits. Report all discoverable validation errors (record position, field, code, reason). Transaction may stop at first constraint/storage/concurrency error; don't claim hypothetical later errors discovered, don't simulate all writes. 
- Bound retained detailed diagnostics by count AND byte quota (illustrative default 32 detailed errors or 8 KiB, whichever hits first; configurable/discoverable, not final). Continue counting reasonably inexpensive discovered errors, report errors.count (actual discovered), errors.available (retained), errors.truncated? (omitted), errors.validation_complete? (whether validation completed, not promise subsequent SQLite writes would succeed). Example 2000 invalid computed columns: count=2000 available=32 truncated=true complete=true; interrupted validation after 17: count=17 available=17 truncated=false complete=false. Indexed/paged structured retrieval, optional grouped summaries later. No unbounded RAM or dishonest exhaustive reporting.

## Decisions 40–42: metadata namespaces (agreed)

Supersedes flat illustrative selectors from #10/earlier examples. One META XIO, AUX1 category, AUX2 property, optional XIO string for record/column/diagnostic selector. All IDs below symbolic, numeric assignment at #53. XIO META,#1,RESULT,COUNT,"Q:" then INPUT #1;N. XIO META,#1,COLUMN,ACTUALTYPE,"Q:price" then INPUT #1;TYPE$. Retrieval via temporary response restores prior cursors; not mutate last operation metadata. Boolean predicates rendered as 1/0 for BASIC; Ruby-style ? names useful in future Fuji/SQL Manager, not parsed by BASIC. Nullability may be unknown; define unknown separate from false. 
- Result: count, index, empty?, eof?, dirty?, dirty_count, dirty_rows, editable?, writable?. Consider full vs persistent selected projection metadata.
- Record: index, size, dirty?, editable?, writable?, end?. Specify original vs serialized lengths; distinguish state after exhaustion from no selection.
- Column: count, names, index, remaining, name, declared_type, actual_type, nullable?, null?, length (raw bytes), serialized_length, bytes_remaining, end?, dirty?, editable?, writable?, write_error. Optional explicit ordinal/name selector; no cursor move.
- Last operation/query: success?, affected_rows, last_insert_id (not stale), has_result?, execution_time, saved_count, errors.count/available/truncated?/validation_complete?, indexed diagnostics. Distinguish SQL outcome from submission/transport/service errors (remaining #44–46), do not let metadata retrieval overwrite previous execution.
- Channel: database, state, busy?, transaction?, can_close?, read_only?, config; capabilities/resource limits (remaining #52/#57). Read-only static metadata, not DVSTAT flag.
- Return complete metadata for zero-row queries where applicable, no fabricated row-specific values. Snapshot-level metadata reflects pending edits. Prefer local cache for known current positions/counts/available flags; prevent stale or speculative state.

## Decision 43: standardized DVSTAT proposal (agreed)

STATUS #channel,S fills shared DVSTAT (decimal 746..749, hex $02EA..$02ED). S is standard CIO operation status, NOT arbitrary Boolean. Each STATUS call replaces shared bytes, so inspect/copy before checking another channel. STATUS non-consuming, no cursor movement, no overwriting SQL execution metadata; async result failure is execution state, not failure of STATUS itself. Terminal observation acknowledges the pending operation per #12. Test state flags and interactions. Exact status codes and capability negotiation still open.
| Address | Meaning |
|---:|---|
| 746 | execution state: 0 idle, 1 busy, 2 success, 3 failed, 4 cancelled, others reserved |
| 747 | flags, see below |
| 748 | available response/chunk bytes low |
| 749 | available response/chunk bytes high |

| Bit | Mask | Flag |
|---:|---:|---|
| 0 | 1 | Final chunk (not necessarily consumed) |
| 1 | 2 | End of result / EOF |
| 2 | 4 | Result available |
| 3 | 8 | Dirty records exist |
| 4 | 16 | CAN_CLOSE |
| 5 | 32 | Transaction active |
| 6 | 64 | End of field (consumed) |
| 7 | 128 | End of record |

Replaces older suggestion of READONLY flag at bit 6 and conflating final chunk/end of field at bit 0. Read-only is enforced and rarely polled; query metadata once if needed. Final chunk true while last bytes still buffered, end-of-field false until consumed; empty raw stream final and end true. Count is immediately available bytes in prepared response/chunk (16-bit), not total field length. No implicit advance due to inspection. Relative states for text field transitions need exact documented/latch behavior at implementation (not quantum superposition). 
~~~basic
STATUS #1,S
N=PEEK(748)+256*PEEK(749)
F=PEEK(747)
OK=INT(F/16)-2*INT(F/32)
~~~
OK is CAN_CLOSE via bit 4; deliberately supply simpler named-predicate metadata option as well, since stock BASIC bit extraction clumsy. Syntax examples not tested.

## Remaining agenda — resume with #44

Decisions 1–43 agreed conceptually. The following 15 remain, including details already anticipated. Do not treat them as finalized solely because preceding sections suggest preferred behavior.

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

Resume from decision 44 when Mike returns. This report intentionally records tentative decisions without authorizing implementation or suggesting that the examples already run.
