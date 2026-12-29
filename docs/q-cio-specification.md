# Q: Atari CIO database handler — implementation specification

[Current PC profile](q-cio-m1.md) uses read-only discovery at boot and lazy START at first locally valid OPEN. Display versions are informational on fresh START and immutable on replay. See the [caller reference](../qhandler/reference.md) for current behavior.

[M6c recovery](q-cio-m1.md#m6c-recovery) preserves the ABI and allocation. The [M6b PC profile](q-cio-m1.md#m6b-cooperative-cancellation) extends T23 with T24 OPEN, H bit 37 and logical feature 43. CONTROL 72 AUX 1,0 requests cancellation of pending async SQL via K action 2. Observe with STATUS or WAIT and acknowledge with K1. Confirmed cancellation is U state 4, error 5, outcome 3 and no publication. Local outcome 4 remains UNKNOWN. Systematic recovery is deferred to M6c.

2026-12-20 | Agreed design with [M0 review decisions](../chat_to_chat/00013-chatgpt.md). Only the [M1 through M6c PC subset](q-cio-m1.md) has been implemented.

The [M5b profile](q-cio-m1.md#m5b-pinned-raw-reads) implements read-only raw TEXT, BLOB and NULL, local logical windows and one nested inspection. [M5d1](q-cio-m1.md#m5d1-typed-rows) delivers counted typed rows with mask 8 and CIO 7. Persistent projection changes the binary row. Temporary previews remain textual. Both consumption flags latch at the last row byte. The [product guide](../qhandler/README.md#read-typed-rows) includes a BASIC GET example.

The [M3a profile](q-cio-m1.md#m3a-confirmed-direct-sql) adds separately authorized disposable writes and transactions with confirmed execution and local UNKNOWN recovery. [M3b](q-cio-m1.md#m3b-diagnostics) adds execution and request diagnostics, optional nontrapping SQL and failed OPEN inspection on @errors. [M3c](q-cio-m1.md#m3c-managed-databases) implements managed names, catalog lifecycle with cross-interface ownership, and system discovery on the PC. RETURNING remains deferred. Permission is fixed at OPEN.

The [M2d profile](q-cio-m1.md#m2d-metadata-and-configuration) defines the accepted read-only subset. A partially delivered ordinary row can be reformatted between completed CIO calls. Pending input, active temporary streams and unresolved transfers block changes. See the profile for last SQL state versus terminal wire status.

Companions: [staged implementation directive](q-cio-implementation-plan.md), [deferred enhancements](q-cio-deferred.md). Historical rationale: [design checkpoint, decisions 1–43](../chat_to_chat/00010-chatgpt.md), [SQL Manager handoff](../chat_to_chat/00009-codex.md). This document supersedes tentative examples and open semantic questions in the checkpoint; it does not replace the existing [console guide](sql-manager.md) or [v1 wire contract](fujinet-protocol.md). All new BASIC examples and ABI layouts require real interpreter/OS testing. The original direct SIO demo remains independent.

## 1. Scope and architecture (54–58)

Implement a native resident Atari CIO handler, initially installed by QHANDLER.XEX, using the existing optional FujiNet SQLite service and standard OS entry points. No interpreter patches, bytecode VM, replacement database engine or bundled Rails. SQL submission is first-class; XIO extends it, not replaces it. Keep unmodified BASIC, assembly and C usable. Use a shared bounded transfer buffer, small per-IOCB state, explicit lifetimes, and current native SIO mechanisms. Preserve the existing SQL Manager, v0/v1 clients, D:/N:/PCLink and other normal FujiNet behavior. Default service build gate OFF; trusted disposable-data write opt-in and managed-root restrictions remain mandatory.

Layer boundaries:

- Application/language (BASIC, C, assembly, future native Fuji).
- Native host integration (CIO; other platforms use their own conventions).
- Transport adapter (SIO, future IEC/SmartPort etc.).
- Common database service (sessions, snapshots, typed values, queries, transactions, metadata, edits, errors, streaming, capabilities).
- Existing SQLite and storage.

IOCB IDs, AUX, NOTE/POINT packing, DVSTAT, CIO errors and ATASCII are Atari adapter concerns, not the common service API. Expose platform-independent logical positions, typed values, capabilities and structured errors. Common conformance tests should be reusable by future adapters; respect native community practices rather than emulating Atari conventions elsewhere.

## 2. OPEN, identity and configuration (1–6)

Q logical names fold ASCII A–Z to a–z before validation against `[a-z][a-z0-9_]{0,15}`. Use canonical identity for alias conflicts, managed names, pins and future reserved service tokens. Preserve host path spelling, SQL, data and projected labels. M2c supports only configured books and optional archive aliases.

Q: == Q1:. Reserve Q0 and Q2–Q9, reject unsupported units; no default database. OPEN #1,12,0,"Q:books" selects a named database, not a table/query nor arbitrary filesystem path. Unknown database errors; no implicit creation/truncation. Initial AUX1=12 only: CIO itself controls transfer direction, so readonly is an independent DB permission. Reject unsupported modes (4/6/8/9 etc.).

| AUX2 mask | Meaning when set |
|---:|---|
| 1 | Sequential record advancement; default explicit |
| 2 | Database read-only (service authorization authoritative) |
| 4 | Async SQL submission |
| 8 | Typed binary result representation |
| 16 | Nontrapping database execution errors (not transport/request errors) |
| 32 | Field-oriented text; default whole-row text |
| 64,128 | Reserved, reject |

8 and 32 together invalid; all other flags orthogonal. Persist flags outside IOCB AUX bytes overwritten by later XIOs. GET_CONFIG/SET_CONFIG for runtime format/mode and future options, not more opening bits. Changing format resets subcursors and serialization on selected record, preserves edits and result, does not rewind sequential transitions; reject when busy or a special response is partially consumed. No casual permission escalation.

Each IOCB is logically independent: database connection/transaction, permissions/config, statement and bindings, result and edits, navigation/read positions, output mode, operation and diagnostic state. Multiple channels using Q: can access the same or different databases. Existing v1 is one ordered client, one nonce, global selected DB/worker status; it does not already provide this multiplexing. Design session/channel generation and per-channel operations without breaking original clients. Worker can serialize processing, but channels must have independent logical states.

## 3. SQL and parameters (7–12, 31, 47–48)

Default PRINT/PUT bytes append to a channel's statement buffer; ATASCII EOL ($9B) submits. Semicolon optional SQL syntax, not an execution delimiter. One SQL statement per logical line, including statements assembled across multiple BASIC lines using a trailing BASIC semicolon outside the quoted string. Explicit PUT #1,155 submits a byte-built statement. Validate actual SQL preparation/tail, not keyword or semicolon scanning. Bound all buffers before execution; rejected submissions do not accidentally execute prefixes. Preserve SQL restrictions for unsafe external facilities (ATTACH, extensions, arbitrary paths/PRAGMAs, etc.). Support normal authorized SELECT, DML, CREATE/ALTER/DROP TABLE, transactions; mutating RETURNING is a new requirement after replacement preflight/atomicity are solved, not supported by existing v1.

    10 OPEN #1,12,0,"Q:books"
    20 PRINT #1;"SELECT title,price ";
    30 PRINT #1;"FROM books ORDER BY id"
    40 DIM ROW$(255)
    50 INPUT #1;ROW$
    60 PRINT ROW$
    70 CLOSE #1

Non-result SQL is executed directly and reports affected rows, applicable insert ID and status; no implicit snapshot replacement. SQL BEGIN/COMMIT/ROLLBACK uses independent connection context per IOCB. Autocommit default; a fresh query on a second channel sees committed data subject to SQLite read transaction/locking semantics, never another channel's uncommitted writes. Do not hold transactions across unrelated sessions. CLOSE/reset rolls back active transactions. Snapshot SAVE/SAVE_ALL manages its own atomic transaction and rejects if explicit SQL transaction is active; mixing saves and SQL in one externally controlled transaction is deferred. Do not add redundant transaction XIOs as a prerequisite.

Bind actual SQLite parameters; per-channel pending bindings, numbered one-based. BIND command selects parameter/type and next output supplies typed value; explicit NULL no payload; text EOL-framed, raw binary length-framed. Support NULL/TEXT/INTEGER/REAL/BLOB as appropriate. Rebinding replaces, clear explicitly; accepted execution consumes pending set even on SQL failure, request rejected before acceptance does not. Validate missing/invalid/oversize binds, no carryover, no string interpolation. [M5a](q-cio-m1.md#m5a-sql-parameters) implements XIO 74 with slots 1–16, types 0–4 and CONTROL 4,0 CLEAR BINDS. Use ?, ?NNN and :name. Named SQL slots still use numeric XIO targets. Data modes are explicit: ordinary output SQL, BIND/EDIT/STREAMWRITE data; a title like DELETE FROM Books never executes in a data mode.

Async flag: return on acceptance, not execution success. One outstanding/unacknowledged operation per IOCB; a second submission fails without queue/replacement even when first completed but not observed. Reject competing reads/edits/config changes while busy; discard rejected SQL input, preserve first outcome. STATUS nonblocking, observing terminal via STATUS/WAIT/successful result access acknowledges. WAIT blocks until terminal, optional u16 timeout ms (AUX1 low), zero indefinite subject to BREAK/transport; timeout not cancel. CANCEL cooperative, completion may win; never imply committed write rolled back. Terminal publication atomic. Async SQL errors surfaced on observation, never unrelated BASIC execution. Independent channel submissions may be serialized by worker.

## 4. Results and navigation (9, 13–14, 18, 22–30, 49)

Result is a materialized ordered snapshot, including staged edits. External writes, same-channel DML and background services never implicitly refresh it. Source row identity is not result position. Save may reconcile affected shared source values within that same snapshot as already implemented; other snapshots and previously copied Atari scalars remain independent.

Successful row-producing query replaces clean snapshot (even zero rows); failed/non-result statement preserves old snapshot and all cursors. Reject replacement/RELOAD while any dirty rows; preflight before mutating RETURNING can step. Retain previous result if construction/quota/SQL failure. No silent eviction, save or discard. On success reset selection/projection/streams: nonempty row 1 column 1 byte 0; zero rows index/column 0, EOF true; zero-row result still has labels/count. Empty is not no result.

RELOAD re-executes the statement that created the active snapshot, with its original binding values, not the last SQL command. Reject busy/dirty/unfinished stream, preserve existing config and snapshot on failure, replace atomically and reset to first row (or empty state) on success. Only replay safe read queries: never reexecute mutating RETURNING as a reload; expose reload eligibility and reject unsafe origin. The PC profile retains the original read text. T15 also retains the original typed parameters. Clear or consume completed future bindings before RELOAD. META exposes compact SQL with comments removed and quoted text intact. No individual row reload in initial scope. Application restores meaningful selection from stable key itself; ordinal after reload may mean another record.

Record, projected column and bind indices are one-based. Byte positions are zero-based. The Atari NOTE/POINT ABI approved for M2 is uniform across languages. R occupies AUX3 and the low seven bits of AUX4. Reject AUX4 bit 7. B occupies AUX5. N=R+B*32768. Validate an integer 1..8388607 in the caller before packing because BASIC silently truncates B=256 to zero. Use variables, never negative low words or literal POINT operands. One million uses R=16960 and B=30.

    100 IF N<1 OR N>8388607 THEN GOTO 1000
    105 IF N<>INT(N) THEN GOTO 1000
    110 B=INT(N/32768)
    120 R=N-B*32768
    130 POINT #1,R,B
    200 NOTE #1,R,B
    210 N=R+B*32768
    220 END
    1000 PRINT "INVALID POSITION"

POINT validates against result, resets column and byte and clears EOF. Invalid POINT returns 171 without movement. NOTE is pure, zero when no selected row, and retains the last index at sticky EOF. Above 8388607 return a range error without partial output. Decimal NAV absolute XIO 64,6,0 with Q:decimal suffix and META index retain full 24-bit logical addressing subject to quotas. The service uses independent logical positions. See [Rev C measurements](../chat_to_chat/00012-codex.md).

NAV selectors FIRST/LAST/NEXT/PREVIOUS/CURRENT; CURRENT resets current record read position. Invalid movement errors, no wrap. Explicit mode reads record until exhausted, then boundary error until explicit navigation/current. Sequential mode advances only after complete logical row including framing. End of final row retains last index with EOF true, repeated reads EOF 136; CURRENT clears EOF, PREVIOUS selects preceding row. Empty index=0; navigation fails; NOTE 0,0. No circular database.

Field-oriented text: each projected field is one EOL-terminated CIO record. Whole-row text: one escaped CSV row per EOL. Binary: length-framed typed values, reuse existing encoding where possible. Format switching via config. GET, INPUT and native block reads share one stream cursor; no implicit rewind. After GET consumes all ten payload bytes of a ten-byte text field, EOL remains, INPUT returns empty string and consumes it. Further reads after framing obey mode boundaries, not fabricated empty values. Raw streams separate from text; sticky raw EOF.

    10 DIM TITLE$(100),AUTHOR$(100)
    20 OPEN #1,12,33,"Q:books"
    30 PRINT #1;"SELECT b.title,a.first_name||' '||a.last_name,b.price ";
    35 PRINT #1;"FROM books b JOIN authors a ON b.author=a.id"
    40 INPUT #1;TITLE$,AUTHOR$,PRICE

See the [tested five-field join](../examples/atari/q/fields.bas) and [assignment tests](../examples/atari/q/fieldtest.bas). CIO cannot see BASIC's variable list. Too few variables leaves remaining fields on same row (omitted BASIC variables unchanged); too many in sequential mode can read next row, explicit mode fails at boundary. No atomic variable assignment or interpreter introspection. Expose column count/index/remaining: nonnegative for current row (3,2,1 then 3 next row in sequential mode); 0 at exhausted explicit row or result EOF. Generic dynamic queries can loop over counts and read each field as string; heterogeneous types and oversized values need appropriate handling.

## 5. Encoding, types and selection (15–21)

SQLite classes NULL, signed 64-bit INTEGER, 64-bit REAL, UTF-8 TEXT, BLOB. No silent narrowing/coercion, no normalization, no implicit transliteration; exact numeric text round-trip precision where possible, decimal point locale independent, scientific notation as needed. BASIC may lack representable precision/range: read string/binary. Dates/times ISO text, integer epoch or Julian REAL handled by SQL; no new primitive. Declared vs actual type separate, unknown nullability distinct from false.

Default text reversible escape: backslash doubled, LF/CR/TAB as \n/\r/\t, unsafe bytes incl high/control bytes as \xHH (define exact safe set). ATASCII EOL $9B is not ASCII CR/LF and may occur in UTF-8; raw text bytes must not accidentally terminate records. CSV quotes after escaping, double embedded quotes; empty text distinct from NULL sentinel \N (literal backslash-N escaped). Field mode has no CSV commas/quotes delimiter. BLOB hex in text; raw bytes in typed/raw stream. Binary has explicit NULL tag. Numeric INPUT cannot represent NULL: project guaranteed values, COALESCE when semantically appropriate, read as string/test sentinel, or inspect metadata. No implicit default. Expose original and represented lengths plus raw UTF-8 access (é C3 A9). Display conversion separate future feature.

FIELD numeric ordinal uses AUX1 low/AUX2 high (1..65535); FIELDNAME/FIELDS use XIO argument e.g. "Q:title,price", then INPUT destinations. Names refer to projected labels including aliases; compare decoded selectors case-insensitively using SQLite identifier semantics (ASCII case folding only; no locale or Unicode normalization), including quoted labels. Preserve original label spelling for metadata and actual data unchanged. Reject unknown/ambiguous names, including case-only collisions even with an exact-case match, and duplicate resolved identities. Use ordinal alternatives or distinct SQL aliases to disambiguate; quoting permits delimiters/unusual names, not case-sensitive lookup. Reject embedded NUL in selectors. See [approved correction](../chat_to_chat/00021-chatgpt.md). Validate entire list before publication, preserve specified order. Temporary selected fields/metadata preserve ordinary record/column/byte positions and resume after reading; persistent selection explicitly applies across sequential rows, cleared on result replacement, distinguish full/projected counts. Long lists allow bounded streamed selector submission; no implicit 255-byte assumption for XIO path, validate actual BASIC input and handler/protocol bounds. Define reversible selector grammar and interrupted temporary response restoration at ABI gate.

When two AUX bytes represent one integer, AUX1 low, AUX2 high. Separate independent operands (category/property, number/type) not combined.

## 6. Large values (20,22)

The PC read profile pins one effective projected TEXT, BLOB or NULL value. See [working BASIC listings and status](../qhandler/README.md#read-raw-fields) and the [wire profile](q-cio-m1.md#m5b-pinned-raw-reads). XIO 81 selects, 82 prepares an optional window, 83 seeks, 84 reports delivered offset and 87 finishes. GET and counted CIO 7 share that offset. There is no terminator. A final window can be prepared before the field ends. Explicit windows may span several pages. Current limits remain 4096 decoded bytes and an 8192-byte serialized row. Independent streaming beyond those limits requires future capacity review.

The [M5c write profile](q-cio-m1.md#m5c-streamed-local-writes) pins one explicitly selected snapshot row and full-result field. Replace starts empty. Append requires matching effective TEXT or BLOB and copies any pending edits. PUT supplies literal length-counted bytes. TEXT follows the lossless EDIT policy even for malformed UTF-8. FINISH applies one local edit. ABANDON discards staging. SAVE or SAVE_ALL remains separate. No random-access writes.

## 7. Editing and persistence (31–39)

[M4a implementation](q-cio-m1.md#m4a-local-edits) covers local escaped-text edits, typed equality, dirty metadata, guarded close and revert on ordinary snapshots including read-only connections. A changed current publication restarts at byte zero. Equal edits preserve the cursor. Sequential final EOL revokes positional edit/revert authority until successful explicit NAV, POINT or a fresh result. REVERT ALL preserves deferred position and EOF. [M4b persistence](q-cio-m1.md#m4b-confirmed-saves) uses single-execution identity capture, confirmed saves and a replacement baseline spool. RESULT and RECORD writable mean at least one eligible field anywhere in the full nonempty scope. COLUMN 3,17 remains offset and 3,18 reports a structural reason. Static validation reports full-result column numbers. A successful save reconciles actual stored values across shared occurrences without refreshing computed values or membership. [M4c](q-cio-m1.md#m4c-reload-and-sql-history) adds explicit whole-result RELOAD and channel-local SQL history. Native binary mode comes later.

For M4, ordinary BASIC EDIT input defaults to the current actual storage class including staged changes. Numeric-looking text remains text. Existing NULL needs explicit type. Invalid conversion leaves overlay and position intact. Preserve explicit type overrides, BLOB/raw and canonical native tuples. Validate a multi-edit before publishing any field. BIND remains explicitly typed.

EDIT by name/ordinal, EDITFIELDS explicit subset; multi-field values validated together before any overlay publication; typed framing for NULL, text, real, int, binary. Explicit mode return to SQL after successful edit; failure/cancel recovery unambiguous, never reinterpret remaining data as SQL. No whole-record replacement initially. In sequential mode automatic advancement invalidates positional edit authorization: explicitly POINT/NAV/reselect before positional edit or use explicit cursor mode. At EOF require reselection for cursor-based edits/saves; SAVE_ALL allowed for earlier dirty rows. Pin identity on stream/edit start. Direct SQL unaffected.

SAVE current selected dirty record; SAVE_ALL all dirty records in snapshot, atomic, return count of selected dirty result positions (not physical rows), zero clean success. Existing baseline source keys, column origin, shared joined-identity grouping, protected PK/join keys, optimistic check and transactional rollback. Save failures preserve all pending edits. No partial commits, implicit cursor movement, accidental writes to wrong row or cross-database saves. Reconcile shared source values within same snapshot preserving unrelated edits. Existing eligible joins limited to safe two-table equality with INTEGER primary keys; extend eligibility to direct persistable columns of otherwise mixed computed projections where identity is proven, not arbitrary join writes. Editable in memory and writable/persistable distinct, readonly enforced server-side. Preflight selected dirty fields; unpersistable dirty field fails entire selected save; unrelated clean fields don't block. Errors include every discoverable validation failure, not unexecuted downstream constraints.

REVERT_FIELD/REVERT current/REVERT_ALL restore last saved snapshot baseline, not DB refresh. Dirty predicates/count/list/current or specified record/field; 1-based result positions not SQL PKs, no movement. SAVE/REVERT explicit; no unsaved state silently discarded through requery. Ordinary CLOSE is exception: CIO releases IOCB even on failure; cleanup discards edits/unfinished streams, cancels, rolls back and releases. CHECKCLOSE raises before actual CLOSE and preserves channel; CAN_CLOSE via STATUS or metadata detects dirty/unfinished/transaction/busy/unacknowledged. Actual CLOSE never implicitly saves. Explicit CLOSE can deliberately discard work. Distinguish actual close transport uncertainty from guarded close.

## 8. Metadata, DVSTAT and errors (10,39–46,52,57)

Single META XIO, AUX1 category, AUX2 property, optional Q: suffix selector; returns temporary response via INPUT/GET, consumes no normal stream; preserve execution diagnostics and prior cursors. Boolean 1/0, unknown distinct. Symbolic predicate names with ? are conceptual, not BASIC identifiers. Use bounded temporary response and pagination for large lists.
| Category | Required properties (symbolic) |
|---|---|
| RESULT | count, index, empty, eof, dirty, dirty_count, dirty_rows, editable, writable, reload eligibility, full column count, result SQL |
| RECORD | index, size/raw vs serialized, dirty, editable, writable, end |
| COLUMN | count, names, index, remaining, name, declared_type, actual_type, nullable, null, length, serialized_length, bytes_remaining, end, dirty, editable, writable, write_error |
| EXECUTION | success, affected_rows, applicable last_insert_id, has_result, elapsed time, saved_count, outcome, error metadata, execution SQL |
| ERRORS | symbol/code, message, SQLite primary/extended code, diagnostics count/available/truncated/validation_complete, indexed detail; request vs execution vs failed OPEN |
| CHANNEL | database, state, busy, transaction, can_close, read_only, configuration |
| RESOURCE | max_rows/columns/field_bytes/row_bytes/snapshots, active snapshots, memory_limit/used/free, storage_free; snapshot memory/storage/edit bytes and storage type |
| CAPABILITY/VERSION | individual supported features, protocol versions, service version, handler version |

SQL execution metadata independent of active result; clear stale counts/IDs on failure or inapplicable new statement, don't report old insert IDs. elapsed service time not SIO time. Metadata on zero-row result valid where applicable; no fake record field. Separate last request errors from SQL outcome; rejection of competing submission must not overwrite active async outcome. Successful ordinary request clears last request error; metadata/STATUS do not clear diagnostics; next execution replaces/clears execution outcome; CLOSE releases normal diagnostics. Failed OPEN diagnostics retain independently by IOCB and are inspectable even if open failed or closed, until next applicable OPEN/explicit clear/reset. Optional explicit clear_errors operation. Bound details count AND size (candidate 32 or 8 KiB whichever first, discoverable/configurable); count actual discovered, available retained, truncated, validation_complete, don't claim unperformed SQLite validations. Return structured position/column/reason. Diagnostic query itself cannot destroy inspected error.

STATUS #1,S fills shared DVSTAT, not arbitrary result in S. Copy before another STATUS. Pure wrt data cursors/SQL diagnostics; observes terminal async state.
| Address | Content |
|---:|---|
| 746 | 0 idle, 1 busy, 2 success, 3 failed, 4 cancelled; other values reserved |
| 747 | flags below |
| 748 | immediately available prepared response bytes low |
| 749 | available bytes high |

| mask | flag |
|---:|---|
| 1 | final chunk (not necessarily consumed) |
| 2 | result EOF |
| 4 | result available |
| 8 | dirty records |
| 16 | CAN_CLOSE |
| 32 | transaction active |
| 64 | end of field consumed |
| 128 | end of record |

Do not conflate final chunk and consumed end; empty raw stream final+end. Available chunk length not full field. Exact end latch timing for sequential advancement must be documented/tested. Readonly metadata not a status bit. Standard BASIC bit check CAN_CLOSE: F=PEEK(747):OK=INT(F/16)-2*INT(F/32).

Reuse native Atari CIO/SIO errors; no new Atari status codes. Proposed mapping to verify against OS: 1 success, 128 BREAK, 129 already open, 132 invalid cmd, 133 not open, 135 readonly, 136 EOF, 137 truncated record, 138 timeout, 139 NAK, 143 checksum, 144 general device/service/SQL failure (including busy/dirty/conflict), 146 unsupported, 162 storage full, 170 missing database, 171 invalid POINT. Preserve original transport codes. Default DB failure propagates to BASIC TRAP (jump, not GOSUB; rearm; PEEK(195) saved error), AUX2 bit4 permits explicit status checking of database execution failure only. Transport and invalid request still raise CIO errors; STATUS call success independent of SQL state. Retrieve structured diagnostics with META, not invented BASIC error types.

Reserved Q:@ endpoints (no arbitrary filesystem path; ordinary Q: requires DB):
- Q:@errors: diagnostic-only, open separate IOCB then META OPENERROR/MESSAGE with Q:<failed IOCB> selector; returns retained failed-OPEN information including 170 missing DB, no normal connection needed. Ensure ownership/session scope.
- Q:@catalog: list/create/drop named managed DBs, explicit create/drop authorization independent of ordinary writes, bootstrap even without preexisting database. Use existing canonical owner-authorized root, validated name/prefix/application ID, symlink protections; existing demo/active/live-retained DBs protected, confirmation on destructive DROP. No arbitrary path or remote root configuration. Example OPEN #1,12,0,"Q:@catalog", PRINT #1;"CREATE DATABASE email", CLOSE #1; then open Q:email and create tables. Reuse manager operations, not SQLite's nonexistent CREATE DATABASE syntax directly.
- Q:@system initially readonly capabilities, versions, resource limits/usage; broader bidirectional administrative configuration deferred. Resource checks advisory not reservations.

### Approved implementation policies

STATUS, WAIT or successful result observation precedes diagnostic META replacement of unobserved outcomes. CONTROL ABANDON discards incomplete or poisoned input and restores parked cursors without undoing completed work or cancelling running SQL. Wire pages of 224 bytes do not cap future logical READCHUNK sizes. Catalog authorization is separate from database writes. The confirmed catalog spelling is DROP DATABASE name CONFIRM name. Configured and managed names must not collide.

Idle defaults are 60 minutes for clean or dirty snapshots, 5 for transactions and server uploads. Apply the shortest applicable timeout. Active statements use execution deadlines. Use shared admission plus individual limits, including space for both snapshots during replacement. The [M1 profile](q-cio-m1.md) lists the subset currently applicable.

## 9. Session reset, write uncertainty and quotas (50–52)

Reset/warm/cold reboot/power loss: handler init establishes fresh session, invalidates previous host generation, cancels outstanding work, rolls back open transactions, abandons staged edits/streams, releases snapshots/handles without implicit save. Fence late worker results and stale requests by session/channel epoch. FujiNet independent services unaffected. If reset not detectable immediately, server expiry/known fresh handshake cleans up; don't impose short expiry arbitrarily on legitimate inactive snapshots; document timeout and recovery. Committed data intact.

Lost replies: outcomes success/failure/unknown, distinguish transport failure from definitive SQL failure. Unique mutating operation identity scoped to session/channel/sequence (or equivalent collision-free scheme). Identical retry recovers cached outcome, never reexecutes operation; different bytes for same identity/stale IDs rejected. Reuse existing v1 replay design, extend carefully for multiplexing, bounded retained recent outcomes and status/reply identity. No implicit retry under new identity after uncertain commit, reset or eviction. If outcome irrecoverable report original transport error and UNKNOWN metadata when communication resumes, application decides. In-memory only initially; no exactly-once promise across reboot. Apply to DML, DDL, SAVE, COMMIT, manager creates/drops, etc. Read transfer replay must not duplicate consumption.

[M5d2 PC Q limits](q-cio-m1.md#m5d2-pc-capacity) default to 4096 rows and 16 columns. T22 and T23 permit operator selection up to 32768 and 32 within existing byte and time budgets. Discover effective values per channel. EDITFIELDS batches and SQL bind slots remain independently limited to 16.

Existing v1 limits (not permanent public ABI): 8 snapshots, 4096 rows/result, 16 columns, 4096 bytes/value, 8192 encoded row bytes, 4 MiB aggregate spool including offsets, 256 KiB edited/saved encoded budget per snapshot, 512-byte SIO request including overhead; labels share 256 bytes. Aggregate spool is file-backed in current PC implementation, not necessarily RAM; excludes SQLite working memory. Existing deadlines cooperative, not hard OS call deadlines. Measure actual RAM/PSRAM and storage separately. Quotas configurable/discoverable with per-channel and global accounting; clean failure preserves old result/edits, no silent truncation/eviction; account for building candidate replacement alongside old result. PC and physical limits may differ. Protocol indexing capacity is not resource promise. Resource/usage metadata above.

## 10. ABI allocation, compatibility and installation (53–57)

Hybrid XIO allocation: grouped NAV, REVERT, async control (except commands requiring both AUX bytes), META, config and close management; dedicated ordinal field selection, SAVE/SAVE_ALL, BIND, RELOAD, stream ops needing full arguments. No need global uniqueness across devices but respect CIO reserved commands. Use the [approved allocation direction](q-cio-m0-abi.md) with XIO 64–87 and 88–95 unassigned. Freeze later payloads only after testing. Reject ambiguous XIO prefixes without EOL inside the first 255 bytes. Generate assembly/C/future Fuji constants and optional BASIC definition fragments (Q prefix avoids keyword tokenization; 128 variable budget), no assumed constants in runnable samples. Never repurpose allocated IDs within compatible version.

Protocol, service and handler versions independent; negotiate shared protocol/capabilities during initialization and cache for session, reject incompatible versions cleanly. Existing clients continue working on original feature sets; distinct capability for each optional facility, unknown=>unsupported, no version-number inference. Runtime limits separate. Only advertise actually implemented/testable facilities; optional future capabilities absent. Incompatible semantics require new version, not silently reinterpret old request.

Installer checks HATABS and memory, no overwrite unrelated handler, reserve resident memory correctly, establish fresh session/compatibility, leave DOS usable; failed install restores state. Correct warm reset hook/ownership and safe repeated load; cold boot requires reinstallation initially. Target 2–4 KiB code, shared 256-byte transfer buffer (measure required framing scratch), 32–64 bytes/channel, under 5 KiB total resident as engineering target. Measure FRE(0) before/after, code/BSS, per-channel, peak stack, transient loader, performance/SIO round trips. Prefer smaller/simple over premature optimization; explain deviations. No expanded RAM requirement.

Primary development Altirra + FujiNet-PC, stock BASIC Rev C first, documented CIO/native block callers, C/assembly. Target 48 KiB+ Atari 400/800/XL/XE (including physical 800/800XL), baseline DOS 2.0S/2.5, SpartaDOS X and Turbo-BASIC XL secondary, others best-effort. Experimental stock 16 KiB 400/600XL test without restricting main design; 8 KiB deferred. Distinguish designed vs tested, especially real SIO and ESP32 runtime. See plan for acceptance tests. Automatic handler bootstrap from FujiNet/850-like behavior deferred.

## 11. References and authority

See historical checkpoint for earlier worked examples, OS references and rationale. Authoritative implementation evidence remains development log and source, not this design; [technical notes](https://bitsavers.trailing-edge.com/pdf/atari/400_800/CO16555_Atari_Home_Computer_Technical_Reference_Notes_1982.pdf), [BASIC reference](https://www.atarimania.com/documents/Atari-Basic-Reference-Manual-Rev-C.pdf), [BASIC Source Book](https://www.atarimania.com/documents/The-Atari-BASIC-Source-Book.pdf), [SQLite limits](https://www.sqlite.org/limits.html). Test against real BASIC and current repo, not merely examples or bridge mocks. Raise discrepancies rather than inventing semantics; all outstanding allocation/framing/storage implementation questions go through design review.
