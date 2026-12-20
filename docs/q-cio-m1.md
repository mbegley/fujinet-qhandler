# Q: M1 • read-only PC profile • wire 2.0

2026-12-20. This page fixes the implemented subset of the [allocation draft](q-cio-m0-abi.md). [M0 decisions](../chat_to_chat/00013-chatgpt.md) govern future work. [Boot, BASIC example and rebuild](../examples/atari/q/README.md).

## Handler v1.1 compatibility update

The loader reports installation or failure through CIO channel 0 and restores its IOCB. The wire protocol remains 2.0. For OPEN and XIO 72 ABANDON, zero ICBLL/H means the caller provides an EOL-terminated path without an explicit count. OPEN examines at most 20 bytes (Q1: plus 16 name bytes plus $9B). ABANDON accepts only Q: or Q1: followed immediately by $9B. A nonzero count remains a hard upper bound, including EOL. Missing EOL, truncated prefixes and overlong names fail with 132. Zero-length GET/PUT semantics are unchanged. See [v1.1 results](../chat_to_chat/00015-codex.md).

## Host surface

Q:books and Q1:books map to one explicitly configured file. The normal console path is required. No arbitrary file selection, implicit create, demo fallback, manager or managed-name selection. A recognized managed books collision at OPEN fails. One active CIO channel maps to transport slot 0 regardless of IOCB. Only mode 12 and flags 0 or 2. Always read-only. Commands 3, 5, 7, 9, 11, 12, 13 and SPECIAL 72 with AUX 2,0 and empty Q: or Q1: suffix. Other approved allocations remain reserved. No NOTE/POINT or NAV yet.

The complete materialized result stays on the worker. Only the first row is accessible. Successful SELECT replaces it and resets the delivered position. Failed SQL retains the preceding row and offset. Nonempty exhaustion gives boundary 144. Empty result gives sticky EOF 136. No SQL parameters. The tested CSV escaping and numeric formats follow the allocation draft. GET and INPUT share the byte position. ATASCII $9B submits printable SQL and terminates each returned row. Use CONTROL ABANDON to discard a partial or poisoned upload. The handler owns cursor advancement, so a replayed page never consumes anything on the peripheral.

DVSTAT reports last terminal state, local flags and prepared unread bytes. In this subset bits 6 and 7 latch together at row completion. Before the first GET the handler has no prepared bytes. A call to STATUS may report zero without EOF. The final-page bit is distinct from consumption. On SQL failure the old result flags remain usable. The 2.0 channel accepts a new operation after synchronous completion. No async observation contract is advertised.

## Fixed wire exchanges

Atari SIO $79 unit 1, little-endian. No changes to v0/v1. Discovery H reads 32 bytes, AUX zero. Bytes 0..1 QD, 2..3 major/minor 2,0, 4..11 challenge, 12..19 capabilities $03 (named read and whole text), 20 one slot, 21 zero, 22..23 max frame 256, 24..29 service 1.0.0 as u16 triples, 30..31 minimum minor 0. Only use a compatible service with both capabilities.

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
* OPEN 2 carries one flags byte and lowercase ASCII books. CLOSE 3 and ABANDON_INPUT 9 have no body. APPEND_INPUT 8 and EXECUTE 4 carry SQL bytes without EOL. Kind is implicitly SQL. Each append is its own ordered operation with absolute offset. EXECUTE consumes prior staging and final bytes once. Only the host knows about an unflushed short line. The handler uses the low 16 bits for generation and sequence and fails closed before local wrap.
* U reads a 64-byte status with AUX slot. Header identity as above. Byte 30 is 1 busy, 2 success, 3 failed. Ignore other body fields while busy. At terminal, offsets 20/24/28 contain staged length, published row length including EOL and 32. Byte 31 uses draft service classes. Offsets 32 flags, 33 effective read-only bit 2, 34..35 reserved zero, 36/40 u32 position/count, 44/46 u16 column/count, 48..55 START echo or zero, 56 SQLite code u32, 60 outcome, 61 minor, 62 u16 effective idle minutes. Inspect does not consume data.
* Y reads 256 bytes, AUX zero-based page in slot 0. Header identifies the **successful EXECUTE that published this row**, even after a later failure. Offset 20 absolute byte offset, 24 total row bytes, 28 actual payload length, 30 final flag. Up to 224 bytes from byte 32, zero padded. No descriptor prefix or FETCH/CONSUME in M1. The row is immutable until replacement, expiry, CLOSE or START. Preserve the successful identity independently from U. The host retries the same SIO transfer once on transport failure except BREAK.
* K accepts a 32-byte confirmation for the last completed request with matching first 20 bytes, 20..29 zero, 30 action 1, 31 zero. Optional for synchronous requests. No cancellation or asynchronous capabilities. Last exact T bytes and terminal outcome persist until superseded. Reject stale identities and modified duplicates. No claim of write safety or durable replay. Fence mutations before M3.

## Limits and measurements

SQL 4096 printable bytes, 16 columns, 4096 bytes per value, 8192 encoded bytes per row including EOL, 4096 rows and 1 MiB file spool per candidate. Admission counts old and new snapshot and the legacy spool against 6 MiB. The legacy 4 MiB ceiling is unchanged. No upfront partition allocation. The spool includes native file offsets and row lengths. It excludes SQLite caches, temporary query structures and heap. Additional v2 storage includes a 4096-byte prefix, request and START replay, first-row buffers and a transient candidate. The PC service uses a 100 ms SQLite busy timeout, cooperative two-second progress budget and VM step cap. A blocked OS call can outlast these. Expiry defaults to 60 minutes clean or 5 minutes with server staging. Positive u16 minute overrides via FUJINET_QUERY_IDLE_MINUTES and FUJINET_QUERY_UPLOAD_MINUTES. Upload applies the shorter limit. Terminal U reports effective minutes. Expired state class 13 requires fresh START.

Tested with DOS 2.5, 64 KiB XL, Rev C, XL OS Rev 2, Altirra 4.40, local D1 and isolated NetSIO. MEMLO rose from 7276 to 9728. FRE(0) at fresh BASIC fell from 32418 to 29966. Cost 2452 bytes = 148 alignment + 2304 reservation. The v1.1 linked image is 2068 bytes including 1665 code/vector bytes and 403 static bytes (256 shared frame, 64 status and 83 other bytes). Transient loader plus payload 3162 bytes at $6000, XEX 3174. The nine-page reservation is unchanged. py65 installer stack delta 14 bytes. Native CIO block test delta 16, excluding ROM SIOV and interrupts. No whole-machine worst-case stack claim.

One Altirra run used three boot calls H/T/U then eight calls T/U, T/U, U, Y, T/U for OPEN, split PRINT, STATUS, INPUT and CLOSE. About 0.82 seconds between first and last application command arrivals and 0.10 seconds from EXECUTE transfer to inspect. Timing varies with host scheduling. One earlier development run showed a two-second CLOSE delay. No throughput guarantee.

A disk with MEM.SAV preserved the handler across DOS and B (cartridge return). Without it the tested DOS round trip broke OPEN. Warm start via OS WARMSV chained DOSINI and caused a new handshake before reading again. Cold boot reinstalls. No live-program loading, arbitrary loader support, 16 KiB staging, physical SIO, ESP32, or other DOS profiles claimed.
