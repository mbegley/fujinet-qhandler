# Q: M1 through M2b • read-only PC profile • wire 2.0

2026-12-20. This page fixes the implemented subset of the [allocation draft](q-cio-m0-abi.md). [M0 decisions](../chat_to_chat/00013-chatgpt.md) govern future work. [Boot, BASIC example and rebuild](../examples/atari/q/README.md).

## Handler v1.1 compatibility update

The loader reports installation or failure through CIO channel 0 and restores its IOCB. The wire protocol remains 2.0. For OPEN and XIO 72 ABANDON, zero ICBLL/H means the caller provides an EOL-terminated path without an explicit count. OPEN examines at most 20 bytes (Q1: plus 16 name bytes plus $9B). ABANDON accepts only Q: or Q1: followed immediately by $9B. A nonzero count remains a hard upper bound, including EOL. Missing EOL, truncated prefixes and overlong names fail with 132. Zero-length GET/PUT semantics are unchanged. See [v1.1 results](../chat_to_chat/00015-codex.md).

## Host surface

Handler v1.3 maps IOCB n directly to transport slot n. Leave occupied IOCBs alone, including the editor on #0. Q: and Q1: are equivalent. Fold only ASCII A–Z in the logical name, then validate `[a-z][a-z0-9_]{0,15}`. The books alias requires FUJINET_CONSOLE_DB. The optional archive alias requires an additional absolute path in FUJINET_QUERY_ARCHIVE_DB. Preserve path spelling. No default, fallback, host paths in requests, implicit creation, manager or managed-name selection. A matching managed filename ignoring ASCII case blocks that alias at OPEN. Only mode 12 and flags 0–3. Bit 0 enables sequential reads. Bit 1 forces read-only. Always read-only. Commands 3, 5, 7, 9, 11, 12, 13, POINT 37, NOTE 38, NAV 64 and SPECIAL 72 with AUX 2,0 and empty Q: or Q1: suffix. Other approved allocations remain reserved.

The complete materialized result stays on the worker. A nonempty result first selects row 1. Successful SELECT replaces it and resets the delivered position. Failed SQL retains the preceding row and offset. Explicit exhaustion gives boundary 144. Empty result gives sticky EOF 136. No SQL parameters. The tested CSV escaping and numeric formats follow the allocation draft. GET and INPUT share the byte position. ATASCII $9B submits printable SQL and terminates each returned row. Use CONTROL ABANDON to discard a partial or poisoned upload. The handler owns cursor advancement, so a replayed page never consumes anything on the peripheral.

DVSTAT reports last terminal state, local flags and prepared unread bytes. In this subset bits 6 and 7 latch together at row completion. Before the first GET the handler has no prepared bytes. A call to STATUS may report zero without EOF. The final-page bit is distinct from consumption. On SQL failure the old result flags remain usable. The 2.0 channel accepts a new operation after synchronous completion. No async observation contract is advertised.

## M2b delivery contract

Record numbers are one-based. No result has no selection or EOF. An empty result has index zero and sticky EOF. NOTE uses the handler’s selection without polling. POINT/NOTE use real indexed IOCB AUX3–5 as low byte, next seven bits and high eight bits (R + 32768 × B). Reject POINT with AUX4 bit 7 set. NOTE above $7FFFFF returns 171 without changing the three bytes. Decimal absolute NAV reaches $FFFFFF. The actual snapshot is capped at 4096 rows.

XIO 64 takes AUX1 1 FIRST, 2 LAST, 3 NEXT, 4 PREVIOUS, 5 CURRENT, 6 ABSOLUTE. AUX2 must be zero. Use Q: or Q1: with only ASCII digits for absolute, empty suffix otherwise. Require EOL inside min(positive count,255), or scan at most 255 bytes for count zero. Syntax and unknown commands give 132, recognized unavailable commands 146, incomplete input 144. Missing selection, zero, overflow and out-of-result targets give 171. Navigation never wraps. Rejection preserves delivered bytes and EOF. A successful POSITION or SELECT resets old latches, page and byte state. CURRENT rereads the last record at sequential EOF. PREVIOUS there selects its predecessor if one exists.

Explicit mode stops at the consumed boundary until repositioned. Sequential EOL delivery increments the local selection or sets EOF while retaining the final index. No SIO occurs on that return path. At an intermediate boundary U still describes the preceding publication. The handler holds the new index with no remaining bytes and the consumed latch set. The next read issues absolute POSITION then fetches Y. An explicit move during this interval resolves from the new index. A failed operation leaves that pending position available. An uncertain T/U invalidates only that slot after the identical retry. No new relative request is inferred. Y checks slot, session, generation, publishing opcode/sequence, offset, total, size, final flag and final EOL. Replaying Y never moves the cursor.

DVSTAT 746 is the last service state, 747 flags, 748–749 cached unread bytes. Bit 0 marks a final prepared chunk, bit 1 EOF, bit 2 a result, bit 4 safe close. Bits 6 and 7 latch on EOL, surviving NOTE, STATUS and eviction until successful new publication, including lazy selection on the next read. For clean sequential reads expect 213 at a nonfinal boundary and 215 at final EOF. Both have zero cached bytes. A failed SQL replacement retains old flags. Local validation errors need not change service status.

Native block GET spans rows in sequential mode. XL Rev 2 returned the delivered prefix and count with 144 at explicit boundary or 136 at final EOF. GET of the last payload byte leaves EOL for INPUT. A short CIO record read gave 137, filled the final buffer byte with EOL and drained through the actual EOL. Rev C TRAP observed 137 for a 300-byte value with DIM 255 and NOTE already at row 2.

## Channel switching and recovery

One shared frame holds either a partial SQL fragment or a fetched page. Before changing IOCBs, stage valid pending bytes under the previous slot with APPEND. Even STATUS on a different IOCB can do this. Only EOL executes SQL. If staging fails the original channel is poisoned or invalid. No pending prefix becomes an executable suffix. CONTROL ABANDON clears recoverable input errors only on that channel. An unresolved transport failure can require reset. Direct BASIC PRINT selects by X because the last CIO scratch IOCB may differ.

On eviction retain the successful sequence, page, absolute page offset, delivered count within page, remaining length and latches. Refetch Y on demand and skip only delivered bytes. STATUS never advances the stream. CLOSE only releases its slot. An expired channel can be closed locally and reopened with the next generation. Trap a possible 144 on CLOSE. After a server restart or lost session, reset with the service available. START invalidates every Q slot. No background reconnect, automatic replay across reset or implicit save.

## Fixed wire exchanges

Atari SIO $79 unit 1, little-endian. No changes to v0/v1. Discovery H reads 32 bytes, AUX zero. Bytes 0..1 QD, 2..3 major/minor 2,0, 4..11 challenge, 12..19 capabilities $0F (table below), 20 eight slots, 21 zero, 22..23 max frame 256, 24..29 service 1.0.0 as u16 triples, 30..31 minimum minor 0. v1.1 accepts the original $03 subset and always uses slot zero. v1.2 requires $07 and eight slots. v1.3 requires $0F and eight slots before START. Both reject insufficient services explicitly.

|H mask|Feature|First handler|
|---|---|---|
|$01|Named read-only SQL|v1.1|
|$02|Whole CSV row|v1.1|
|$04|Independent slots|v1.2|
|$08|Absolute snapshot positioning, sequential OPEN flag|v1.3|

T writes one complete operation per frame, AUX = DBYT = 32..256. Common header offsets follow.

|Offset|Bytes|Field|
|---|---:|---|
|0|4|major, minor, slot, logical operation|
|4|8|opaque session or START challenge|
|12|4|generation, increments on every OPEN attempt reaching service|
|16|4|sequence, starts at 1 per generation|
|20|4|staged SQL byte offset or zero|
|24|4|payload length of this operation|
|28|2|same length|
|30|2|flags 3 and zero error|

* START 1 uses control slot 8, generation 0, sequence 1 and eight payload bytes (minimum/maximum minor then three u16 handler version components). U with AUX 8 returns the new session and echoes the challenge at 48. This replaces the draft START response page. Replay of the last identical START returns its original outcome. A fresh challenge rotates the session and clears old ownership. Host reset defers this exchange until safe OPEN. No authentication.
* OPEN 2 carries one flags byte and the ASCII logical name. CLOSE 3 and ABANDON_INPUT 9 have no body. APPEND_INPUT 8 and EXECUTE 4 carry SQL bytes without EOL. Kind is implicitly SQL. Each append is its own ordered operation with absolute offset. EXECUTE consumes prior staging and final bytes once. Only the host knows about an unflushed short line. The handler uses the low 16 bits for generation and sequence and fails closed before local wrap.
* POSITION 7 carries exactly one u32le record, header offset zero. No suffix, relative action, EOL or descriptor on the wire. The Atari adapter resolves all moves to absolute targets, including sequential advancement. The worker checks range and reads the typed row by stored offset. It renders into a bounded candidate before swapping publication. A range error returns service class 11. Failed selection retains the prior successful stream and snapshot. Versions remain wire 2.0 and service 1.0.0. Legacy clients send no POSITION.
* U reads a 64-byte status with AUX slot. Header identity as above. Byte 30 is 1 busy, 2 success, 3 failed. Ignore other body fields while busy. At terminal, offsets 20/24/28 contain staged length, published row length including EOL and 32. Byte 31 uses draft service classes. Offsets 32 flags, 33 effective flags (mask 2 always set, mask 1 sequential), 34..35 reserved zero, 36/40 u32 position/count, 44/46 u16 column/count, 48..55 START echo or zero, 56 SQLite code u32, 60 outcome, 61 minor, 62 u16 effective idle minutes. Inspect does not consume data.
* Y reads 256 bytes, AUX = slot × 4096 + zero-based page. Header identifies the **successful EXECUTE or POSITION that published this row**, even after a later failure. Offset 20 absolute byte offset, 24 total row bytes, 28 actual payload length, 30 final flag. Up to 224 bytes from byte 32, zero padded. No descriptor prefix or FETCH/CONSUME through M2b. The row is immutable until replacement, expiry, CLOSE or START. Preserve the successful identity independently from U. The host retries the same SIO transfer once on transport failure except BREAK.
* K accepts a 32-byte confirmation for the last completed request with matching first 20 bytes, 20..29 zero, 30 action 1, 31 zero. Optional for synchronous requests. No cancellation or asynchronous capabilities. Last exact T bytes and terminal outcome persist until superseded. Reject stale identities and modified duplicates. No claim of write safety or durable replay. Fence mutations before M3.

## Typed storage and budgets

The worker owns independent read-only connections. One operation per slot can be pending. Process slots in round-robin order, servicing SQL Manager and v0 between operations. A full v0 output queue also services pending clients. A queued START blocks access to obsolete state and suppresses publication of an old completion. An individual expiry releases just its own connection, staging and snapshot.

ResultSnapshot stores projected column order, label, declared type and available database, table and origin names, even for zero rows. Each value uses the internal SQL Manager tag and u16 byte count. N is NULL, I is exact signed decimal, F is finite binary64 round-trip decimal, T is UTF-8 bytes and B is literal blob bytes. The type is per cell. This storage has no typed host API. Validate each rendered CSV row on the worker using bounded scratch space. Keep one published CSV row per slot for replay. Flush the candidate files before swapping. No SQLite cursor or CSV reparse is needed to recover a value.

SQL 4096 printable bytes, 16 columns, 4096 bytes per value, 8192 encoded bytes per row including EOL, 4096 rows and 1 MiB per candidate. All Q slots including old snapshots and replacement share 2 MiB. The combined limit with SQL Manager is 6 MiB. Count typed row payload, three bytes per cell, two bytes per row, native long index entries and metadata (column objects plus string lengths, capped at 16 KiB per snapshot). The legacy 4 MiB ceiling is unchanged. No upfront partition allocation. The spool includes native file offsets and row lengths. It excludes SQLite caches, temporary query structures and heap. Separate per-slot limits include 4096 staged SQL bytes, 256 request replay bytes and 8192 published CSV bytes. Allow additional space for status, START replay, candidate rendering, container capacity, file buffering and connections. The PC service uses a 100 ms SQLite busy timeout, cooperative two-second progress budget and VM step cap. A blocked OS call can outlast these. Expiry defaults to 60 minutes clean or 5 minutes with server staging. Positive u16 minute overrides via FUJINET_QUERY_IDLE_MINUTES and FUJINET_QUERY_UPLOAD_MINUTES. Upload applies the shorter limit. Terminal U reports effective minutes. Expired state class 13 invalidates only that generation.

## M2b measurements

v1.3 linked 3219 bytes (2543 code/vector, 676 data). The 32-byte context stride is unchanged. It now carries a three-byte selection, three-byte count and stream opcode. The transient cursor lives outside the table. Reservation 3328 plus 148 alignment = 3476 effective, up 768 from v1.2. Transient loader including payload and 482 relocations 4683 bytes, XEX 4695. After DOS/B and warm start via X=USR(58484), FRE(0) 28933 with X allocated on both tested profiles. See [M2b evidence](../chat_to_chat/00019-codex.md).

## M2a measurements

The v1.2 linked image uses 2519 bytes (1857 code and vectors, 662 data). The latter includes eight 32-byte contexts, one 256-byte frame, one 64-byte reply and 86 other bytes. The ten-page reservation costs 2708 bytes including 148 alignment, 256 more than v1.1. The transient load at $6000 uses 3695 bytes including payload and relocation data. XEX size is 3707 bytes. Observed py65 stack deltas were 14 installer and 18 native CIO excluding SIOV. DOS 2.5 after DOS/B and WARMSV via X=USR(58484) showed FRE(0) 29701 with X allocated. See [M2a evidence](../chat_to_chat/00017-codex.md).

## Historical v1.1 baseline

Tested with DOS 2.5, 64 KiB XL, Rev C, XL OS Rev 2, Altirra 4.40, local D1 and isolated NetSIO. MEMLO rose from 7276 to 9728. FRE(0) at fresh BASIC fell from 32418 to 29966. Cost 2452 bytes = 148 alignment + 2304 reservation. The v1.1 linked image is 2068 bytes including 1665 code/vector bytes and 403 static bytes (256 shared frame, 64 status and 83 other bytes). Transient loader plus payload 3162 bytes at $6000, XEX 3174. The nine-page reservation is unchanged. py65 installer stack delta 14 bytes. Native CIO block test delta 16, excluding ROM SIOV and interrupts. No whole-machine worst-case stack claim.

One Altirra run used three boot calls H/T/U then eight calls T/U, T/U, U, Y, T/U for OPEN, split PRINT, STATUS, INPUT and CLOSE. About 0.82 seconds between first and last application command arrivals and 0.10 seconds from EXECUTE transfer to inspect. Timing varies with host scheduling. One earlier development run showed a two-second CLOSE delay. No throughput guarantee.

A disk with MEM.SAV preserved the handler across DOS and B (cartridge return). Without it the tested DOS round trip broke OPEN. Warm start via OS WARMSV chained DOSINI and caused a new handshake before reading again. Cold boot reinstalls. No live-program loading, arbitrary loader support, 16 KiB staging, physical SIO, ESP32, or other DOS profiles claimed.
