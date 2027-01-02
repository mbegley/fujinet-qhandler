# Fuji SQL Manager for Atari — User guide

Use the Atari keyboard to query a SQLite database on FujiNet-PC, browse the results and edit individual records. The program runs as [console.xex](../examples/xex/console.xex) in Altirra. This guide covers the current PC demonstration with the [books and authors database](../examples/atari/books.sql).

[Start](#start-the-manager) · [First query](#your-first-query) · [Keyboard](#keyboard-and-history) · [Commands](#command-reference) · [Records](#keep-a-record-or-copy-a-value) · [Editing](#edit-records-and-save-changes) · [Joined edits](#save-changes-through-a-join) · [Databases](#manage-databases) · [Troubleshooting](#troubleshooting)

The [Q service capacity settings](../qhandler/README.md#choose-pc-result-limits) leave SQL Manager at 4096 rows, 16 columns and a 4 MiB aggregate spool limit.

For byte-exact TEXT and BLOB access from BASIC, see the separate Q: examples for [typed binary rows](../qhandler/README.md#read-typed-rows), [raw reads](../qhandler/README.md#read-raw-fields) and [streamed edits](../qhandler/README.md#stream-a-field). For BASIC programs with pending async SQL see [Q: CANCEL and WAIT](../qhandler/README.md#cancel-pending-sql). SQL Manager continues to use ESC and its direct SIO protocol.

## Start the manager

1. Start the NetSIO hub and one database-enabled FujiNet-PC instance. For first-time setup, see [Prepare FujiNet-PC](../examples/atari/console.md#prepare-fujinet-pc).
2. **Disable BASIC** in Altirra. Mount `fujinet-firmware/build/fuji-demo/FujiConsole.atr` as D1 and cold-start with Shift+F5. DOS starts SQL Manager automatically. Alternatively use **File → Boot Image** to open `fuji/examples/xex/console.xex` directly. See [disk creation](../examples/atari/console.md#boot-sql-manager-from-disk) for the local DOS 2.5 requirement. Use the separate FujiQ disk when running BASIC programs.
3. Look for the `$` prompt. Type one command per line and press **RETURN**. Leave out the prompt itself. Long commands wrap automatically.

| Startup message | What you can do |
|---|---|
| DOS menu or `Not enough memory` | Disable BASIC before cold boot. The console needs RAM above $A000. Check D1 for the console disk. |
| `Books - read only` | Browse, query and try edits in memory. Saves and SQL writes are blocked. |
| `Books - disposable writes` | Save edits and execute SQL writes. **Changes persist in the database file.** |
| `No console on $79` or offline | Check the [connection](#troubleshooting), then enter `reconnect`. |

Use a private, trusted connection and disposable data. There is no login or network authentication. The manager starts in the database called `demo`. Type `help` for a short reminder.

### Restart an existing WSL setup

If your local setup includes the optional `start-books` helper, stop the old FujiNet-PC process when safe, leave the hub running and run **one** of these commands from WSL. The helper is local to the build directory. A fresh checkout uses the [manual launcher](../examples/atari/console.md#prepare-fujinet-pc).

| Mode | WSL command |
|---|---|
| Read only | `~/atari/fujinet-firmware/build/fuji-demo/start-books` |
| Allow saves | `~/atari/fujinet-firmware/build/fuji-demo/start-books --write` |

After restarting the server, enter `reconnect` at the Atari prompt. If the XEX itself changed, boot the new file. **Save your work first.** Reconnecting clears variables, releases all results, discards unsaved edits, rolls back any open transaction and selects `demo`.

## Your first query

Try these commands on a freshly seeded database. Each line is a separate submission.

```text
show tables
describe books
select count(*) as total from books
select id,title,price from books order by id limit 3
```

Expect two tables, `authors` and `books`, and a total of 100 books. A plain SELECT prints the answer straight away. Give the query a name to keep the result for browsing.

```text
books=select id,title,price from books order by id
books.count
books.columns
books.index[11]
books[:title,:price]
books.next[:title]
books.index
```

Row 11 is *Deception Point*. The next command that moves the cursor displays *New Moon*. The final command returns `12`.

A named result is a **snapshot** of the rows returned when the query ran. Later database changes do not automatically refresh it. Repeat the assignment to run the query again. Use `order by` for predictable row positions.

### List an existing result

```text
books.all
books.index
```

Press **RETURN** for another page or type **Q** and press **RETURN** to stop. The list starts at the first row, includes unsaved edits and leaves the cursor at 12 either way. It uses the existing result without rerunning the SQL. Stopping a page display does not undo a command.

## Keyboard and history

| Keys | Action |
|---|---|
| Up / Down | Recall older or newer commands. Down past the newest restores the draft and insertion point. |
| Left / Right | Move within the input. Printable characters insert at the cursor. |
| Backspace / Delete | Erase the preceding or current character. |
| Ctrl+A / Ctrl+E | Move to start or end. |
| Ctrl+U | Clear the command. |
| ESC / RETURN | Cancel input or submit it once. ESC during execution still requests cancellation. |

The Atari control arrows are Ctrl+minus, Ctrl+equals, Ctrl+plus and Ctrl+asterisk for up, down, left and right. Host key mapping depends on Altirra's profile. The display uses amber text on a dark background with a black border. The prompt uses 36 cells per row in the 40-column text screen. Input is limited to 384 bytes. On overflow, RETURN rejects the whole line. Ctrl+U clears it. A request including bindings still has to fit 512 bytes.

Type `history` to page through submitted commands. The newest 32 entries share 4 KiB including terminators. The oldest entries are evicted as needed. Empty lines, consecutive duplicates, confirmations and paging answers are skipped. Edits leave the original entry intact. Recall never executes a write. History stays in RAM across reconnects and disappears when the program exits. Avoid entering secrets.

To correct a query, press Up, edit it and press RETURN. Down past the newest entry restores the line you were typing. Press ESC to abandon a recalled write. If a query is already running, ESC requests cancellation. Check the outcome before retrying a write because the operation might already have finished.

## Command reference

Use lowercase for console commands. SQL keywords can be upper or lower case. Variable names and selected column labels are case-sensitive. In the tables below, `r` represents a named result and `b` represents a record saved from it.

| Command | Effect |
|---|---|
| `help` / `history` / `variables` | Show shortcuts, submitted commands or current variables. |
| `show databases` / `sql.database` | List available databases or show the active one. |
| `show tables` / `describe books` | List tables and views or inspect the columns of a table. |
| `r.count` / `r.column_count` | Return the number of rows or columns. |
| `r.columns` / `b.columns` | Display the selected column labels in order. |
| `r.first` / `r.last` | Move to the first or last row and return the record. |
| `r.next` / `r.previous` | Move one row and return it. Neither wraps around. |
| `r.index[5]` / `r.index[i]` | Move to a one-based position using a number or integer variable. |
| `r.index` / `b.index` | Return the current result position or the record's fixed position. |
| `r.current` / `b` | Display all selected fields of the current or fixed record. |
| `r.all` | Page through the whole result without moving its cursor. |
| `r[:title]` / `b[:price]` | Read one field. Use a comma-separated list for several fields. |
| `r.next[:title,:price]` | Move once and display the requested fields in that order. |
| `r.save` / `b.save` | Write pending edits for the current or fixed row. |
| `r.save_all` / `b.save_all` | Save every changed row of the underlying result in one transaction. |
| `r.errors` / `b.errors` | Inspect the most recent error for that variable. |
| `r.drop` / `b.drop` | Release a variable. The last reference frees the result and any pending edits. |
| `reconnect` | Start a fresh session and clear the old one. |

A nonempty result starts at row 1. An empty result has count and index 0. Out-of-range navigation leaves the position unchanged. A row number is its position in this result. The database ID can be quite different, especially after filtering or sorting.

## Keep a record or copy a value

```text
r=select id,title,price from books order by id
book=r.first
another=r.next
name=book[:title]
i=r.index
i++
r.index[i]
book.index
another.index
r.index
r.drop
book[:title]
book.drop
another.drop
name
```

The three positions are 1, 2 and 3. A **record** remembers a fixed row in the original result. Reading it leaves the result cursor alone. You can revisit it even after replacing or dropping the result. A record cannot navigate. Two references to the same row see each other's edits.

A **local value** such as `name` is an independent copy on the Atari. It survives dropping both records. Copy a single field at a time. Local values support printable text, signed 32-bit integers and NULL copied from a field. Use `i++` or `i--` to change an integer. You can display decimal prices directly and assign them to record fields. Copying a real or BLOB field into a local variable is unsupported.

### Choose columns and bind values

```text
r=select title,price from books order by id
field="title"
r[field]
r['title']
r["title"]
r[:title]
r[:price,:title,:price]
r.drop
```

Inside brackets, `:title` names a column literally. Bare `field` reads the column name stored in a local variable. You can repeat a column for display. Use distinct aliases in a query if two output columns have the same label.

Inside SQL, `:name` supplies the **value** of a local variable. Leave the placeholder unquoted. Use single quotes for SQL text constants.

```text
surname="Brown"
select id,first_name from authors where last_name=:surname
writer=1
select count(*) as total from books where author=:writer
```

In the example data, Dan Brown has ID 1 and six books. Bind parameters for values, not table or column names.

## Books and authors

The [seed](../examples/atari/books.sql) contains 100 books and 60 author credits from a [local copy](../examples/atari/books.csv) of [Paul Baumgarten’s CSV](https://github.com/paulbaumgarten/data-sets/blob/master/books.csv). Four missing credits share the Unknown record. Conn and Hal Iggulden share one credit.

| Table | Fields |
|---|---|
| `books` | `id`, `title`, `author`, `release_date`, `available`, `notes`, `ISBN`, `publisher`, `price` |
| `authors` | `id`, `first_name`, `last_name` |

`books.author` holds an integer pointing to `authors.id`. Join the tables to see names. ISBN is text. Dates use YYYY-MM-DD. Availability is 1 or 0. The seed fixes five unavailable books. Price is the numeric RRP. Titles omit trailing # marks found in the CSV. Notes are sample comments of at most 256 bytes.

```text
catalog=select title,first_name,last_name from books b join authors a on b.author=a.id order by b.id
catalog.index[11]
catalog.drop
select first_name,last_name,count(*) as books from authors a join books b on b.author=a.id group by a.id order by books desc limit 5
```

Expect `Deception Point, Dan, Brown` at position 11. To correct a name for every linked book, edit the author record. To reassign one book, edit its `author` field using an existing author ID. The console enforces foreign keys.

## Edit records and save changes

**Practice on a disposable copy.** You can try the following edits in read-only mode. The first two rows change in the named result only.

```text
books=select title,price from books order by id
book=books.first
books[:title,:price]="Reader's choice", 1.23
books.next['title']="A \"quoted\" title"
books.previous[:title,:price]
book[:title]
select title,price from books where id=1
```

The record displays the edited title. The separate SELECT still reads the original stored title. To abandon these edits, use `book.drop` and then `books.drop` instead of saving. Make sure no other record references are keeping the result alive.

To persist the changes in write mode, continue with these commands.

```text
books.save
books.save_all
books.save_all
```

Expect `Saved 1`, `Saved 1`, then `Saved 0`. The first save writes the current row. The second writes the remaining changed row. There is nothing left to write on the third call.

- Supply one value per selected column. Use strings, integers, decimals, NULL or local values. A failed edit leaves the cursor and fields unchanged.
- In console assignments, both `'O''Brien'` and `'O\'Brien'` produce `O'Brien`. Escape a double quote with `\"` inside double quotes. Use `\\` for a literal backslash. In SQL text, double the single quote.
- For saving, select plain column names or `*` directly from one table with a single INTEGER primary key. You may omit that key from the displayed columns. Its value is fixed. Simple WHERE, ORDER BY and LIMIT clauses work. Direct columns can use AS aliases. For two tables, see [joined edits](#save-changes-through-a-join).
- Saving checks the stored fields returned by the original query. A conflict, deleted row or failed constraint rolls back that save and keeps the edits available. Unselected fields are outside the comparison. Note your intended changes before requerying. A new query also refreshes sorting and filtering.

### Save changes through a join

Use a fresh query on the updated server. Before restarting or replacing an older result, write down any unsaved values you want to keep. Old results cannot acquire the new source keys.

On a disposable copy, try changing a price while viewing the author. Each line is one command.

```text
books=select b.title,b.price,a.first_name,a.last_name from books b join authors a on b.author=a.id order by b.id
books.index[11]
books[:price]=12.99
books.save
select price from books where id=11
```

The price belongs to the book, so this updates only that book. The manager tracks both IDs even though neither appears on screen. The final query should return 12.99. The example uses row 11 because it corresponds to ID 11 in the unfiltered seed ordered by ID.

**An author is shared.** If you change an author's surname, the change affects every book linked to that author. The next example changes two tables, verifies the shared name on another row, then restores the name. Use the seeded disposable database only.

```text
titles=select b.price,a.last_name from books b join authors a on b.author=a.id where a.id=1 order by b.id
titles.first[:price,:last_name]=9.50,"Example"
titles.save
titles.next[:last_name]
titles[:last_name]="Brown"
titles.save
titles.first[:last_name]
titles.drop
```

Each save commits both tables together if both have changes. The count in `Saved 1` refers to the edited result row. The first book's price stays at 9.50. Other appearances of the same author in **this result** refresh after a successful save. Other named queries keep their own snapshots.

- Pending edits are per result row. If two rows give the same author two different surnames, saving fails with `Conflicting edits to shared field`. Use `.all` to review them. Set the conflicting fields to the same value or restore one to its previous value, then retry. Identical edits to a shared field are written once.
- A failed constraint or a changed relationship rolls back the entire save. Pending values remain available. A save on one row preserves unrelated edits on other rows.
- Use two distinct tables, each with one INTEGER primary key, and a simple equality such as `join authors a on b.author=a.id`. Qualify both sides when possible. A unique name also works, as in `from books join authors on author=authors.id`. Table aliases, direct column aliases with AS, `b.*`, `a.*`, simple filters, sorting and limits are supported. Give duplicate output labels distinct aliases.
- Primary keys and columns used to join the two tables are fixed in this result. To change which author a book references, query `books` alone. For a self-join, outer join, more than two tables, a calculated column, grouping or DISTINCT, use a separate direct query for edits. Unsupported result shapes can still be browsed.

### Direct SQL writes and transactions

**SQL INSERT, UPDATE and DELETE run immediately.** Outside an explicit transaction they commit without `.save`. Use a WHERE clause to limit the affected rows. To practice safely in disposable write mode, submit the following lines one at a time.

```text
begin
update books set available=0 where id=42
sql.rows_affected
rollback
```

Replace `rollback` with `commit` only when you want to keep the transaction. A Q: SAVE on another connection leaves SQL Manager results unchanged. [Q: RELOAD](../qhandler/README.md#reload-a-query) refreshes only its own CIO channel. The [XIO 74 parameter examples](../qhandler/README.md#bind-sql-parameters) also run in BASIC on Q:. They do not change SQL Manager syntax. In SQL Manager, keep any edits you need before replacing a result. Requery to see committed changes and resolve any stale-value conflicts before retrying a save. Finish a transaction before using `.save`, `.save_all` or switching databases. SQL rollback does not discard pending in-memory edits. Rerun a SELECT to see changes from direct SQL.

## Manage databases

Creating and deleting named databases requires write mode and a [configured private catalog](../examples/atari/console.md#disposable-write-tests). Use lowercase names of 1–16 letters, digits or underscores starting with a letter. There is room for 16 managed databases. CREATE counts every fuji-*.db directory entry ignoring ASCII case, including locked or unusable entries missing from LIST. The names demo, books and archive are reserved. The service skips case collisions, unsafe links and files used as configured aliases.

First run `show databases`. Continue only if `scratch` is unused. If creation fails, stop and check the error before proceeding. Check `sql.database` before writing to ensure the switch succeeded.

```text
create database scratch
use scratch
sql.database
create table log(id integer primary key, message text)
insert into log(message) values ('test')
sql.last_insert_id
select * from log
use demo
```

Switching databases keeps existing results. To save edits, return to the database that produced the result. A schema change requires a fresh query before saving.

To delete only the scratch database you just created, type `drop database scratch`. At the separate confirmation prompt, type uppercase `YES` and press RETURN. Any other answer cancels. **Deletion is permanent.** The manager protects the active database, `demo`, unrelated files and databases with live results or records. Release dependent variables with `.drop` first. A Q channel using the same managed database also blocks deletion. Close every such channel. Conversely, a selected SQL Manager database or retained result blocks Q deletion, even if you switch databases after creating the result. A catalog listing alone does not block deletion.

### Operator access changes on FujiNet-PC

In the matching Atari PC WebUI enable experimental features and select **Manage** under **SQL Databases**. Set a Device Password first on a trusted private network. Without one, anyone who can reach FujiNet can change settings and permanently delete databases. The checkbox for experimental features only changes visibility.

On a database-enabled Linux build, use a dedicated existing owner-only directory outside the SD and web trees. Save the absolute path and desired service settings together. Review startup overrides and the effective values. Enabling, disabling or changing directories requires a manual restart with the same config. Files stay where they are. A pending disable pauses access. The settings companion is the INI path followed by `.sql`. Keep both private and together. An absent companion restores legacy startup behavior.

The per-database menu controls the maximum application access. Q managed access, Q catalog commands and SQL Manager disposable mode still have their own gates. **Read only** allows queries while blocking writes. **Disabled** prevents opening the database. **Read/write** permits writes only after an appropriate open. Existing read-only sessions stay read-only. Select the database again after an increase. Demo and archive aliases keep their existing rules. WAL, locked or unsafe files can be absent from the list. Absence never proves a file is gone.

If a change conflicts with unsaved edits or a transaction, finish or abandon that work deliberately, then retry. Force discards affected edits and rolls back uncommitted work. A forced change cannot resolve an unknown commit. Confirm the original operation outcome first. After invalidation reopen the database and run a fresh query. Refresh **Recent operations** after a disconnect before submitting another change. If the outcome is uncertain, stop writes and check the actual settings and database state with the operator.

### Create, rename or drop from the browser

The home widget lists logical names, main file bytes, effective access and ordinary table counts. A dash means unknown. Databases containing virtual tables have no count because SQLite may misidentify their supporting tables. The list can be incomplete.

On **SQL Administration**, choose **Create Database** with a name beginning with a lowercase letter and containing up to 16 lowercase letters, digits or underscores. New identities use read/write under the application gates. Import is unavailable. **Rename** keeps the file and its access rule. **Drop** requires typing the current name and permanently removes the file and rule. Make a separate backup first. Use a private Linux directory with no external writers.

Close all affected sessions first, even clean ones. If you confirm forced closure, edits may be lost even if a later disk operation fails. A conflict may require another review if the work changed. After a crash, restart with the same config and storage. If blocked by damaged settings, preserve the database directory, INI, .sql, .sql.intent and any temporary files together. Do not clear them to unlock the service.

When an Atari Q: program is active, schedule browser changes between operations where possible. Even a change to another database can briefly interrupt communication. A failed write may already have committed. In the Q: program check META 4,7 before closing. If the outcome is 4 (unknown), verify the stored value independently before deciding what to do. Avoid automatic retries of the SQL statement.

## Check what happened

Read these immediately after the relevant SQL or database management command. Another SQL command replaces the information. For navigation, edits and saves, use the displayed message and the result's `.errors` property.

| Command | Meaning |
|---|---|
| `sql.statement` | Most recent SQL or management request |
| `sql.success` | 1 for success, 0 for failure or no request yet |
| `sql.errors` / `sql.error_code` | Diagnostic text and numeric code |
| `sql.rows_affected` | Direct changes from INSERT, UPDATE or DELETE, otherwise NULL |
| `sql.last_insert_id` | Row ID when known for that insert, otherwise NULL |
| `sql.elapsed_ms` | Server processing time in milliseconds |
| `sql.database` | Currently selected database |

A displayed `NULL` means a missing value. Empty text displays as `""`. The console escapes commas, quotes and backslashes so you can distinguish values in a list. For example, `Code\,The` contains a literal comma. Other nonprintable or non-ASCII bytes appear as `\xHH`. Binary fields show their byte length.

## Troubleshooting

| Symptom | What to do |
|---|---|
| `No console on $79` | Verify the database-enabled build, one server on the correct hub and an existing file in `FUJINET_CONSOLE_DB`. The original Hello demo can work with only `FUJINET_DEMO_DB`. Start the server with the console path and type `reconnect`. |
| Read only after enabling writes | In the shell that launches the server, set `FUJINET_CONSOLE_WRITES=disposable` and use an absolute console path ending in `books-demo.db`. Restart the process. Resetting Altirra alone cannot change its environment. |
| Offline after inactivity | The session expires after ten idle minutes. Use `reconnect` and rerun your queries. |
| Outcome unknown | Check the stored data after reconnecting before repeating any write. A lost response can follow a successful commit. |
| Update firmware message | Use the current PC build and matching [console.xex](../examples/xex/console.xex). |
| Unknown or ambiguous column | Check `.columns`, capitalization and duplicate labels. Give duplicate columns distinct SQL aliases for display. |
| Index out of range | Check `.count` and `.index`. Positions start at 1. An empty result has no current record. |
| Too many results | Use `variables` and drop unused results and records. Even a standalone SELECT needs a free result slot. |
| Conflicting edits to shared field | Review the affected rows with `.all` and reconcile the shared values before retrying. |
| Cannot save a result | Check write mode, active database and open transactions. Try a direct query such as `r=select id,title from books order by id`. |
| Input or request too long | Shorten the command, selected labels or bound values. The input and wire limits differ. |
| Query interrupted | Narrow the query with WHERE or LIMIT. ESC and server work limits can both interrupt execution. |

## Practical limits

| Resource | Limit |
|---|---|
| Commands | One statement per submission, 384 input bytes, 512 request bytes including names and parameters |
| Variables | 16 names, up to 16 characters each. Start with a letter or underscore. Reserve `help`, `history`, `variables`, `sql` and `reconnect`. |
| Local values | 96 printable text bytes or an integer from −2,147,483,648 to 2,147,483,647. Larger integers can still be displayed. |
| Results | 8 snapshots including temporary displays. Each supports 4,096 rows and 16 columns. Labels share 256 bytes including terminators. |
| Data | 4,096 bytes per field, 8,192 bytes per encoded row and 4 MiB total snapshot storage including offsets |
| Edits | 256 KiB per snapshot for encoded edited rows and saved copies |
| Query work | Approximately 2 seconds or 2 million SQLite virtual machine operations, checked periodically |

Named queries must return rows or a result with column labels and zero rows. The console restricts SQLite features including ATTACH, extension loading, writable PRAGMAs, virtual tables, triggers and writes with RETURNING. Use `describe` or the supported inspection pragmas `table_info`, `index_list` and read-only `user_version`.

[Setup and build instructions](../examples/atari/console.md) · [Reference executables](../examples/xex/README.md) · [Technical protocol](fujinet-protocol.md)

## When an administrator changes a table

Finish edits, close transactions and let pending writes finish before using the WebUI. In SQL Databases choose **Manage**, select a managed name and open a table or create one. Review **Preview SQL** before applying. Dropping a table removes its rows. Dropping a column loses those values. Type the exact requested name. **Force and discard** can lose other users’ pending work even if the change later fails.

A clean result still shows the old data after a schema change. Run the query again before editing. Reopen the database if a forced operation closed the channel. A stale save can fail even when the replacement table looks identical. A busy administrator can also interrupt access to a different database. After a failed Q write check `META 4,7` and verify the stored effect before resubmitting. An unknown outcome can mean the change already happened.

### Changing a managed table from the PC WebUI

Open SQL Administration. If storage is disabled choose **Configure Database Storage**. Use an existing dedicated owner-only directory outside SD and web files. Enable the service, save, then restart the firmware when requested. Q permissions control application access. Startup aliases such as books and demo remain configured at startup.

Choose a managed database and a supported table, then **Edit definition**. Combine changes and select **Validate changes**. Review the generated definition and invalid records, then type the table name to apply. A default never fills old NULLs. For example, TEXT '07' fails canonical integer conversion. Inspect the individual record with ordinary SQL first. If the intended value really is seven, use a targeted correction such as `UPDATE items SET quantity='7' WHERE id=42 AND quantity='07'` and validate again. Preserve significant leading zeros as text. Force discards affected edits and transactions and cannot fix invalid values. Resolve outstanding receipts first. Query again before editing stale results.

[Storage setup](images/m10d2/setup.png) · [Permissions](images/m10d2/permissions-mobile.png) · [Restart](images/m10d2/restart.png) · [Validation](images/m10d2/validated.png) · [Diagnostics](images/m10d2/diagnostics-mobile.png) · [After apply](images/m10d2/modified.png)

For a fresh install see [PC quick start](q-m10e-quickstart.md). WebUI definition changes have a 4096-row limit, falling to 512 with an explicit index or proposed UNIQUE group. These limits do not cap ordinary SQL index size. The entire source database must fit in 256 KiB. Use Revalidate if the 30-second preview window ends. Confirm the exact table name again. From SQL Administration open Recent operations and View validation to recover a retained report. Only eight results survive in memory. After a forced target rollback, select the database that produced your unrelated result before saving it.

## Preview a CSV in SQL Administration

On Linux Atari PC with SQL enabled, open **Manage** from SQL Databases or visit `/sql-admin`. Set a Device Password on trusted private networks. If necessary, select **Configure Database Storage**, enable the service, save an existing private directory owned by the firmware account with mode 0700, then restart with the same configuration. The file system needs anonymous temporary files and free space for your file plus 16 MiB.

Choose a nonempty CSV up to the configured CSV upload limit (1–512 MiB, default 256 MiB), then **Upload for preview**. Wait for the finalized message. Choose the encoding, separator, heading and NULL options, then **Preview**. Check the original headings alongside suggested names and types. An ambiguous separator needs manual review. Use **Repreview** to try other settings on the same file. Quoted text stays text for NULL matching. A scan checks CSV structure throughout, displays up to ten rows and suggests types from up to 100. No rows are imported.

Select **Cancel / release** when done. Only one transfer can be active. Reloading requires a new selection. If an interruption leaves the slot busy, wait five idle minutes for release. Files also expire after two hours total. Restore the default upload limit before downgrading firmware. See [current transfer limits](q-m11a-3-stage1.md). Restart discards them. See [limits and recovery](q-m11a-2.md).

### Large database definitions in the WebUI

The schema page can describe up to 64 tables or views and 1024 columns across the database. The complete description must fit 64 KiB and the database must fit 8 MiB for inspection. Other object and work limits still apply. The Atari result column limit is separate. Select specific columns when a table is wider than a client result.
