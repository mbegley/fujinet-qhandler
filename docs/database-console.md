# Fuji database console — demonstration specification (draft 0.1)

Status: user-agreed feature direction, proposed implementation details below. This is a native Atari XEX console for demonstrating the database and remote-object services, not an interpreter or implementation of the general Fuji language. First target FujiNet-PC + Altirra; eventual physical Atari/FujiNet. See [v0 fixture](fujinet-protocol.md#experimental-atari-fixture-v0). Preserve its behavior and executable.

## User experience and command syntax

Start at a $ prompt on the standard Atari 40-column text screen. Provide line editing, readable wrapping, pagination for large output (with cancel), useful errors, and a fresh prompt after every command. No separate modern interface is required. Prefer cc65 C compiled to native 6502 with a reusable SIO client library; assembly for necessary OS/transport primitives is fine. Keep console parsing separate from the transport and runtime libraries.

Examples (data illustrative; SQL keywords case-insensitive):

```text
$ recent_books = SELECT title, author FROM books WHERE release_date > '2026-01-01' ORDER BY release_date DESC, id
OK - 142 records
$ recent_books.columns
title, author
$ recent_books.index
1
$ recent_books.index[100]
100
$ recent_books['title', 'author']
Example book, Example author
$ index = recent_books.index
100
$ index++
101
$ recent_books.index[index]
101
$ author = recent_books['author']
Example author
$ author
Example author
$ field = "author"
$ recent_books[field]
Example author
$ recent_books.drop
OK
$ UPDATE books SET available = 0 WHERE id = 42;
OK - 1 row affected
$ sql.rows_affected
1
```

A local identifier with an assignment followed by a SQL statement that returns rows creates a named remote result object. An assignment with a local literal or local/remote scalar expression creates or replaces a local variable; no type sigils. SQL is not required to be quoted as a console string. Optional trailing semicolon, not required for Enter to submit; distinguish top-level assignment from '=' within SQL and strings. Pass SQL verbatim (apart from encoding and optional delimiter handling) to the database worker, not a rewritten SQL parser on Atari. Recognize WITH/CTEs and row-producing SQL by preparation at the server where needed. Do not confuse a standalone UPDATE/INSERT/DDL with console assignment. v1 permits one complete SQL statement per submission, not arbitrary statement batches; explicit transaction statements may be separate submissions. Provide a clear error for unsupported grammar. An explicit SQL escape prefix may be proposed if ambiguity cannot otherwise be resolved. SQL strings use single quotes; local string literals support double quotes and may support single quotes.

Standalone SQL executes, displaying column names and paged rows for SELECT or summary for DML/DDL, then releases any transient result. Manage display without polling for each character/field. Avoid transforming the full result into an Atari string. SQL errors and transport errors return to the prompt when possible. Handle an interrupted request without silently executing it again.

## Remote result model

A result is a named, materialized, immutable snapshot (values/order/column labels) with a mutable cursor; not a local array or a live SQLite statement held open indefinitely. Name is stored locally and in the server session registry, operations use compact opaque handles, not names every time. Multiple objects coexist; explicit order is required if repeatable ordering across executions matters (include a tie-breaker where necessary). The result's observed order is fixed until refresh. Count is exact once the object is READY; asynchronous materialization can report busy/count unknown, never pretend zero. The result may be larger than Atari RAM. Maintain a bounded file-backed row store with efficient indexed access (e.g. a spool plus offsets), not an unbounded vector or per-seek reexecution. Enforce explicit quotas and cleanup for spool files, indexes, object count and total bytes; use private scratch path outside web/SD export roots on PC. Do not accidentally use SQLite in-memory TEMP storage as an unlimited spool. Prefer a simple implementation over premature generality.

| Expression | Console behavior |
|---|---|
| r.count | exact row count |
| r.index | current 1-based row, 0 only for an empty ready result |
| r.index[n] | set to n, accept local integer expression; return new index |
| r.first / r.last | navigate to first / last; return index |
| r.next / r.previous | advance / retreat by one; return index |
| r['column'] or r[field] | retrieve one current field |
| r['title', 'author'] | retrieve fields in specified order, comma-separated display |
| r.columns | column names in projection order, comma-separated display |
| r.errors | most recent object-specific diagnostic (or none) |
| r.drop | remove client symbol and release server resource |
| r.empty / r.current / r.column_count | optional small conveniences |
| r.refresh | optional reexecution of original read-only SQL (with original bound values/database) producing new snapshot, resetting cursor |
| variables / help | list console variables and commands |

Database result row positions are deliberately **one-based**, while local arrays, string offsets, and array-like collections remain zero-based. This is a console-specific refinement to the existing general Fuji draft (which uses zero-based remote collection metadata and different navigation syntax); do not silently change every collection or freeze the compiler grammar. Empty result count/index are both zero, navigation/field retrieval errors clearly. Out-of-range navigation does not move the cursor and never wraps. At completion nonempty objects start at row 1. Column lookup by exact returned label (document casing); duplicates are ambiguous and must be aliased or addressed through a future explicit ordinal selector. Multiple requested fields can include repeated names. Distinguish NULL, empty text, and no row; display NULL explicitly and escape delimiters/quotes/control characters as needed. Server returns structured typed fields, not a comma-joined string as wire data. Long fields stream for display; assignment to bounded strings either succeeds in full or fails without truncating. Integer overflow is an explicit error. SQLite 64-bit integers, real, text, blob and null have distinct wire tags; console local integer may initially be signed 32-bit with range checking, and display other numeric types without silent narrowing. BLOB display can be bounded hex or length summary. Character conversion to ATASCII must be explicit; ASCII-only fixture first with documented substitution/error for unsupported characters.

Creating a result replaces a same-name object atomically on success; failure leaves the old result and position intact, updates its diagnostic (or make a failed-name diagnostic available via sql.errors if new). No live handle leak, do not create an apparent empty success on error. Drop releases resources and removes name on both sides; repeated remote drop requests must be idempotent. Scope names and handles to console session. Local scalars are independent snapshots, not references to cursor fields. Use a bounded local symbol table, integer increment/decrement, and literal strings. Document/check capacity and reject overflow. Preserve valid existing bindings on failed assignment. Optional parameter binding: `author = "Andy Weir"` then `books = SELECT * FROM books WHERE author = :author` transmits typed values using sqlite3_bind_*; no textual interpolation. Prioritize working console before extending general arithmetic or grammar.

## SQL behavior, diagnostics and named databases

The intent is ordinary SQLite behavior: SELECT, joins/CTEs, INSERT/UPDATE/DELETE/REPLACE, CREATE/ALTER/DROP TABLE, indexes/views, explicit BEGIN/COMMIT/ROLLBACK, supported pragmas and schema inspection. Not a custom SQL subset in the long term; platform build omissions and intentional access restrictions must be reported. Standalone CREATE/ALTER/DROP and DML work on the selected private demonstration database. SQLite has no standalone SET or CREATE DATABASE/USE syntax like some server engines. Add console/manager operations instead:

| Command | Meaning |
|---|---|
| CREATE DATABASE name | Create persistent named database, fail if exists |
| USE name | Select existing named database; error if absent |
| DROP DATABASE name | Delete explicitly named database (destructive confirmation in interactive console) |
| SHOW DATABASES | List permitted database names |
| SHOW TABLES | Active database schema |
| DESCRIBE table | Column metadata |

Named DB creation/drop is eventual desired behavior; implement after read-only and safe write milestones, on PC initially. Start with demo selected automatically. Use a configured private root; map validated identifiers (e.g. ASCII letters/digits/underscore, no paths) to files, ensure no traversal, symlink escapes or accidental use of internal FujiNet databases. Do not expose arbitrary ATTACH/DETACH, extension load, filesystem side effects, unsafe PRAGMAs or cross-database SQL; use an authorizer and logical allowlist. Separate editable demo data from protected system data. Drop closes all connections and removes only the named managed database; reject if active results/transactions hold references; don't implicitly drop other objects or files. Switching active database does not invalidate existing snapshots; reject switch/drop while explicit transaction active. Session reset/expiry rolls back unfinished transactions and releases all snapshots. DDL/DML can modify underlying data; existing snapshot remains unchanged until refreshed/reassigned. For initial hardening keep arbitrary writes opt-in on a disposable PC root. No production mail or user data.

Reserve `sql` for latest SQL/manager operation status: success, rows_affected (direct DML changes only, not stale counters for SELECT/DDL), last_insert_id (only meaningful when known for the relevant successful INSERT), errors, error_code, elapsed_ms, statement, database. Use explicit absent/NULL when inapplicable; no misleading previous insert ID. On transport failure with uncertain commit, report outcome unknown rather than success/failure or automatic replay under new identity. Local operations do not overwrite last SQL-command metadata. Object errors are distinct from last SQL error.

## Service and transport

Keep the existing worker as owner of SQLite, state, spool lifecycle; never block SIO handlers on database/storage work. Preserve current v0 fixture and its regression tests. Design versioned v1 operations and capabilities before coding the wire adapter, reusing provisional $79/unit 1 if compatible, not reserving new IDs. One ordered trusted client initially; no general unauthenticated network database service. Prefer shared framing/transaction helpers, compact explicit endian encodings, bounded request/response sizes, coherent metadata snapshot with count/index and error. Metadata should be cheaply available without pulling payloads, and when cached cannot be stale across mutations/seek or reconnect.

**Before enabling writes or relative cursor operations**, define session fencing, request IDs and replay policy so SIO retries cannot duplicate mutations (including next/previous/drop/create/refresh/DDL/DML), and failed/replayed response chunks cannot skip or duplicate data. Repeat same ID and exact payload returns original outcome, reject inconsistent/stale/conflicting requests. Retain bounded outcome/replay state; version/session nonce distinguishes reconnect and handles cannot silently alias objects from an earlier session. For write commit followed by reset before response, do not claim exactly-once across reset; report uncertain outcome, reconcile explicitly. No automatic replay of mutations with new IDs. Preserve accepted versus completed distinction, cooperative cancel/time/VM-step and storage bounds, idle cleanup, polling first; do not add PROCEED until needed. Define fixed transfer sizes/sequence rules, typed field representation, errors, capabilities and tests in protocol doc before adapter implementation.

## Demo acceptance

Use a reproducible synthetic books fixture (at least 150 records, varied release dates, duplicate authors, NULL/empty fields and longer values), or comparable vintage computing dataset. Deterministic ORDER BY with known record 100, multi-column results; show the actual returned values, never precomputed client answers. Two result handles with independent cursors and a result larger than Atari buffers. Prove:
- standalone SELECT and parameterized assignment, count/index/first/last/next/previous, invalid index, name reuse, multiple fields and duplicate aliases, local copied strings and index++, multiple objects, drop/recreate, empty/NULL versus empty text, SQL error recovery/prompt, pagination/cancel.
- resource cap, timeout/cleanup, malformed frames, lost reply and retry of cursor movement, execute/drop, reconnect and stale handles, cursor state on failure; test the materialized results independently of SIO.
- PC write/DDL transaction tests after replay/fencing: create table/index, insert/update/delete, alter/drop, rollback, rows affected, failed DDL, and duplicate mutation does not repeat. Named DB lifecycle isolation/traversal protection and switching once implemented; test persistence on reopen in disposable PC storage.
- Preserve original test suite, v0 490-byte demo and the disabled/enabled disk/network loopback checks. Live Altirra exercise and actual screen/command output. Report test commands and numbers, XEX size, peak client buffers/stack and measured service resource usage where possible, exact commits and unverified items. Keep native XEX with source and instructions under examples/xex, per AGENTS. No live config/DB/logs committed. ESP32/SD durability and physical SIO remain a separate validation milestone, no hardware flashing without permission.

## Priority and non-goals

This console is the second functional demonstration before the email client or general compiler. First do the read-only slice with navigation and useful demo, then safe SQL writes/DDL and named DB lifecycle. Defer embedded Ruby/ORM, IMAP, filesystem search integration, async notifications, general programming grammar, other CPUs, and public exposure. Do not let ESP32 work block PC demonstration. Keep upstream integration small: optional compile/runtime feature, no changes to ordinary FujiNet behavior, independent shared fixes, no duplicate SQLite vendoring long term (coordinate with Meatloaf; see handoff). Use shared SQLite source with separate PC/ESP configuration only after tests; don't sacrifice a working demo to a premature consolidation.
