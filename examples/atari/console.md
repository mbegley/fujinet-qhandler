# Fuji SQL console for Atari

Boot [console.xex](../xex/console.xex) with the experimental FujiNet-PC device enabled. Look for **Books - read only** and the `$` prompt. Type the lines below one at a time. The Atari editor wraps long commands. RETURN submits the current logical line.

## Demo in two minutes

```text
r=select title,author from books order by id
r.count
r.columns
r.index[11]
r['title','author']
a=r['author']
i=r.index
i++
r.index[i]
a
s=select title from books where author=:a order by id
s.count
s.last
r.index
s.index
r.index[999]
r.errors
r.index
variables
s.drop
r.drop
```

Expect 100 books, `Deception Point, Brown\, Dan` at 11, and 6 matches for Brown, Dan. The failed seek leaves r at 12. The two cursors are independent. Try `select * from books order by id` to page through the longer notes. Press RETURN to continue or Q then RETURN to cancel. ESC during an outstanding query requests cooperative cancellation. Completion can win that race.

Other commands include `help`, `show tables`, `describe books`, `show databases`, `sql.errors`, `sql.statement`, `sql.success`, `sql.error_code`, `sql.elapsed_ms`, `sql.database`, `sql.rows_affected` and `sql.last_insert_id`. Use `reconnect` after a reset or ten minutes idle. It clears variables, releases snapshots and rolls back an unfinished transaction. If a transport error leaves an outcome unknown, check the data before repeating any write.

The [source CSV](books.csv) comes from [Paul Baumgarten’s data sets](https://github.com/paulbaumgarten/data-sets/blob/master/books.csv). ISBN is text, publisher is Publisher Group, and price is the numeric RRP. Dates use YYYY-MM-DD. Titles retain source punctuation except for trailing `#` characters. Five randomly selected books are unavailable. Notes are sample comments, including a paraphrased review credited in [books.sql](books.sql).

## Prepare FujiNet-PC

Use the private fork's sibling firmware checkout. Save your personal BOIP configuration outside the generated dist directory before a build. For example, from the firmware checkout with an existing known-good dist config, create a private working directory once.

```sh
mkdir -m 700 -p build/fuji-demo
cp -n build/dist/fnconfig.ini build/fuji-demo/live.ini
./build.sh -p ATARI -g -- -DFN_ENABLE_DATABASE=ON
cd build/fuji-demo
sqlite3 -bail books-demo.db < ../../../fuji/examples/atari/books.sql
```

Use a fresh books-demo.db. The script creates a new table and will fail if it already exists. For v0 alongside the console, retain the existing demo.db or prepare it once using [the original instructions](README.md). The compile option is cached. Set it to OFF to remove the database device and SQLite libraries from the PC build.

Keep one FujiNet-PC process per hub. Stop any existing launcher on that hub when it is safe to do so. Keep the Windows NetSIO hub running. Start from **build/dist** with a private config pointing to that hub.

```sh
export FUJINET_DEMO_DB="$(realpath ../fuji-demo/demo.db)"
export FUJINET_CONSOLE_DB="$(realpath ../fuji-demo/books-demo.db)"
./run-fujinet -c "$(realpath ../fuji-demo/live.ini)"
```

Omit FUJINET_DEMO_DB if using only the console. No console commands are available with only the v0 path set. Enable these services only for a trusted, single-client bus. They have no authentication. Keep both files outside web, PCLink and SD export directories.

From the firmware checkout, `wslpath -w ../fuji/examples/xex/console.xex` gives the Windows filename for Altirra's Boot Image dialog. If the display says `No console on $79`, check the enabled build, launcher environment and hub, then type `reconnect`.

## Disposable write tests

For disposable data only, add the following environment settings **before** starting the launcher. The books path must be absolute and end in books-demo.db. Changes persist. The separate management root must be a dedicated, canonical directory accessible only by its owner. Use a local Linux filesystem and a single trusted owner. The manager checks paths and file markers but does not coordinate with concurrent processes changing the directory.

```sh
export FUJINET_CONSOLE_WRITES=disposable
mkdir -m 700 -p ../fuji-demo/catalog
export FUJINET_CONSOLE_ROOT="$(realpath ../fuji-demo/catalog)"
```

The root is optional for SQL DDL and DML. Check the banner before trying writes.

```text
begin
update books set available=0 where id=42
sql.rows_affected
rollback
create database scratch
use scratch
create table log(id integer primary key, message text)
insert into log(message) values ('test')
sql.last_insert_id
select * from log
use demo
drop database scratch
```

Type uppercase YES on the separate confirmation line to delete the example scratch database. Switching keeps existing snapshots. Drop all dependent results before deleting a database. The manager protects demo, the currently selected database and unrecognized files. Managed names start with a lowercase letter, followed by lowercase letters, digits or underscores, up to 16 bytes. Maximum 16 managed databases. Unset FUJINET_CONSOLE_WRITES and FUJINET_CONSOLE_ROOT before returning to read-only use.

## Build and verify the native client

From build/fuji-demo with cc65 installed (tested with Debian 2.19-1), Python 3 on Linux, py65 1.2.0 and the enabled firmware distribution in ../dist, run the following. The second harness also needs the original demo.xex here.

```sh
example=../../../fuji/examples/atari
"$example/build-console.sh" .
cmp console.xex ../../../fuji/examples/xex/console.xex
python3 "$example/loopback.py"
python3 "$example/console_test.py"
```

The console harness runs the native client from main with a py65 OS bridge, uses a temporary database, injects lost completions and runs the original XEX before and after the console. An actual Altirra run also exercises startup, the editor and OS SIOV.

## Current limits

- Use lowercase console commands and case-sensitive identifiers. SQL keyword case is free. Use single quotes for SQL strings and double quotes for local strings. Bind locals as `:name`. The editor accepts one logical line, up to roughly three screen lines including the prompt. Short aliases help.
- Sixteen symbols, names up to 16 characters. Local text holds 96 printable ASCII bytes. Local integers are checked signed 32-bit. Remote integers and real values display as decimal text. BLOBs show their length. Nonprintable and non-ASCII data bytes display as hexadecimal escapes. NULL and empty text are distinct. Duplicate labels require AS aliases for field lookup.
- Eight snapshots including the transient display slot. A full registry needs a drop before another standalone SELECT. Each snapshot has at most 4096 rows and 16 columns. Labels including terminators share 256 bytes. Values are limited to 4096 bytes and encoded rows to 8192 bytes. The combined file spool and offsets are limited to 4 MiB. SQLite itself uses additional memory.
- One SQL statement per submission. Named assignments must return rows. No ATTACH, external extensions, writable PRAGMAs, virtual tables, triggers or DML RETURNING. Supported inspection pragmas include table_info, index_list and reading user_version. See the [wire contract](../../docs/fujinet-protocol.md).
