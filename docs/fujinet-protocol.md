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
