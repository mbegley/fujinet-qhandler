# Q: M1 through M2d • read-only PC profile • wire 2.0

2026-12-21. This page fixes the implemented subset of the [allocation draft](q-cio-m0-abi.md). [M0 decisions](../chat_to_chat/00013-chatgpt.md) govern future work. [Boot, BASIC example and rebuild](../examples/atari/q/README.md).

## Handler v1.1 compatibility update

The loader reports installation or failure through CIO channel 0 and restores its IOCB. The wire protocol remains 2.0. For OPEN and XIO 72 ABANDON, zero ICBLL/H means the caller provides an EOL-terminated path without an explicit count. OPEN examines at most 20 bytes (Q1: plus 16 name bytes plus $9B). ABANDON accepts only Q: or Q1: followed immediately by $9B. A nonzero count remains a hard upper bound, including EOL. Missing EOL, truncated prefixes and overlong names fail with 132. Zero-length GET/PUT semantics are unchanged. See [v1.1 results](../chat_to_chat/00015-codex.md).

## Host surface

Handler v1.5 maps IOCB n directly to transport slot n. Leave occupied IOCBs alone, including the editor on #0. Q: and Q1: are equivalent. Fold only ASCII A–Z in the logical name, then validate `[a-z][a-z0-9_]{0,15}`. The books alias requires FUJINET_CONSOLE_DB. The optional archive alias requires an additional absolute path in FUJINET_QUERY_ARCHIVE_DB. Preserve path spelling. No default, fallback, host paths in requests, implicit creation, manager or managed-name selection. A matching managed filename ignoring ASCII case blocks that alias at OPEN. Only mode 12 and flags 0–3 or 32–35. Mask 32 selects field text. Bit 0 enables sequential reads. Bit 1 forces read-only. Always read-only. Commands 3, 5, 7, 9, 11, 12, 13, POINT 37, NOTE 38, NAV 64, selectors 65–68, META 69, CONFIG 70 and SPECIAL 72 with AUX 2,0 and empty Q: or Q1: suffix. Other approved allocations remain reserved.

The complete materialized result stays on the worker. A nonempty result first selects row 1. Successful SELECT replaces it and resets the delivered position. Failed SQL retains the preceding row and offset. Explicit exhaustion gives boundary 144. Empty result gives sticky EOF 136. No SQL parameters. The tested CSV escaping and numeric formats follow the allocation draft. GET and INPUT share the byte position. ATASCII $9B submits printable SQL and terminates each returned row. Use CONTROL ABANDON to discard a partial or poisoned upload. The handler owns cursor advancement, so a replayed page never consumes anything on the peripheral.

DVSTAT reports SQL state in v1.5 and last terminal request state in earlier versions, local flags and prepared unread bytes. In this subset bits 6 and 7 latch together at row completion. Before the first GET the handler has no prepared bytes. A call to STATUS may report zero without EOF. The final-page bit is distinct from consumption. On SQL failure the old result flags remain usable. The 2.0 channel accepts a new operation after synchronous completion. No async observation contract is advertised.

## M2d metadata and configuration

Handler v1.5, read-only PC candidate for review. [Runnable BASIC examples](../examples/atari/q/README.md#inspect-a-result). XIO 69 takes category A and property B separately. Record and visible column numbers start at 1, delivered offsets at 0. No selection is index 0. The following table is exhaustive.

|A|B and returned value|Accepted suffix keys|
|---|---|---|
|1 RESULT|1 row count, 2 selected index, 3 empty, 4 ordinary EOF, 11 original column count|none|
|2 RECORD|1 selected index, 7 last byte ended a record|none|
|2 RECORD|2 sum of visible payload sizes, 3 complete rendered row size|r|
|3 COLUMN|1 visible count, 3 current index, 4 remaining including current, 12 payload bytes left, 13 last byte ended a field, 17 payload offset|none|
|3 COLUMN|2 names in visible order|s,n|
|3 COLUMN|5 original label, 6 declared type, 8 nullable|c|
|3 COLUMN|7 actual type, 9 is NULL, 10 raw size, 11 rendered payload size|r,c|
|6 CHANNEL|1 canonical database alias, 2 last SQL state as at 746, 3 busy, 4 transaction, 5 can close, 6 read only, 7 effective flags|none|

Q: or Q1: followed by zero or more comma-separated key=decimal pairs and ATASCII EOL. Each lowercase key appears at most once, with no spaces or signs. Use shortest decimal for portability. r and c default independently to the ordinary logical selection. s defaults to 1 and n defaults to 16, range 1–32. No history is tracked. Consumption and boundary properties take no selectors. Suffix scan includes the prefix and EOL within min(nonzero ICBLL/H,255), or 255 for zero. Missing EOL, invalid or inapplicable key, u32 overflow and invalid page count give 132. Invalid index gives 171. Reserved properties and unsupported modes give 146. Busy, oversized response and conflicting operations give 144. Existing transport errors apply.

Each scalar uses escaped field text and one $9B, decimal numbers and 0/1 booleans. Unknown is `\N`, distinct from literal `\\N`. Before SELECT, count and cell properties are unknown, indices, remaining and EOF are 0, explicit selectors and names list give 171. Empty SELECT has count and indices 0, EOF and empty true, labels and types by c still available. Missing current field gives unknown for cell values, offset and bytes left. Explicit retained r,c work at EOF. SQLite declarations are preserved when supplied. Nullability is unknown in this profile. Actual types are INTEGER, REAL, TEXT, BLOB or NULL. CHANNEL describes ordinary state before starting the reply. Accepted synchronous inspections have busy and transaction 0, can close and read only 1. DVSTAT clears CAN_CLOSE while actually reading a temporary reply.

Names lists give count sent, next start or 0, then that many escaped labels, each including EOL. The 8192-byte page limit includes both headers. Stop before an item that would overflow, fail if even one cannot fit. A start is an absolute visible ordinal without a token. Discard it after replacing the result or changing projection, closing, expiry or reset. A reused number still in range refers to the new order. The server cannot detect a stale in-range number.

Raw sizes count UTF-8 or BLOB bytes, decimal INTEGER and shortest round-trip REAL text before any added .0, zero for NULL. Exclude tags and length words. Rendered field sizes count every escaped byte, CSV quotes and doubled quotes, excluding the separator or EOL. Row size includes every separator and the final EOL. Offset and remaining count delivered and unread rendered payload. Empty text in field mode has zero of both even before its EOL. In CSV the handler toggles quote parity on each delivered quote, so a doubled pair cancels and only unquoted commas latch bit 6. The worker records field boundaries during rendering. No extra per-byte bus calls.

746 in v1.5 reports 0 before SQL, 2 after successful SQL or 3 after failed SQL, independently of subsequent navigation, META and CONFIG. STATUS still checks U and returns native success for a valid channel reporting SQL failure. U byte 30 retains last request semantics for synchronization and older handlers. META/CONFIG U+56 retains the SQL code. No general diagnostics endpoint. 747 bits 6 and 7 are **last consumed boundary** latches. They survive inspection and cache eviction, clear on another delivered byte unless it also ends a field, and reset on new ordinary publication. Current field becomes the next field immediately. Explicit exhaustion and sticky EOF have column 0 and remaining 0. Sequential intermediate completion already selects column 1 of the following row. NOTE sees that same index. Counts at 748/749 are cached bytes only. Copy DVSTAT and native transfer counts before a later STATUS, which clears ICBLL/H like CLOSE.

Observed through XL CIOV with three fields `abc`, empty text, NULL and a second row. STATUS values sampled before querying metadata. Each META may evict the ordinary page.

|State|746|747|Cached|Logical row, column, fields left|
|---|---:|---:|---:|---|
|Before SQL|0|16|0|0,0,0|
|Empty SELECT|2|22|0|0,0,0|
|Fresh selection|2|20|0|1,1,3|
|abc delivered, EOL pending|2|21|5|1,1,3|
|First EOL|2|85|4|1,2,2|
|Explicit exhaustion|2|213|0|1,0,0|
|Sequential next row pending|2|213|0|2,1,3|
|Final EOF|2|215|0|2,0,0|
|Names reply after both headers, LongName pending|2|69|9|ordinary row parked at byte 225|
|Preview at EOF, then restored|2|4 then 215|0|ordinary EOF restored|

XIO 70 with A=1,B=0 reads the effective flags as one temporary scalar. A=2 sets B, accepting only 0–3 or 32–35. No suffix. Bit 1 is forced. Identical effective flags preserve delivery. A changed mode between calls renders the selected logical row before replacing its publication, even after partial delivery or explicit exhaustion. It keeps the snapshot and projection. At sticky EOF, before SELECT or on an empty result it only changes configuration. POINT or NAV can reselect a retained row. A failed change leaves the previous settings and data usable. Pending input, poison, a selector upload, another response or an uncertain channel blocks inspection and reconfiguration. A subsequent successful SQL resets projection and keeps the mode.

### M2d wire bodies

T69 and T70 use offset zero. After the standard header, bytes 32,33 are A,B, 34–35 the logical row u16le (4096 row limit), 36–37 absolute delivered bytes u16le (page offset plus skip), 38 flags masked with $C2. The rest is selector text without prefix or EOL. The handler compacts leading decimal zeroes so valid selectors fit 217 bytes. At a sequential boundary the offset describes the completed publication. Validate against its size and the next logical index, then measure from byte zero on the new row without POSITION. A sticky EOF still references the final row. No stage upload or new identity domain.

META and GET use temporary Y with matching opcode and sequence. A changed SET that publishes uses ordinary Y with opcode 70. A no-op leaves the ordinary stream identity alone. U position still describes the last publication. The handler parks identity, offset, remaining bytes, latches and page state. The ordinary index, quote parity and SQL state stay in place. Final temporary EOL restores locally. ABANDON restores early. A longer native block stops short with 144. A second special response also gives 144. No implicit SQL replay. A stale response invalidates the affected slot until a new session.

## M2c field and projection semantics

The SQL snapshot keeps original names and types. Each field is the existing escaped value plus $9B. Commas and double quotes pass literally. Empty text emits only EOL, empty binary emits `\B`, NULL emits `\N`. No CSV quoting or type marker. All visible fields of one row share a single stream, so a page may contain several complete fields or part of a field. The handler recognizes only delivered EOL bytes. v1.5 tracks quote parity in CSV mode.

Ordinary intermediate EOL latches 747 bit 6 until the next byte, leaving NOTE unchanged. The final EOL latches both 6 and 7 and follows M2b. Native GET may span ordinary fields and sequential rows. A 137 record truncation drains one field in this mode. The 748/749 count includes all cached unread bytes in this stream, possibly across fields. There is no live column introspection yet.

|XIO|AUX1, AUX2|Q: suffix|
|---|---|---|
|65 FIELD|Visible one-based ordinal low, high|Empty|
|66 FIELDNAME|0 preview or 1 persistent, 0|One label|
|67 FIELDS|0 preview, 1 persistent or 2 reset, 0|Ordered list, empty on reset|
|68 SELECT_LIST|1 preview or 2 persistent, 0|Empty. Next output through EOL supplies the list|
|72 CONTROL|2, 0|Empty. Discard pending input or restore a preview|

Use Q: or Q1: with EOL inside min(positive count,255) or 255 for count zero. Bare names use ASCII letters or underscore followed by letters, digits or underscores. Double-quoted labels support doubled quotes, doubled backslash, LF/CR/TAB and hex byte escapes as in value text. Use escapes for UTF-8 high bytes. Reject NUL. Compare complete decoded names with sqlite3_stricmp against the full result, folding only ASCII even when quoted. No exact-case preference. A list also accepts #decimal full-result ordinals. No spaces outside quotes. A persistent projection is an ordered vector of original column identities, never a chain of projections. Reject syntax with 132, missing or ambiguous with 170, duplicate resolved identities with 144 and invalid ordinals or absent rows with 171. Target 3 remains reserved (146).

One temporary response per channel. Preview individual fields in either OPEN format from the local logical index even at explicit boundary, pending sequential selection or retained EOF. Park ordinary stream identity, page, skip, remaining bytes and latches. Keep the same record and count. NOTE and STATUS inspect without consuming. Bit 4 clears during preview or upload. Intermediate preview EOL sets bit 6. Final EOL restores ordinary latches immediately, without SIO, even at EOF. A block GET with remaining bytes then stops with 144 and actual count. A new CIO request resumes ordinary bytes, potentially by refetching the evicted page. BASIC can issue separate calls for excess variables. Conflicting operations give 144. CLOSE releases both streams. ABANDON restores an unfinished preview. A successful persistent change, including reset, restarts the logical row in its OPEN format. Navigation retains projection. A successful query resets it. Failed selection preserves it.

## M2b whole-row delivery contract

Record numbers are one-based. No result has no selection or EOF. An empty result has index zero and sticky EOF. NOTE uses the handler’s selection without polling. POINT/NOTE use real indexed IOCB AUX3–5 as low byte, next seven bits and high eight bits (R + 32768 × B). Reject POINT with AUX4 bit 7 set. NOTE above $7FFFFF returns 171 without changing the three bytes. Decimal absolute NAV reaches $FFFFFF. The actual snapshot is capped at 4096 rows.

XIO 64 takes AUX1 1 FIRST, 2 LAST, 3 NEXT, 4 PREVIOUS, 5 CURRENT, 6 ABSOLUTE. AUX2 must be zero. Use Q: or Q1: with only ASCII digits for absolute, empty suffix otherwise. Require EOL inside min(positive count,255), or scan at most 255 bytes for count zero. Syntax and unknown commands give 132, recognized unavailable commands 146, incomplete input 144. Missing selection, zero, overflow and out-of-result targets give 171. Navigation never wraps. Rejection preserves delivered bytes and EOF. A successful POSITION or SELECT resets old latches, page and byte state. CURRENT rereads the last record at sequential EOF. PREVIOUS there selects its predecessor if one exists.

Explicit mode stops at the consumed boundary until repositioned. Sequential EOL delivery increments the local selection or sets EOF while retaining the final index. No SIO occurs on that return path. At an intermediate boundary U still describes the preceding publication. The handler holds the new index with no remaining bytes and the consumed latch set. The next read issues absolute POSITION then fetches Y. An explicit move during this interval resolves from the new index. A failed operation leaves that pending position available. An uncertain T/U invalidates only that slot after the identical retry. No new relative request is inferred. Y checks slot, session, generation, publishing opcode/sequence, offset, total, size, final flag and final EOL. Replaying Y never moves the cursor.

DVSTAT 746 is the last SQL state in v1.5, 747 flags, 748–749 cached unread bytes. Bit 0 marks a final prepared chunk, bit 1 EOF, bit 2 a result, bit 4 safe close. Bit 6 latches on field framing and bit 7 on row EOL, surviving NOTE, STATUS and eviction until successful new publication, including lazy selection on the next read. For clean sequential reads expect 213 at a nonfinal boundary and 215 at final EOF. Both have zero cached bytes. A failed SQL replacement retains old flags. Local validation errors need not change service status.

Native block GET spans rows in sequential mode. XL Rev 2 returned the delivered prefix and count with 144 at explicit boundary or 136 at final EOF. GET of the last payload byte leaves EOL for INPUT. A short CIO record read gave 137, filled the final buffer byte with EOL and drained through the actual EOL. Rev C TRAP observed 137 for a 300-byte value with DIM 255 and NOTE already at row 2.

## Channel switching and recovery

One shared frame holds either a partial SQL fragment or a fetched page. Before changing IOCBs, stage valid pending bytes under the previous slot with APPEND. Even STATUS on a different IOCB can do this. Only EOL executes SQL. If staging fails the original channel is poisoned or invalid. No pending prefix becomes an executable suffix. CONTROL ABANDON clears recoverable input errors only on that channel. An unresolved transport failure can require reset. Direct BASIC PRINT selects by X because the last CIO scratch IOCB may differ.

On eviction retain the successful sequence, page, absolute page offset, delivered count within page, remaining length and latches. Refetch Y on demand and skip only delivered bytes. STATUS never advances the stream. CLOSE only releases its slot. An expired channel can be closed locally and reopened with the next generation. Trap a possible 144 on CLOSE. After a server restart or lost session, reset with the service available. START invalidates every Q slot. No background reconnect, automatic replay across reset or implicit save.

## Fixed wire exchanges

Atari SIO $79 unit 1, little-endian. No changes to v0/v1. Discovery H reads 32 bytes, AUX zero. Bytes 0..1 QD, 2..3 major/minor 2,0, 4..11 challenge, 12..19 capabilities $01FF (table below), 20 eight slots, 21 zero, 22..23 max frame 256, 24..29 service 1.0.0 as u16 triples, 30..31 minimum minor 0. v1.1 accepts the original $03 subset and always uses slot zero. v1.2 requires $07 and eight slots. v1.3 requires $0F and eight slots before START. v1.4 requires $7F and eight slots before START. v1.5 requires $01FF and eight slots before START. No support inferred from version alone.

|H mask|Feature|First handler|
|---|---|---|
|$01|Named read-only SQL|v1.1|
|$02|Whole CSV row|v1.1|
|$04|Independent slots|v1.2|
|$08|Absolute snapshot positioning, sequential OPEN flag|v1.3|
|$10|Field text OPEN|v1.4|
|$20|Temporary and persistent selection|v1.4|
|$40|Streamed selector lists|v1.4|
|$80|Read-only META subset|v1.5|
|$0100|Text CONFIG|v1.5|

T writes one complete operation per frame, AUX = DBYT = 32..256. Common header offsets follow.

|Offset|Bytes|Field|
|---|---:|---|
|0|4|major, minor, slot, logical operation|
|4|8|opaque session or START challenge|
|12|4|generation, increments on every OPEN attempt reaching service|
|16|4|sequence, starts at 1 per generation|
|20|4|staged SQL or selector byte offset or zero|
|24|4|payload length of this operation|
|28|2|same length|
|30|2|flags 3 and zero error|

* START 1 uses control slot 8, generation 0, sequence 1 and eight payload bytes (minimum/maximum minor then three u16 handler version components). U with AUX 8 returns the new session and echoes the challenge at 48. This replaces the draft START response page. Replay of the last identical START returns its original outcome. A fresh challenge rotates the session and clears old ownership. Host reset defers this exchange until safe OPEN. No authentication.
* OPEN 2 carries one flags byte and the ASCII logical name. CLOSE 3 and ABANDON_INPUT 9 have no body. APPEND_INPUT 8 and EXECUTE 4 carry SQL bytes without EOL. Kind is implicitly SQL. Each append is its own ordered operation with absolute offset. EXECUTE consumes prior staging and final bytes once. Only the host knows about an unflushed short line. The handler uses the low 16 bits for generation and sequence and fails closed before local wrap.
* POSITION 7 carries exactly one u32le record, header offset zero. No suffix, relative action, EOL or descriptor on the wire. The Atari adapter resolves all moves to absolute targets, including sequential advancement. The worker checks range and reads the typed row by stored offset. It renders into a bounded candidate before swapping publication. A range error returns service class 11. Failed selection retains the prior successful stream and snapshot. Versions remain wire 2.0 and service 1.0.0. Legacy clients send no POSITION.
* T68 is selector-only APPEND, 1–224 printable bytes per handler transfer at the current staged offset. An inline nonempty suffix uses the same path. Never mix with SQL APPEND 8 or EXECUTE 4. XIO 68 initially arms local state only. Its final EOL flushes and commits as T67 with target minus one. XIO 65–67 commit as T65–67. The body is the logical record u32le followed by AUX1 and AUX2, offset zero. No EOL or identifier text in the commit. Empty suffixes omit staging. Validate and render before swapping. A completed rejected list is discarded. Invalid bytes or overflow during collection poison input until ABANDON or CLOSE. Uncertain transport invalidates its slot.
* U reads a 64-byte status with AUX slot. Header identity as above. Byte 30 is 1 busy, 2 success, 3 failed. Ignore other body fields while busy. At terminal, offsets 20/24/28 contain staged length, published row length including EOL and 32. Byte 31 uses draft service classes. Offsets 32 flags, 33 effective flags (mask 2 always set, mask 1 sequential, mask 32 field text), 34..35 reserved zero, 36/40 u32 position/count, 44/46 u16 column/count, 48..55 START echo or zero, 56 SQLite code u32, 60 outcome, 61 minor, 62 u16 effective idle minutes. For a selection, U reports publication position, full row count, starting column 1 and visible column count. These are publication values, not byte-delivery progress. Inspect does not consume data.
* Y reads 256 bytes, AUX = slot × 4096 + zero-based page + 2048 for temporary output only. Header identifies the **successful EXECUTE, POSITION, selector, META or CONFIG operation that published this row**, even after a later failure. Offset 20 absolute byte offset, 24 total row bytes, 28 actual payload length, 30 final flag. Up to 224 bytes from byte 32, zero padded. No descriptor prefix or FETCH/CONSUME through M2d. The row is immutable until replacement, expiry, CLOSE or START. Preserve the successful identity independently from U. The host retries the same SIO transfer once on transport failure except BREAK.
* K accepts a 32-byte confirmation for the last completed request with matching first 20 bytes, 20..29 zero, 30 action 1, 31 zero. Optional for synchronous requests. No cancellation or asynchronous capabilities. Last exact T bytes and terminal outcome persist until superseded. Reject stale identities and modified duplicates. No claim of write safety or durable replay. Fence mutations before M3.

## Typed storage and budgets

The worker owns independent read-only connections. One operation per slot can be pending. Process slots in round-robin order, servicing SQL Manager and v0 between operations. A full v0 output queue also services pending clients. A queued START blocks access to obsolete state and suppresses publication of an old completion. An individual expiry releases just its own connection, staging and snapshot.

ResultSnapshot stores projected column order, label, declared type and available database, table and origin names, even for zero rows. Each value uses the internal SQL Manager tag and u16 byte count. N is NULL, I is exact signed decimal, F is finite binary64 round-trip decimal, T is UTF-8 bytes and B is literal blob bytes. The type is per cell. This storage has no typed host API. Validate each rendered CSV row on the worker using bounded scratch space. Keep one published CSV row per slot for replay. Flush the candidate files before swapping. No SQLite cursor or CSV reparse is needed to recover a value.

SQL 4096 printable bytes, 16 columns, 4096 bytes per value, 8192 encoded bytes per row including EOL, 4096 rows and 1 MiB per candidate. All Q slots including old snapshots and replacement share 2 MiB. The combined limit with SQL Manager is 6 MiB. Count typed row payload, three bytes per cell, two bytes per row, native long index entries and metadata (column objects plus string lengths, capped at 16 KiB per snapshot). The legacy 4 MiB ceiling is unchanged. No upfront partition allocation. The spool includes native file offsets and row lengths. It excludes SQLite caches, temporary query structures and heap. Separate per-slot limits include 4096 staged SQL or selector bytes, 256 request replay bytes, 8192 ordinary and 8192 temporary published bytes. Allow additional space for status, START replay, candidate rendering, container capacity, file buffering and connections. The PC service uses a 100 ms SQLite busy timeout, cooperative two-second progress budget and VM step cap. A blocked OS call can outlast these. Expiry defaults to 60 minutes clean or 5 minutes with server staging. Positive u16 minute overrides via FUJINET_QUERY_IDLE_MINUTES and FUJINET_QUERY_UPLOAD_MINUTES. Upload applies the shorter limit. Terminal U reports effective minutes. Expired state class 13 invalidates only that generation.

## Handler v1.4.1 compatibility update

CLOSE and STATUS return zero ICBLL/H for the addressed Q IOCB. Both use no data buffer. STATUS still returns DVSTAT. Save native transfer counts before either call. GET/PUT/INPUT and positive OPEN/XIO length bounds are unchanged. Altirra BASIC can retain a short positive count across commands, so issue STATUS before XIO when the previous record was shorter than the argument. No change to wire 2.0 or the service. The linked image is 3967 bytes, the transient loader with payload 5689 bytes and the XEX 5701 bytes. The 4096-byte reservation is unchanged.

## M2d measurements

v1.5 links 4,287 bytes (3,479 code and vectors plus 808 data). It reuses two previously spare bytes for SQL state and quote parity in each 16-byte parking area, alongside the existing 32-byte context per IOCB. One shared frame. DOS 2.5 MEMLO 7,276 rounds to 7,424. Seventeen pages bring it to 11,776, costing 4,500 including alignment. FRE(0) after DOS/B and warm start was 27,909 in both tested profiles. XEX 6,155 bytes, staging image 6,143 including payload and 678 fixups. Observed stack deltas were 14 installer and 18 native CIO bytes, excluding SIOV internals and interrupts. See [M2d review](../chat_to_chat/00024-codex.md) for timings and regression scope.

The PC worker uses a transient 16-entry geometry array (512 bytes on x86-64), a typed row and a bounded rendering or a label and page during pagination. No second snapshot or resident geometry per slot. Each ordinary and temporary publication remains limited to 8,192 bytes, up to 128 KiB payload across eight slots, excluding vector capacity, transient candidates, SQLite and the spool. A mode switch validates the selected row. A later row can still exceed the CSV cap due to quoting. Change to fields or navigate to a different row. Raw size, tags, explicit labels and exhausted indices remain available independently of CSV expansion.

## M2c measurements

v1.4 linked 3943 bytes (3135 code/vectors, 808 data). Eight 32-byte contexts plus 16 bytes each for parked state and input domain. One shared 256-byte frame. Reservation 4096 plus 148 alignment = 4244 effective, up 768. Observed FRE(0) 28165 with X allocated. Transient image 5657 bytes including 607 fixups. XEX 5669. See [M2c evidence](../chat_to_chat/00022-codex.md).

## M2b measurements

v1.3 linked 3219 bytes (2543 code/vector, 676 data). The 32-byte context stride is unchanged. It now carries a three-byte selection, three-byte count and stream opcode. The transient cursor lives outside the table. Reservation 3328 plus 148 alignment = 3476 effective, up 768 from v1.2. Transient loader including payload and 482 relocations 4683 bytes, XEX 4695. After DOS/B and warm start via X=USR(58484), FRE(0) 28933 with X allocated on both tested profiles. See [M2b evidence](../chat_to_chat/00019-codex.md).

## M2a measurements

The v1.2 linked image uses 2519 bytes (1857 code and vectors, 662 data). The latter includes eight 32-byte contexts, one 256-byte frame, one 64-byte reply and 86 other bytes. The ten-page reservation costs 2708 bytes including 148 alignment, 256 more than v1.1. The transient load at $6000 uses 3695 bytes including payload and relocation data. XEX size is 3707 bytes. Observed py65 stack deltas were 14 installer and 18 native CIO excluding SIOV. DOS 2.5 after DOS/B and WARMSV via X=USR(58484) showed FRE(0) 29701 with X allocated. See [M2a evidence](../chat_to_chat/00017-codex.md).

## Historical v1.1 baseline

Tested with DOS 2.5, 64 KiB XL, Rev C, XL OS Rev 2, Altirra 4.40, local D1 and isolated NetSIO. MEMLO rose from 7276 to 9728. FRE(0) at fresh BASIC fell from 32418 to 29966. Cost 2452 bytes = 148 alignment + 2304 reservation. The v1.1 linked image is 2068 bytes including 1665 code/vector bytes and 403 static bytes (256 shared frame, 64 status and 83 other bytes). Transient loader plus payload 3162 bytes at $6000, XEX 3174. The nine-page reservation is unchanged. py65 installer stack delta 14 bytes. Native CIO block test delta 16, excluding ROM SIOV and interrupts. No whole-machine worst-case stack claim.

One Altirra run used three boot calls H/T/U then eight calls T/U, T/U, U, Y, T/U for OPEN, split PRINT, STATUS, INPUT and CLOSE. About 0.82 seconds between first and last application command arrivals and 0.10 seconds from EXECUTE transfer to inspect. Timing varies with host scheduling. One earlier development run showed a two-second CLOSE delay. No throughput guarantee.

A disk with MEM.SAV preserved the handler across DOS and B (cartridge return). Without it the tested DOS round trip broke OPEN. Warm start via OS WARMSV chained DOSINI and caused a new handshake before reading again. Cold boot reinstalls. No live-program loading, arbitrary loader support, 16 KiB staging, physical SIO, ESP32, or other DOS profiles claimed.
