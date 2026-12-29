# FujiNet service protocol — exploratory draft

## Scope
Provide host-independent relational queries, persistent key/value access and change notifications. The Atari N: device with a proposed SQL scheme is a candidate adapter, not an existing supported protocol. Keep SQL out of the URL where possible: identify the database at open, send requests through the channel. Verify N: command semantics and transport constraints.

## Proposed logical operations
| Operation | Purpose |
|---|---|
| HELLO | Negotiate version, capabilities and maximum transfer size |
| OPEN / CLOSE | Manage database or service handles |
| QUERY | Execute a parameterized query; return cursor or error |
| FETCH | Retrieve bounded rows or bytes from a cursor |
| CANCEL | Release query resources |
| GET / PUT | Read/write persistent key/value data |
| READ_CHUNK | Read a bounded slice of a large value |
| STATUS | Return pending events or change generation |

Wire encoding, command IDs, framing, byte order, field lengths, null representation and error codes remain open. Prefer compact typed length-prefixed records, explicit end-of-stream and request identifiers. Bound all lengths and validate input. Avoid arbitrary filesystem access; define database namespaces, write authorization and resource quotas. Consider parameter binding rather than interpolating values into SQL.

## Notifications
After a successful commit, increment a change generation or append a durable change record. Notify the host when supported; a missed signal must not lose data. Investigate SIO PROCEED, with status polling as fallback. Notifications are hints, not the authoritative change history.

## Email demonstration
FujiNet synchronizes IMAP mail to SQLite on SD, independently of the Atari when powered. Prefer IMAP IDLE where available, with reconnect and periodic reconciliation. Track mailbox UIDVALIDITY and UID for deduplication; investigate TLS, authentication, MIME decoding and text conversion. Keep credentials off the Atari and out of source control.

Index view projects id, to/from, subject and received_at, ordered and paginated. Show view fetches selected headers and streams body chunks. Sending, attachments and full bidirectional synchronization are later scope candidates.

## Validation
Start with a prepopulated SQLite file, one query and bounded fetches. Test malformed requests, disconnects, cursor cleanup, SD write failure, power loss and concurrent synchronization before claiming reliability.

## Experimental Atari fixture v0

This section records the implemented PC experiment. Its limits and identifiers are provisional. The broader operations above remain design candidates.

One trusted ordered master, device $79 unit 1, polling only. Startup registration requires FUJINET_DEMO_DB to point to the private fixture. No network authentication or session token exists. Start a fresh session with CLOSE and wait for CLOSED after reconnect. The worker owns SQLite, and an internal epoch fences late completions.

| Command | Direction | AUX little-endian | Atari DBYT |
|---|---|---|---|
| O ($4F) | write | name length 1–31 | AUX |
| X ($58) | write | payload length 3–512 | AUX |
| S ($53) | read | 0 | 16 |
| R ($52) | read | chunk sequence starting at 0 | frozen length from STATUS |
| C ($43) | none | 0 | 0 |

Only the literal name `demo` and the exact statement `SELECT message FROM test WHERE id = 1` are accepted. EXECUTE begins with a nonzero u16le request ID followed by the SQL without NUL. The statement is constant on the worker. SIO COMPLETE for OPEN, EXECUTE and CLOSE means acceptance. Rejected frames leave active status intact. Poll to confirm asynchronous outcomes.

| STATUS offset | Meaning |
|---|---|
| 0 | version 0 |
| 1 | CLOSED 0, OPENING 1, IDLE 2, BUSY 3, READY 4, DONE 5, ERROR 6, CLOSING 7 |
| 2 | none 0, open 1, query 2, type 3, limit 4, encoding 5, timeout 6, cleanup 7 |
| 3 | producer succeeded bit 0, readable chunk bit 1, remaining bits zero |
| 4, 6, 8 | u16le request ID, next chunk bytes, maximum 256 |
| 10, 12, 14 | u16le SQLite result code, next sequence, reserved zero |

OPEN and CLOSE use ID zero. Repeating OPEN before the first query or repeating CLOSE is safe. EXECUTE from IDLE or DONE requires an increasing ID. Repeating the latest identical request does not restart it. Close and reopen before ID exhaustion. On ERROR discard partial results and CLOSE. A failed cleanup requires a CLOSE retry before reuse.

Each record is a u16le byte length followed by printable ASCII. $FFFF means NULL, zero means empty text. Zero rows reach DONE with sequence zero. Fields are limited to 4096 bytes and the stream to 65536 bytes including prefixes. Prefixes and payloads can straddle chunks. Four 256-byte queue slots provide backpressure. READ returns a full chunk except at the end. Publication of one replay copy and sequence advancement precedes transmission. Retry the identical READ with its original DBYT after failure, including after DONE. Append once on success. A new request, error or closure invalidates replay. DONE means producer success with no unread data. Verify receipt, sequence, ID and a complete decoder before accepting output.

The host worker has a 100 ms SQLite busy timeout, progress checks about every 100 VM operations, a nominal million-step and two-second active budget and 30-second idle expiry. Backpressure pauses the active clock. Valid requests including STATUS refresh the idle deadline. These are cooperative bounds. OS storage calls can still block. No total SQLite heap cap is claimed.

See the [XEX and loopback instructions](../examples/atari/README.md).

## Experimental console v1 (Atari PC)

One trusted ordered client at $79 unit 1. Separate commands coexist with v0. All integers little-endian. The PC operator selects a dedicated books file. Never use private application data. No access to arbitrary paths from Atari.

- I (read, AUX 0, 32 bytes) returns version 1, capabilities (bit 0 snapshots, bit 1 disposable writes, bit 2 catalog, bit 3 fixed-row reads, bit 4 editable snapshots), state (0 idle, 1 busy, 2 complete, 3 error), and service error (0 none, 1 request, 2 SQL, 3 object, 4 quota, 5 interrupted, 6 storage). Bytes 4–11 hold the server session nonce. Eight u16 fields from byte 12 hold operation ID, handle, count, position, column count, response bytes, SQLite code, elapsed ms. Final four bytes reserved zero. Busy count is unknown. Poll until terminal and check identity.
- Q (write, AUX = DBYT = 13–512 bytes) contains nonce, consecutive nonzero u16 ID, opcode byte, u16 handle and body. Acknowledgment means accepted. Repeat exactly the latest request to recover its outcome, including errors. Reject stale, conflicting or out-of-order frames. Z resets using handle zero and the current identity, rolls back and closes resources, rotates nonce and returns idle ID zero. Repeat of that reset before any further request is harmless. Begin each console with Z. Reset before ID exhaustion. Ten minutes idle also invalidates the session. No exactly-once guarantee across reset. On uncertain transport failure stop, report unknown and require a fresh session. Never automatically reissue under a new identity.
- P (read, AUX zero-based page, DBYT 256) reads a zero-padded slice of the immutable latest terminal reply without consuming it. Check I again before accepting data after interruption. No new operation until all required pages are read. Errors carry plain diagnostic bytes.
- X executes one SQL statement. Body is name length byte (0 for transient), name, u16 SQL length, printable ASCII SQL, then zero or more bindings (byte name length, name without colon, tagged scalar). Only named :parameters. Handle zero. A row result returns ordered labels. N, B, F, L navigate next, previous, first, last. J takes one u16 absolute position. R fetches the current row. D drops. All use the handle from X. R and navigation return the row. Labels and rows are sequences of tag, u16 length, payload. Tags N (NULL), I (integer decimal), F (real decimal), T (text), B (blob). Zero bytes for NULL. Non-row X returns two tagged scalars for affected rows and insert ID, absent values NULL. Labels and text are UTF-8 with console escaping. Result positions are 1-based, empty is zero.
- With capability bit 3 (0x08), Q operation G accepts a snapshot handle and one little-endian u16 row number. It returns the same tagged row format as R. The status position remains the parent's cursor, even on a successful read of a different row. Existing nonce, operation ID, replay and page rules apply. The XEX checks this capability before saving a record, including before navigating for that assignment.
- The client maps local names to one-character server names. It reuses the destination's name only for an unshared snapshot. When records pin the previous handle, a replacement uses another name. Records store the handle, fixed position and metadata. The client scans its 16 bindings for other references before sending D. The server retains one snapshot per handle and enforces the same quotas. Z or expiration invalidates all references. Original v1 clients can continue using the existing operations.

- Capability bit 4 (0x10) adds W and V to Q. W takes a one-based u16 row, a move byte (0 leaves the cursor alone, 1 sets it after success), then one or more zero-based column bytes each followed by a tagged value (T, I, F, N). The console resolves navigation once and sends one atomic request. Duplicate columns and invalid values fail before publication. Success returns status with no payload. All subsequent row reads overlay edits by snapshot handle and position.
- V takes a u16 position, zero for all dirty rows. Success returns a u16 saved count. Requires disposable access, the original selected database, no open transaction and a direct result from one table or two distinct tables joined on an unambiguous column equality. Each source needs one INTEGER primary key. The worker checks stored projected values, applies updates inside BEGIN IMMEDIATE and reads back SQLite values. Commit advances the saved baseline. Failure rolls back and keeps pending values. W and V use the usual request identity and cached outcome. A lost reply must be retried with identical bytes.
- Joined saves use the same W/V payloads. SQLite column-origin metadata maps each direct field to its source. V checks that each selected key pair still joins, merges identical changes by table, key and column, and rejects conflicting proposals. Its count is the number of selected dirty result rows. A successful save refreshes repeated source values within that snapshot while preserving other pending fields. Primary and join keys cannot be edited through the joined result.
- The spool stays unchanged. Per snapshot, edited and saved encoded rows share 256 KiB in memory plus map overhead. Each eligible source adds one hidden eight-byte integer key per row. The client never supplies table identifiers or key values for V.
- Implemented limits include eight snapshots, 4096 rows each, 16 columns, 4096 bytes per value, 8192 bytes per encoded row, 4 MiB aggregate spool including offsets, 2 s cooperative execution deadline. Build replacements separately. A failed statement preserves prior handles. The worker checks cancellation and elapsed time cooperatively and interrupts after about two million SQLite VM operations. The deadline cannot interrupt an OS call. Aggregate quotas cover snapshot data and offsets, excluding SQLite working memory. Labels including terminators share 256 bytes. Handles use the creating operation ID. ID 65535 is reserved for reset.

The optional manager uses capability bit 2. Q operations C (create), U (use), K (confirmed drop), H (show databases) use handle zero. C/U/K carry a lowercase ASCII identifier of 1–16 letters, digits or underscores, starting with a letter. H takes no body and returns a sequence of tagged names. C/U/K have empty successful replies. The console implements SHOW TABLES and DESCRIBE through schema queries. DROP DATABASE requires local confirmation. USE does not change materialized result handles. A transaction blocks manager changes. The active database, demo and any database with a retained result cannot be dropped.

A (write, AUX and DBYT 10) requests cancellation using the current nonce and operation ID. A repeat for that same operation is harmless. Only a still-busy worker observes the flag. Always poll for the final outcome because completion can win the race.

The independent build gate is FN_ENABLE_DATABASE (default OFF). Runtime requires FUJINET_CONSOLE_DB. FUJINET_DEMO_DB enables the original fixture independently. A disposable writable console requires FUJINET_CONSOLE_WRITES=disposable and an absolute console file named books-demo.db. The connection opens an existing file without following symlinks. ATTACH, virtual tables, external extensions, arbitrary PRAGMAs and statement batches are unavailable. A mutation with RETURNING is rejected before stepping. A direct DML summary includes sqlite3_changes64. Insert ID additionally requires an observed rowid insert and a matching sqlite3_last_insert_rowid.

The optional FUJINET_CONSOLE_ROOT is a separately configured, canonical owner-only directory. Managed files use a fuji- prefix, .db suffix and SQLite application ID 0x46554a49. The manager refuses links and unrelated files. Assume a trusted owner and no concurrent local writers. This is a single-client PC demonstration. No network authentication, protection against a hostile filesystem owner or physical SD durability is claimed.

See the [console walkthrough and limits](sql-manager.md) and [development log](development-log.md) for tested behavior.

## Atari Q: v2.0 PC service

[Q: M1–M5d1 wire contract](q-cio-m1.md) defines the independent H/T/U/Y/K family on $79. The direct demo and SQL Manager retain their original envelopes. [Handler installation and BASIC example](../qhandler/README.md).

## Experimental Q profiles

[ADR 0004](adr/0004-rolling-query-profiles.md) supersedes earlier expectations of indefinite compatibility between experimental wire peers. Keep a single client implementation and a service-checked profile on every session establishment. Incompatible startup must leave no registration or new session. The [wire 3.0 profile](q-cio-m1.md) probes at boot and establishes ownership on the first locally valid OPEN. Profile 1 matches capabilities independently of the client version, which remains part of exact START replay. Upgrade the service first for 1.18.1. M8c requires its matching wire 2.0 service. The console exchange above is independent.
