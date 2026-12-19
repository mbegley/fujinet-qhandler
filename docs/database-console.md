# Fuji database console — demonstration specification (draft 0.2)

The v1 PC console includes record variables and keyboard history. See the [walkthrough](sql-manager.md) for tested behavior and limits. This is a native Atari XEX console for demonstrating the database and remote-object services, not an interpreter or implementation of the general Fuji language. First target FujiNet-PC + Altirra; eventual physical Atari/FujiNet. See [v0 fixture](fujinet-protocol.md#experimental-atari-fixture-v0). Preserve its behavior and executable.

## User experience and command syntax

Start at a $ prompt on the standard Atari 40-column text screen. Provide line editing, readable wrapping, pagination for large output (with cancel), useful errors, and a fresh prompt after every command. No separate modern interface is required. Prefer cc65 C compiled to native 6502 with a reusable SIO client library; assembly for necessary OS/transport primitives is fine. Keep console parsing separate from the transport and runtime libraries.

Examples (data illustrative; SQL keywords case-insensitive):

```text
$ recent_books = SELECT title, first_name||' '||last_name AS author FROM books b JOIN authors a ON b.author=a.id WHERE release_date > '2026-01-01' ORDER BY release_date DESC, b.id
OK - 142 records
$ recent_books.columns
title, author
$ recent_books.index
1
$ recent_books.index[100]
Example book, Example author
$ recent_books['title', 'author']
Example book, Example author
$ index = recent_books.index
100
$ index++
101
$ recent_books.index[index]
Another book, Another author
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

A local identifier with an assignment followed by a SQL statement that returns rows creates a named remote result object. An assignment with a local literal or local/remote scalar expression creates or replaces a local variable; an assignment with a record-valued expression creates a lightweight record reference (see below). No type sigils. SQL is not required to be quoted as a console string. Optional trailing semicolon, not required for Enter to submit; distinguish top-level assignment from '=' within SQL and strings. Pass SQL verbatim (apart from encoding and optional delimiter handling) to the database worker, not a rewritten SQL parser on Atari. Recognize WITH/CTEs and row-producing SQL by preparation at the server where needed. Do not confuse a standalone UPDATE/INSERT/DDL with console assignment. v1 permits one complete SQL statement per submission, not arbitrary statement batches; explicit transaction statements may be separate submissions. Provide a clear error for unsupported grammar. An explicit SQL escape prefix may be proposed if ambiguity cannot otherwise be resolved. SQL strings use single quotes; local string literals support double quotes and may support single quotes.

Standalone SQL executes, displaying column names and paged rows for SELECT or summary for DML/DDL, then releases any transient result. Manage display without polling for each character/field. Avoid transforming the full result into an Atari string. SQL errors and transport errors return to the prompt when possible. Handle an interrupted request without silently executing it again.

## Remote result model

A result has a materialized base snapshot, a shared in-memory edit layer and a mutable cursor. It is not a local array or a live SQLite statement held open indefinitely. Name is stored locally and in the server session registry, operations use compact opaque handles, not names every time. Multiple objects coexist; explicit order is required if repeatable ordering across executions matters (include a tie-breaker where necessary). The result's observed order is fixed until refresh. Count is exact once the object is READY; asynchronous materialization can report busy/count unknown, never pretend zero. The result may be larger than Atari RAM. Maintain a bounded file-backed row store with efficient indexed access (e.g. a spool plus offsets), not an unbounded vector or per-seek reexecution. Enforce explicit quotas and cleanup for spool files, indexes, object count and total bytes; use private scratch path outside web/SD export roots on PC. Do not accidentally use SQLite in-memory TEMP storage as an unlimited spool. Prefer a simple implementation over premature generality.

| Expression | Console behavior |
|---|---|
| r.count | exact row count |
| r.all | list all projected rows with SELECT pagination, including pending edits, preserving the cursor |
| r.index | current 1-based row, 0 only for an empty ready result |
| r.index[n] | set to n, accept local integer expression; return the record at the new position |
| r.first / r.last | navigate to first / last; return that record |
| r.next / r.previous | advance / retreat by one; return that record |
| r['column'] or r[field] | retrieve one current field |
| r['title', 'author'] | retrieve fields in specified order, comma-separated display |
| r.columns | column names in projection order, comma-separated display |
| r.errors | most recent object-specific diagnostic (or none) |
| r.drop | remove client symbol and release its snapshot reference |
| r.current | retrieve the current record again without moving the cursor |
| r.empty / r.column_count | optional small conveniences |
| r.refresh | optional reexecution of original read-only SQL (with original bound values/database) producing new snapshot, resetting cursor |
| variables / help | list console variables and commands |

Database result row positions are deliberately **one-based**, while local arrays, string offsets, and array-like collections remain zero-based. This is a console-specific refinement to the existing general Fuji draft (which uses zero-based remote collection metadata and different navigation syntax); do not silently change every collection or freeze the compiler grammar. Empty result count/index are both zero, navigation/field retrieval errors clearly. Out-of-range navigation does not move the cursor and never wraps. At completion nonempty objects start at row 1. Column lookup by exact returned label (document casing); duplicates are ambiguous and must be aliased or addressed through a future explicit ordinal selector. Multiple requested fields can include repeated names. Distinguish NULL, empty text, and no row; display NULL explicitly and escape delimiters/quotes/control characters as needed. Server returns structured typed fields, not a comma-joined string as wire data. Long fields stream for display; assignment to bounded strings either succeeds in full or fails without truncating. Integer overflow is an explicit error. SQLite 64-bit integers, real, text, blob and null have distinct wire tags; console local integer may initially be signed 32-bit with range checking, and display other numeric types without silent narrowing. BLOB display can be bounded hex or length summary. Character conversion to ATASCII must be explicit; ASCII-only fixture first with documented substitution/error for unsupported characters.

Creating a result replaces a same-name object atomically on success; failure leaves the old result and position intact, updates its diagnostic (or make a failed-name diagnostic available via sql.errors if new). No live handle leak, do not create an apparent empty success on error. Drop removes the named binding and releases its reference; the backing snapshot is reclaimed when its last result/record reference is released. Repeated remote drop requests must be idempotent. Scope names and handles to console session. Local scalars are independent snapshots, not references to cursor fields. Use a bounded local symbol table, integer increment/decrement, and literal strings. Document/check capacity and reject overflow. Preserve valid existing bindings on failed assignment. Optional parameter binding: `author = "Andy Weir"` then `books = SELECT * FROM books WHERE author = :author` transmits typed values using sqlite3_bind_*; no textual interpolation. Prioritize working console before extending general arithmetic or grammar.

<a id="record-valued-expressions-next-enhancement"></a>

## Record-valued expressions

There are three categories of console variables: local scalar, remote result (with mutable cursor), and record (an immutable row locator in a particular materialized snapshot). The user agreed that reading `r.index` returns an integer, while `r.current` re-retrieves the current record without moving it. Every navigation command (`first`, `last`, `next`, `previous`, `index[n]`) moves to the specified row and returns that record, not an integer. A bare record-valued expression displays all its column values in projection order, escaped and paged as needed. Assignment stores the record reference; it must not materialize a potentially large row in a local string. Chained column selectors work on both a named record and a record-valued expression. The expression is evaluated only once, so `r.next['title','author']` advances once. Keep the existing one-based result indices and the existing integer `i = r.index` idiom.

```fuji
books = SELECT title, author FROM books ORDER BY id
book = books.first
another_book = books.next
book['title']
another_book['title', 'author']
i = books.index
i++
third = books.index[i]
books.current['title']
book.index
book.columns
books.drop
book['title']                 // remains available from the original snapshot
book.drop
another_book.drop
third.drop
```

- A record holds a session-scoped snapshot reference and fixed one-based row index. It does not alias the result's mutable cursor. `book.index` returns its fixed row number; `book.columns` returns its snapshot's labels, `book.drop` releases its reference. Navigation applies to results, not records. Metadata such as count/index/errors remains scalar/metadata, not record-valued. Selecting one field and assigning it (e.g. `author = book['author']`) still creates a local independent bounded scalar copy. Multiple fields can be displayed in selector order using the established escaping; do not silently coerce a multi-column value into a scalar.
- A record snapshot remains readable after its parent result is moved, dropped, reassigned, or refreshed; keep old snapshot pinned until all references are released. If `book = book.first` replaces a result with a record of the same name, acquire the reference before releasing the result binding. Reassignments and failed/empty navigation preserve existing bindings; invalid movement leaves existing cursor unchanged. Count pinned snapshots against existing quotas, never duplicate an entire spool just to pin it. Reject over-capacity rather than freeing live objects. Ensure server name replacement cannot destroy a pinned snapshot. The manager still refuses database deletion while any snapshot from that database is retained.
- Prefer local reference bookkeeping where possible (one trusted console session); if needed, add a small server retention/release operation or decouple logical result names from immutable snapshot identity. Record retrieval must not move the parent cursor; do not implement it as seek/read/restore, which leaves cursor state vulnerable to interrupted I/O. Use direct non-mutating read-by-handle-and-row (add a versioned/capability-gated operation if not already available). Reuse existing typed row/page transfer. Preserve operation nonce/ID/replay semantics, including navigation and assignment failure/retry. No stale reference valid after reconnect/session expiration. Reconnect clears local bindings and releases remote resources. Review protocol/resource changes before coding; update the protocol document with actual implemented semantics.
- Test bare navigation displaying rows, chained selectors, current re-fetch, fixed record indices, repeated and multi-column selectors, independent records/cursors/copied scalars, same-name conversion, dropping/replacing/refreshing a parent, last-reference reclaim, quota exhaustion, reconnect, error and lost-response behavior. Do not break `index++`, integer `r.index`, or existing v0/read-write regressions.

## In-place edits

Column selectors accept `:name` as a literal label. An assignment to selected fields on a result, navigation expression or fixed record changes only that snapshot. All selected columns update together. Only successful navigation moves the cursor. A copied scalar remains unchanged. Explicit `.save` persists one row and `.save_all` persists dirty rows in the same result atomically. See the [walkthrough](sql-manager.md#edit-records-and-save-changes) for safe source identification, quoting and conflict behavior.

### Joined updates

Direct fields of a supported two-table inner join use the same selectors and save commands. The server retains the source identity for each row, prevents edits to primary and relationship keys and checks the relationship again when saving. A multi-table save commits atomically. See [joined edits](sql-manager.md#save-changes-through-a-join) for shared record behavior and limitations.

## Modern command-line editing and history

Replace screen-cursor editing as the command-entry mechanism with a dedicated bounded line editor. Preserve the standard Atari screen/OS for output and real keyboard semantics; use the appropriate raw keyboard/CIO interface and verify actual key mapping in Altirra (including Atari control-arrow combinations). No changes to BASIC ROM, OS, or existing upstream disk/network drivers.

| Key | Behavior |
|---|---|
| Up / Down | Recall previous / next submitted command; restore unsent current draft when returning past newest |
| Left / Right | Move within the editable command |
| Backspace / Delete | Remove preceding / current character |
| Ctrl+A / Ctrl+E | Start / end of command |
| Ctrl+U | Clear current command |
| Return | Submit edited command exactly once |
| Escape | Cancel current input; preserve existing query cancellation behavior when busy |

Insert printable characters at the current cursor; support editing recalled entries without mutating the historical original. Do not move cursor into old output. Redraw cleanly across 40-column wraps, shortening lines and bottom-of-screen scrolling; no stale characters or prompt corruption. Long lines are bounded by explicit client capacity and actual protocol overhead (including names, bindings and statement bytes); reject oversized input with clear feedback rather than silent truncation/execution. Make maximum line length explicit and improve over the current logical screen-line limit if memory permits. Keep parser, editor and I/O separable.

Use a bounded in-memory history: starting target 32 entries and a shared 4 KiB total text budget (not 32 buffers each at maximum SQL length); evict oldest on capacity, skip empty and consecutive duplicate commands. Preserve edited draft when traversing history. `history` displays submitted commands with pagination if needed. Store only actual prompt submissions, not passwords, DROP confirmation responses or pagination keystrokes in history; no persistent logging or history in this phase. Keep the user in control of resubmitting writes recalled from history; recalling/editing never executes. Do not mix interactive keys for paging or confirmation with editing state. Measure code size, BSS, memory map and stack; adjust budgets if necessary and explain tradeoffs.

Test editor independently and in the real Altirra UI: recall, edit, insert/delete at start/middle/end, history navigation/draft restoration, eviction/duplicates, empty and max length, multi-line wrapping, scrolling at bottom, cancellation and return to prompt, actual SQL evaluation of edited text once, no implicit reexecution of recalled writes. Automated py65 harness key input may need adaptation to the new keyboard API; it is not a substitute for live emulator testing. Keep the original v0 XEX, console read/write and named database tests passing.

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
