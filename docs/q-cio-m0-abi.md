# Q: M0 allocation review • draft 2.0 • 2026-12-20

[M6c recovery](q-cio-m1.md#m6c-recovery) preserves the ABI and allocation. The [M6b PC profile](q-cio-m1.md#m6b-cooperative-cancellation) extends T23 with T24 OPEN, H bit 37 and logical feature 43. CONTROL 72 AUX 1,0 requests cancellation of pending async SQL via K action 2. Observe with STATUS or WAIT and acknowledge with K1. Confirmed cancellation is U state 4, error 5, outcome 3 and no publication. Local outcome 4 remains UNKNOWN. Systematic recovery is deferred to M6c.

The [M0 review](../chat_to_chat/00013-chatgpt.md) approved XIO 64–87 and the architecture. The [M1–M6c profile](q-cio-m1.md) supersedes draft layouts for implemented operations. All other payloads and capability details remain provisional. Read with the [contract](q-cio-specification.md), [milestones](q-cio-implementation-plan.md), [deferred register](q-cio-deferred.md) and [M0 evidence and review questions](../chat_to_chat/00011-codex.md). Keep [v0/v1](fujinet-protocol.md) frozen. Generate ca65, C, Fuji and selective BASIC Q-prefixed constants from one reviewed table after approval. BASIC has a limited variable budget.

[M5d2](q-cio-m1.md#m5d2-pc-capacity) preserves all allocations. Discover effective rows and columns with META 7,1–2. T22 supports up to 32768 and 32 on PC. The 16-target edit batch and 16 SQL bind slots are independent.

## Atari interface

Decimal unless prefixed by $. All multibyte integers little-endian. A/B are separate unsigned AUX1/2 bytes. W combines A+256B. A dash means zero operands or no additional data. For custom SPECIALs use Q: or Q1: plus the indicated suffix, terminated by $9B. Require the terminator within the first min(ICBLL/H,255) bytes, including prefix and terminator. Thus at most 252 suffix bytes for Q:. Reject ambiguity at Rev C truncation. Native callers supply actual inclusive length. POINT and NOTE use the real indexed IOCB instead of parsing a stale path. Keep open mode/config privately and restore direction after SPECIAL. Test direct PUT vector as well as CIOV.

|CIO|Direction|Operands and effect|
|---|---|---|
|3 OPEN|out|12,flags and endpoint. Allocate generation and independent state only on success|
|5 GET RECORD|in|through $9B, text only. OS record limits apply|
|7 GET CHARACTERS|in|one byte in A when length zero or block in ICBAL/H of ICBLL/H bytes|
|9 PUT RECORD|out|CIO record semantics, text only|
|11 PUT CHARACTERS|out|A or block as for 7, arbitrary bytes in binary modes|
|12 CLOSE|control|release even on failure, cancel, rollback, discard, never save|
|13 STATUS|in|DVSTAT below, no cursor movement|
|37 POINT|out|AUX3 and AUX4 bits 0–6 low 15, reject AUX4 bit 7. AUX5 high 8, record 1..$7FFFFF|
|38 NOTE|in|same layout, zero if no current row, pure, range error above $7FFFFF|
|14+ otherwise|SPECIAL|only the entries below and 37/38 supported|

Q: and Q1: equivalent. Reject Q0 and Q2–9. Name required, fold ASCII A–Z to a–z then validate `[a-z][a-z0-9_]{0,15}`, configured alias or future managed database. No filesystem paths, fallback or implicit creation. Reserve @errors for failed-open diagnostics, @system for read-only inspection, @catalog for separately authorized management. Proposed catalog lines LIST DATABASES, CREATE DATABASE name, DROP DATABASE name CONFIRM name, case-insensitive keywords, same canonical repeated name, never pass through to SQLite. List returns a name column. Require authorization even for confirmed requests.

OPEN flags 1 sequential, 2 force read-only, 4 async, 8 typed, 16 nontrapping database execution errors, 32 field text. Zero means explicit whole-row synchronous trapping text under server policy. Reject 8+32, 64, 128 and unsupported bits. Effective read-only includes server policy. Never change permission via SET.

|XIO|Name|A,B or W|Suffix or subsequent transfer|
|---|---|---|---|
|64|NAV|1 first, 2 last, 3 next, 4 previous, 5 current, 6 absolute in A. B=0|6 takes a decimal 1..16777215 record suffix, otherwise empty|
|65|FIELD|W ordinal|temporary read|
|66|FIELDNAME|0 temporary or 1 persistent,0|single label|
|67|FIELDS|0 temporary, 1 persistent or 2 reset,0|list, empty for reset|
|68|SELECT_LIST|target,0|next output list through EOL. Targets 1 temporary, 2 persistent, 3 EDITFIELDS (M4a)|
|69|META|category,property|optional selector below, temporary read|
|70|CONFIG|1 get or 2 set,flags for set only|get returns decimal effective flags and EOL|
|71|GUARD|1 CHECKCLOSE,0|fail if unsafe, keep open|
|72|CONTROL|1 cancel SQL, 2 abandon transfer, 3 clear diagnostics, 4 clear binds,0|3 accepts failed slot on @errors. 2 restores parked cursor, discards partial input or staging|
|73|WAIT|W milliseconds|0 indefinite, BREAK/timeout leaves operation pending|
|74|BIND|parameter 1..255 (PC 1..16),type|next value below|
|75|EDIT|W ordinal or 0|single label suffix if 0, then one typed value|
|76|EDITFIELDS|0,0|list then typed values in order|
|77|REVERT|1 field, 2 row, 3 all,0|field uses single selector suffix|
|78|SAVE|0,0|current dirty position|
|79|SAVE_ALL|0,0|all dirty positions|
|80|RELOAD|0,0|rerun only eligible origin|
|81|RAW|W ordinal|pin current raw value, offset 0|
|82|READCHUNK|W requested 1..65535|prepare a bounded logical chunk up to W across pages, GET actual bytes|
|83|SEEK|0,0|decimal u32 offset suffix, through exact end|
|84|TELL|0,0|temporary decimal offset and EOL|
|85|STREAMWRITE|1 replace or 2 append,3 text or 4 blob|single selector suffix, pin target|
|86|WRITECHUNK|W length 1..65535|next W arbitrary bytes, split internally|
|87|FINISH|0,0|release raw read or validate and publish staged write|
|88–95|unassigned|—|95 used only to inject mock failure|

No aliasing of established IDs. Unknown commands 132, recognized unavailable facilities 146. [OS definitions](https://github.com/cc65/cc65/blob/master/asminc/atari.inc) put SPECIAL at $0E. Avoid screen 17/18, DOS 32,33,35–39,41–44,48,254 except deliberate 37/38. SPECIAL dispatch is device-local. Rev C probe reached Q vectors for 64–95. This does not establish compatibility with every DOS extension.

### Representation and transfers

* SQL output accepts printable ASCII, assembled across calls until $9B. Propose 4096 bytes excluding EOL and a separately negotiated smaller limit if needed. Reject embedded NUL, oversize, empty or multiple statements. Validate prepared statement and tail under authorizer before stepping. On partial failure poison output until explicit abandon or close. Never reinterpret leftover bytes as SQL. Successful data completion returns to SQL at a call boundary. For binary blocks require exact remaining size or smaller and reject excess before publication.
* Labels use an ASCII identifier, # followed by a positive decimal full-result ordinal, or a double-quoted UTF-8 label represented with the escapes below and doubled double quotes. Commas outside quotes separate entries, no whitespace outside quotes. Compare decoded labels case-insensitively using SQLite identifier semantics (sqlite3_stricmp or equivalent; ASCII folding only), including quoted labels. Preserve original labels for metadata; never fold actual data. Reject embedded NUL, unknown, ambiguous (including exact-case matches among case-only collisions) and duplicate resolved columns. See [approved correction](../chat_to_chat/00021-chatgpt.md). Validate up to negotiated column count and 4096 encoded bytes atomically. FIELDNAME requires a label. Persistent selection resets subcursor on current row. FIELD, RAW and ordinary edit ordinals index visible columns, resolve to immutable full identity at selection. List # references including STREAMWRITE always use full ordinals.
* Escape bytes $20–$7E literally except backslash doubled. LF, CR and TAB become \n, \r and \t. All remaining bytes become \xHH uppercase, including every UTF-8 high byte and $9B. NULL alone is \N, literal backslash-N is \\N. BLOB propose \B followed by uppercase hex to distinguish empty blob. Integers signed decimal, REAL shortest round-trip decimal with decimal point or exponent, preserve negative zero, reject unrepresentable nonfinite values explicitly. Whole rows join with comma, quote empty text and any field containing comma or quote, double internal quotes, end once with $9B. Field mode emits escaped value then $9B without CSV quoting. No implicit BASIC CSV parser.
* Type IDs 0 NULL, 1 INTEGER, 2 REAL, 3 TEXT, 4 BLOB. Typed rows = u16 visible count then repeated tag u8, byte length u32, bytes. NULL length 0, signed two's complement i64 and IEEE binary64 length 8, UTF-8 and blob literal bytes. No EOL. Native EDIT may use those tuples without count. BASIC defaults to text interpreted by the current actual storage class, with explicit overrides per M4 review. M4 needs tuple decoding before M5 typed reads. BIND uses A as SQLite slot and B as type. NULL immediate, numbers decimal ASCII and text escaped through EOL, blob u32 length then bytes. Require contiguous slots 1..limit (initial 16), support ?, ?NNN and :name via SQLite indices, repeated name shares index. Reject holes, missing/extra and unsupported spellings using token-aware validation. No interpolation. Accepted SQL consumes binds even on failure. Pre-accept rejection preserves them.
* Raw TEXT/BLOB only initially, NULL distinct in META, length zero. Raw data has no terminator. Direct GET refills automatically, explicit chunk mode requires consuming prepared bytes before next request. GET past raw end 136 repeatedly, exhausted READCHUNK succeeds with zero. FINISH or abandon restores parked ordinary position. Append starts with prior bytes, replace empty. FINISH validates total, type, renderability and quota before one overlay change. Preserve TEXT bytes even when UTF-8 is malformed. Never persist until SAVE.
* One temporary response at a time. Park ordinary or raw cursor including pending framing, offset and latches. Block nested responses, movement and mutation until consumed or abandoned. Final byte restores immediately, no automatic spill into parked stream within same native block. Serve short counts at boundaries, report actual IOCB transfer count and preserve native EOF/truncation status. Verify block short-read behavior in ROM before freezing. Errors advance only delivered bytes. Never retry a partially delivered block from byte zero.

## META selectors

Properties numbered from 1 **left to right** within each decimal category. Scalar reply is one escaped field plus $9B, boolean 0/1, decimal integers, unknown \N. No fabricated defaults. Lists return count sent, next start (0 finished), then one item per record, each EOL terminated. Selector suffix is comma-separated key=unsigned-decimal pairs, unique, no spaces. r row and c visible column default current, s start defaults 1, n page count defaults 16 max 32, i detail index, d diagnostic domain (1 request default, 2 execution, 3 failed OPEN), f feature index. Category 9 instead takes bare failed IOCB 0..7 on @errors. For indexed failed details allow appended ,i=N. Reject inapplicable keys. Cap encoded page at 8192 bytes, short page with continuation or explicit oversize error. Invalidate continuation after state change.

|A|Category|B in order|Selectors|
|---|---|---|---|
|1|RESULT|count, index, empty, eof, dirty, dirty_count, dirty_rows, editable, writable, reloadable, full_column_count, sql|s,n for dirty_rows|
|2|RECORD|index, raw_size, serialized_size, dirty, editable, writable, end|r|
|3|COLUMN|count, names, index, remaining, name, declared_type, actual_type, nullable, null, length, serialized_length, bytes_remaining, end, dirty, editable, writable, offset, write_error|r,c or s,n for names|
|4|EXECUTION|success, affected_rows, last_insert_id, has_result, elapsed_ms, saved_count, outcome, error_code, error_message, sql|—|
|5|ERRORS|symbol, code, message, sqlite_primary, sqlite_extended, count, available, truncated, validation_complete, detail|d,i|
|6|CHANNEL|database, state, busy, transaction, can_close, read_only, configuration|—|
|7|RESOURCE|max_rows, max_columns, max_field_bytes, max_row_bytes, max_snapshots, active_snapshots, memory_limit, memory_used, memory_free, storage_free, snapshot_memory, snapshot_storage, edit_bytes, storage_type, max_sql, max_list, max_binds, spool_limit, spool_used, max_channels, max_diagnostics, max_diagnostic_bytes, idle_ms|—|
|8|CAPABILITY|supported, protocol_major, protocol_minor, service_version, handler_version, feature_list|f for supported, s,n for list|
|9|OPENERROR|same as 5|failed slot|

Detail = one escaped CSV record of row,column,symbol,reason. Code is native status, symbol stable ASCII reason such as BUSY, DIRTY, CONFLICT, UNKNOWN. Retain up to 32 details or 8192 bytes, whichever first. Count all discovered failures, distinguish incomplete validation. Request errors clear on next successful ordinary request. STATUS/META preserve them. Execution outcomes 0 none, 1 success, 2 failed, 3 cancelled, 4 unknown. Replace execution data on accepted operation, clear inapplicable counts and IDs. Failed OPEN retained separately per session slot through CLOSE until next applicable OPEN, clear or reset.

Proposed feature bitmap, bit 0 least significant, numbered in order within each row. Higher unknown bits ignored, unknown feature unsupported. Require core identity/replay in 2.0. Never infer support from version or permission from support.

|Bits|Features in ascending order|
|---|---|
|0–7|named read, whole text, multi-channel, sequential, field text, NAV, NOTE/POINT, decimal absolute|
|8–15|temporary fields, persistent fields, streamed lists, META, configuration, guarded close, nontrapping, failed-open endpoint|
|16–23|DML, DDL, transactions, RETURNING, catalog list, create, drop, system endpoint|
|24–31|edit, multi-edit, revert, save, save_all, join save, mixed computed projection save, reload|
|32–39|ordinal bind, named SQL slots, blob bind, typed rows, raw read, seek/tell, chunk read, replace stream|
|40–47|append stream, async, wait, cancel SQL, indexed diagnostics, resource reporting, raw UTF-8, block I/O|

## State and status

Successful row results atomically select row and column 1, byte 0, reset projection. Empty has labels, index 0 and EOF. Failed or non-row SQL preserves result and cursor. Reject dirty replacement before stepping. RELOAD retains original safe read and copied binds only. Movement invalid leaves all positions unchanged. CURRENT rewinds row, POINT clears EOF, NOTE never moves. Explicit exhaustion returns 144 BOUNDARY. Sequential transition occurs on consumption of final framing byte, immediately exposing next row and remaining count. Final EOF retains last index, remaining zero, repeated 136. Require explicit reselection after auto-advance for positional edits and current save. SAVE_ALL still allowed. Reconfiguration preserves row and edits, resets serialization without undoing advancement. Reject while busy or partial transfer.

DVSTAT 746 state 0 idle, 1 busy, 2 success, 3 failed, 4 confirmed cancelled. 747 masks 1 final prepared chunk, 2 result EOF, 4 result present, 8 dirty, 16 can close, 32 transaction, 64 field consumed, 128 row consumed. 748–749 u16 unread prepared bytes. Final refers to active response, may precede consumption. Empty raw sets 1 and 64. Latch 64/128 on delivered final field/row framing, both on final field. In CSV count separators as field framing. Preserve across STATUS and automatic advance until first byte of next unit, explicit navigation, reformat or replacement. STATUS reflects local consumption even with prefetched pages. Copy DVSTAT immediately.

One unacknowledged SQL operation per channel. Async returns on acceptance. Reject competing work without replacing outcome. Terminal observation through STATUS, WAIT or successful result access acknowledges. STATUS returns CIO success even on SQL failure. WAIT or synchronous submission raises execution error unless bit 16. Timeout leaves job intact. CANCEL cooperative, completion can win. CHECKCLOSE refuses dirty, transaction, incomplete transfer, busy or unobserved terminal. CLOSE always releases locally, report uncertainty separately.

|Native status|Use|
|---|---|
|1,128,129,130,131|success, BREAK, already open, missing device/unit, write-only|
|132,133,134,135|invalid command/arguments, closed, bad IOCB, read-only|
|136,137|EOF, truncated record|
|138,139,140,142,143|timeout, NAK, framing, overrun, checksum|
|144,146|service/SQL/busy/conflict/boundary, unsupported facility|
|162,170,171|storage full, database missing, invalid POINT|

Preserve native transport errors. Use 144 plus structured detail for logical quota. Never suppress transport or request errors. UNKNOWN is a diagnostic outcome after lost confirmation, never a new CIO code.

## Parallel $79 wire proposal

Unit 1. Independent service, handler and wire versions. New low-bit commands checked against sioDatabase dispatch. Never send new data under legacy opcodes. DCB DSTATS $40 read, $80 write. Zero unused and reserved bytes. Reject wrong direction, AUX, length, reserved bits, version, range or generation before side effects. Slot 0..7 is a logical transport slot mapped locally from IOCB, 8 session control. Single trusted host per v2 service. No authentication implied.

|Command|Direction, DBYT|AUX16|Meaning|
|---|---|---|---|
|H $48|read 32|0|discovery, never resets|
|T $54|write 32..256|DBYT|request fragment|
|U $55|read 64|slot|nonblocking inspect, no implicit ACK|
|Y $59|read 256|slot in high 4 bits, page in low 12|immutable page, 224 payload bytes|
|K $4B|write 32|32|out-of-band control of identified operation|

[M4a](q-cio-m1.md#m4a-local-edits) takes precedence for text editing and staging. H bits 16–20 respectively enable EDIT including explicit text tags, multi-edit, REVERT, GUARD and dirty metadata. Handler v1.9 requires $1FFFFF. Marked T10 sets $C0. T11/12 carry value fragments/final bytes. T75–77 use position plus action. Binary tuples require a future distinct mode. COLUMN 3,17 shipped as offset. M4b allocates 3,18 for write_error.

[M4b](q-cio-m1.md#m4b-confirmed-saves) adds T13 OPEN using the marked $C0 envelope. H bits 21–24 respectively indicate confirmed saves, joins, mixed expressions and persistability with indexed save diagnostics. v1.10 requires $01FFFFFF. T78 and T79 use four little-endian bytes of explicit publication position, zero permitted only for T79. Their XIO AUX1 and AUX2 are zero and the suffix empty. Same T/U/K fence as writable T4. Feature IDs 27–30, no 31. META 4,6 counts selected dirty result positions. META 5,10 d=2 uses one-based result row and full SELECT ordinal.

[M4c](q-cio-m1.md#m4c-reload-and-sql-history) adds H bit 25 and T14 with the same marked OPEN body. Logical feature 31 covers XIO 80 with zero AUX and empty suffix, T80 with zero offset and empty body, and suffix-free META 1,10 reloadable, 1,12 result SQL and 4,10 execution SQL. Use ordinary U and writable K. Both SQL scalars allow 8193 bytes including EOL over existing Y pages. All other text limits stand.

[M5d1](q-cio-m1.md#m5d1-typed-rows) assigns H bit 34, logical feature 35 and T22 OPEN to [QHANDLER v1.15](../qhandler/README.md). AUX2 mask 8 enables typed ordinary output on query channels. CIO 7 alone delivers those bytes. Bits 6 and 7 latch together at row end. No new XIO or SIO command.

[M5c](q-cio-m1.md#m5c-streamed-local-writes) uses H bits 32–33, T20 OPEN, T68 selector, T85 start, T86 length, T21 fragments and T87 local publication. T9 abandons all windows.

[M5b](q-cio-m1.md#m5b-pinned-raw-reads) uses H bits 29–31, T19 OPEN, T81, T83, T87, Y base $400 per slot, local XIO 82 and META-backed XIO 84. Logical 35 remains reserved.

[M5a](q-cio-m1.md#m5a-sql-parameters) adds H bits 26–28 for logical features 32–34, T15 marked OPEN, T74 slot/type, T16 fragments, T17 final and T18 clear (CONTROL 4,0). RESOURCE 7,17 returns 16. Only T15 accepts SQL parameters. RELOAD retains the read's own typed copy and rejects outstanding future bindings.

M3c adds $2000 managed names, $4000 catalog and $8000 system discovery. Handler v1.8 requires $FFFF and sets $80 only in the wire flags of marked T10. See [M3c](q-cio-m1.md#m3c-managed-databases) for the endpoint, error, resource and version tables. META 8 returns logical IDs 0–12, 14–18, 20–23, 44, 45 and 47. Supported flags convey no permission.

M3b adds $0400 execution and request diagnostics, $0800 nontrapping SQL and $1000 failed OPEN. v1.7 requires $1FFF. See the [marked T10 and META layouts](q-cio-m1.md#m3b-diagnostics). CONTROL clear and d=3 remain reserved. Use category 9 on @errors.

M3a implements masks $01 named reads, $02 whole text, $04 independent slots, $08 record positioning, $10 field text, $20 temporary and persistent selection, $40 streamed lists, $80 metadata, $0100 text configuration and $0200 confirmed OPEN. [M3a](q-cio-m1.md#m3a-confirmed-direct-sql) uses T10, U+34 publication, mandatory K on writable EXECUTE and META 4,1/7. T2 remains read-only. See the [implemented profile](q-cio-m1.md#m2d-metadata-and-configuration) for selector applicability, latches and the v1.5 SQL state at 746. Only the implemented profile is fixed. The maximum slot count is 8. No typed wire capability.

H offsets 0..1 ASCII QD, 2 major, 3 minor, 4..11 one-use challenge u64, 12..19 capabilities u64, 20 max slots u8, 21 reserved, 22 max frame u16, 24..29 service version three u16, 30..31 minimum compatible minor. Reject incompatible major or no overlapping minor. START echoes challenge as session field, slot 8, generation 0, sequence 1, body minimum/maximum minor bytes and handler version three u16. Atomically rotate challenge, fence old session and publish fresh nonzero u64 session in START U with echoed challenge in first response page payload. Retain identical START replay until superseded. Validate challenge before adopting. Never let delayed START reset a successor. Generate collision-resistant random challenges and session tokens across boot, monotonic generations within session. Review entropy and single-host constraint before implementation.

Common 32-byte header for T/U/Y/K, offsets from zero.

|Offset|Width|Meaning|
|---|---|---|
|0,1,2,3|one each|major, negotiated minor, slot, logical opcode|
|4|8|session|
|12|4|channel generation, increment on each OPEN attempt including failures|
|16|4|operation sequence per generation, consecutive from 1|
|20|4|fragment or page absolute byte offset, U next expected input offset|
|24|4|logical body length, U/Y response length|
|28|2|payload bytes in frame, U 32, K 0|
|30|1|T bits 1 first, 2 last. Y bit 1 final. U state as 746. K action 1 acknowledge, 2 cancel, 3 abandon incomplete upload|
|31|1|zero except U service class|

U offsets 32 flags as 747 before local cursor adjustment, 33 effective config, 34 u16 available, 36 u32 row, 40 u32 rows, 44 u16 column, 46 u16 projected count, 48 u32 raw offset, 52 u32 raw length, 56 u32 SQLite extended code, 60 outcome, 61 selected minor, 62..63 reserved. Service classes 0 OK, 1 request, 2 SQL, 3 missing, 4 quota, 5 cancelled, 6 storage, 7 busy, 8 dirty, 9 conflict, 10 permission, 11 invalid position, 12 unsupported, 13 stale/unknown, 14 boundary, 15 EOF. Map via status table and operation context. U transport polling never acknowledges on its own.

|Logical opcode in T (decimal)|Body and response|
|---|---|
|1 START, 2 OPEN, 3 CLOSE|START above. OPEN flags byte and endpoint bytes without Q: or EOL. CLOSE empty. Empty success unless specified|
|4 EXECUTE|one complete SQL or catalog line without EOL. U reports outcome|
|5 FETCH|u32 stream token, u32 absolute offset, u16 desired count. Return immutable data slice|
|6 CONSUME|token and next absolute offset u32 each. Publish consumed position once|
|7 POSITION|u32le absolute record. In M2b all XIO 64 actions and POINT resolve to this opcode. NOTE uses the local delivered cursor, including deferred sequential publication|
|65–68 implemented|T68 stages selector bytes. T65–67 commit a u32le row plus two arguments. See the implemented profile for the temporary Y page bit and combined field framing.|
|Other proposed operations|same logical operation IDs as XIO table. Two argument bytes then suffix length u16 and suffix bytes then any specified value/list payload without framing EOL. Binary lengths retained. Decimal arguments parsed and validated by adapter. WAIT uses local U polling, CONTROL cancel uses K, CHECKCLOSE combines local and U state|

For future descriptor-based stream operations prefix response with u32 stream token, u32 logical byte length, u8 kind (1 row, 2 field, 3 raw, 4 temporary), u8 flags (1 field end, 2 row end), u16 visible ordinal. Follow with bytes. FETCH returns same descriptor plus slice. Bound each response by 4096 pages, use new FETCH for further slices. Split at field boundaries for latch precision. Service core uses typed objects and positions. Atari framing and rendering belong in adapter. Keep cursors server-side with local delivered offset authoritative until CONSUME. Flush before switching semantic operation or advancing, retain replayable page coordinates across buffer eviction. Do not send CONSUME for merely prefetched bytes. Temporary response must park complete state. For async observation cache descriptor before ACK, retain snapshot independent of reply. Render inspection from U while busy. Review extra round trips and whether to fold CONSUME into next FETCH.

Stage fragments in order under validated total quota before queueing once on LAST. T COMPLETE means fragment accepted. U identifies accepted offset or terminal response. Require exact byte equality on replay including header, retain request bytes and outcome for last operation per slot through ACK until next accepted request, plus OPEN/CLOSE tombstones until superseded. Reject gaps, modified duplicates and stale generations. K identifies original opcode and identity, bytes 20..29 zero. Actions idempotent. Cancel flag bypasses worker queue. No successor while unobserved. Identical Y retry never advances. Check U and Y identity, offset and length on every page. Reject wrap, drain and rekey before exhaustion. On lost reply poll same identity or resend identical bytes only. If bytes no longer available, server restarted or identity lost, return original transport failure and retain UNKNOWN locally. Never resubmit under fresh identity. In-memory replay only. A commit may win a reset race. No persistent replay journal.

**Approved direction.** Observe a terminal through STATUS, WAIT or successful result access before competing META. For multi-block uploads bind fragments to a single declared length, or stage bounded independent WRITECHUNK operations. SQL length is unknown until EOL. Propose separate logical 8 APPEND_INPUT (kind 1 SQL, 2 selector, 3 value as u8, u32 staging offset, then bytes) and 9 ABANDON_INPUT (empty), each individually replayable. Final EXECUTE or value command consumes staged prefix plus final bytes exactly once. Charge staging to channel and global quotas. Verify per-channel output buffering under arbitrary IOCB interleaving before fixing resident size.
