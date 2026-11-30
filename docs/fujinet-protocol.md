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
