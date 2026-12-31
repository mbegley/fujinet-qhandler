# M10d-2 production design and validation

## Design before promotion

Use the existing schema POST, preview/apply tickets, admin mailbox and eight outcomes. A structured rebuild supplies complete canonical before and after CREATE definitions for one existing table. Regenerate both with the existing strict generator. Require byte equality with stored source SQL, same ordered column names, at most eight columns of INTEGER/REAL/TEXT/BLOB/NUMERIC, typed constant defaults, required flags, one comparison CHECK per column, one simple UNIQUE group and optional INTEGER primary key. Refuse key changes that cannot retain every rowid. Allow independent ordinary tables. Reject FK participation on either side, triggers, views, virtual or generated objects and unknown target clauses. Preserve one canonical explicit index or refuse. No raw SQL, inferred deletion or cascade.

Validate on the same worker with a read-only main connection and bounded disposable memory TEMP table. Use identical conversion and verification when executing under BEGIN IMMEDIATE. Compare rowid, storage class and exact values after affinity. Always preserve unchanged classes. Test all NULL, signed INTEGER, REAL, TEXT, BLOB pairs in 00094, canonical decimal and general shortest round-trip with real marker, signed zero, subnormal, 2^53, int64 edges, malformed spellings and NUMERIC coercion. No text/blob interchange. Report bounded invalid rows, first 20 locators and value previews via protected per-ID responses only. Bind expiration to revision, file, cookie, schema and exact draft. Recheck under lock. Never retain a lock across user review.

Promote worker and target reservation, remove controller and fault injection from the shipping link. Preserve conflict consent and receipt checks. Publish progress and accept scoped cancellation via a small synchronized active snapshot. Serialize cancellation with commit admission. Yield after 16 rows without holding the service mutex or reentering SQLite callbacks. Keep direct operations unchanged. Retain 4096 rows (512 indexed), 4096-byte rows, 256 KiB input, 4 KiB pages, 256-page output, 128 KiB requested cache, 8 MiB reserve floor, two million VM instruction estimate, 25 ms cooperative slice, ten seconds total and 2048-byte requests pending measurement. Keep rollback outside the timeout. OS stalls remain unbounded.

## Implementation and operating boundary

Firmware c2564b85ec66f904d5b47933b6ede0edae3fb8ca plus local changes, private bb203ee. Mike approved the bounded production design. PC Atari only, database option off by default. No native protocol or resident changes. Use [the guide and screenshots](sql-manager.md#changing-a-managed-table-from-the-pc-webui). Reproduced generic invalid with mode 0755. New settings results distinguish absolute paths, missing directories, noncanonical paths, private ownership/mode, access and overlap. Tested five actual rejections with no companion created. Chromium followed the shortcut by keyboard at 390 px, kept the rejected draft, corrected it, checked restart on reload and used the managed catalog after restarting the isolated child. Verified batch apply and reload, hostile markup displayed as text, 22 failures with bounded details and narrow layout. Existing home, admin, schema, OFF and password checks passed. Startup aliases remain separate.

The API extends POST /api/v1/sql/schema with operation {kind:"rebuild",table,before,after}. Each definition is the existing complete createTable object, foreign null. Keep names and order fixed. Direct ADD, RENAME and named DROP stay separate. Exact SQL equality, 128 schema objects, 8192-byte SQLite length/SQL limits, 16 SQLite columns, and a 2048-byte wire ceiling can rule out even an eight-field draft. Use one canonical single-column ASC/DESC explicit index at most. No composite primary key or foreign-key participation in the editor. Independent tables survive. Reject database-wide views, triggers and virtual tables. The server regenerates SQL. Preliminary validation uses a read-only main database and memory TEMP destination. No lock spans confirmation. Apply requires exact table name, a separate ID and an unexpired 30-second ticket bound to the draft, revision, identity, cookie and stored schema fingerprint. Recheck under BEGIN IMMEDIATE, copy and verify rowids/classes/bytes, transactionally replace and recreate the index, check exact schema, version, integrity, foreign keys and file identity. Refuse a moved file or ambiguous catalog. The canonical name reservation depends on the existing exclusive private root, alias checks and single-link policy. External filesystem writers remain unsupported.

Keep one worker, one administration job, eight volatile outcomes. GET /api/v1/sql/schema/<id> reports pending progress or the result. An absent or evicted ID can also return pending. Reconcile independently on timeout, loss or restart. POST {action:"cancel",id} requests cancellation before commit. A 202 requires polling for the outcome. A 409 can indicate that commit already started. Reconnect through the job URL. D1 origin, password, X-FujiNet-SQL and no-store rules continue. No automatic resubmission. A separate activity-sensitive 30-second Force token can discard edits, uploads and transactions even if later checks fail. Reconcile unresolved receipts first. Uncertain cleanup fences the store.

### Values

The matrix in 00094 §1 applies to changes of affinity. Unchanged columns and NUMERIC require the actual class and exact value after insertion. Preserve allowed NULL. No conversion between BLOB and TEXT or numbers. Canonical INTEGER uses signed base-ten int64 without plus, padding or redundant zeros. REAL uses C++ locale-independent shortest to_chars with .0 appended when there is no decimal or exponent. Parsing must reproduce the spelling and readback must match double bits. REAL to INTEGER rejects negative zero, fractions, nonfinite and overflow. 9007199254740994 converts exactly to REAL and 9007199254740993 fails. TEXT '1' can become INTEGER, '1.0' REAL, and '01' neither. 130 checks across five destination affinities exercise extremes, signed zero, subnormal, infinity, NaN text, NUL, invalid UTF-8 and binary input against the linked SQLite. No separate locale installation or stored NaN claim.

A scan counts invalid rows once and groups detected reasons. Some rows cannot be inserted to check further constraints. The first diagnostic for each of at most 20 offending rowids carries a bounded byte preview, with hex escapes for binary/control bytes. Table-level SQLite CHECK/UNIQUE errors name the table. Complete means the scan reached the end. Tested 25 invalid rows, two CHECK violations plus a duplicate and NULL, a 4096-byte blob causing an incomplete scan, hostile text, changed data after preview, stale schema, an inbound cascade, extreme rowids, untouched independent rows, future defaults and replay. Force after a new NULL discarded one edit, returned constraint and retained the NULL and old schema.

### Resources and recovery

Retained the design limits. The free-space floor is a conservative admission test. Input, replacement, rollback journal, TEMP and SQLite allocations overlap. An OS stall can exceed a slice or the total deadline. Cache size is a request. No measured basis yet for higher limits. The main file must be nonsparse UTF-8 DELETE journal. More than 4096 rows or 512 indexed rows refused. Actual HTTP apply samples follow. RSS, descriptors and file sizes were polled and can miss brief peaks.

| Rows | Source bytes | Observed main / journal bytes | RSS KiB / FDs | HTTP ms |
|---|---:|---:|---:|---:|
|4096|65536|126976 / 12824|13144 / 9|47.37|
|512 indexed|28672|40960 / 21032|13348 / 9|76.75|

A separate measurement link wrapped finish to read existing counters. Unindexed and indexed respectively had 153100 and 28800 estimated VM instructions, 140408 and 57720 cache bytes, SQLite high water 259016 and 219704 bytes, 684 and 657 μs peak reported slices, 7523 and 18886 μs commit. SQLite memory counters cover the library, not the process. Timing excludes arbitrary OS stalls and does not guarantee latency.

Unmodified ON child tests verified old contents and integrity after mid-copy kill, shutdown, kill during journal sync, reader conflict, cancellation, journal ENOSPC, 7 MiB free and a 250 ms delayed read. A 5 ms delayed read completed. Journal sync EIO produced uncertain and independent old data. Cancellation during commit returned 409 and the change completed. Chromium cancelled during an injected storage wait and recovered a completed job after closing and reopening during sync. Expired ticket after 31 seconds, policy change and identity replacement all refused. The separate link injected NOMEM at scratch creation and errors at DROP, ALTER, index recreation and rollback. The rollback error gave uncertain. Each original was verified. These are fixture faults, with no physical disk exhaustion or power-cut claim.

### Native concurrency

Production clean UPDATE and OPEN each observed Busy in separate runs. Initial combined timing and reset expectations missed the short copy window. The isolated checks wait for copying, and reset verifies the unrelated rollback without requiring the catalog reopen to race. Dirty Q, staged uploads, transactions, lost receipt followed by K, console transaction, stale Q save, console 0303, unrelated COMMIT/edit and reset passed. D1 sector and loopback N1 worked between copying snapshots at 1296 and 2736 rows. The deliberate stall ended in limit with the old schema. The direct rollback-cookie fixture also passed.

Real ROM with 16 alternating 4096-row rebuilds completed 25 transactions, independently read 30 and passed integrity. 406 transfers had median/p95/max 1633/2597/3835 μs, seven refusals (five U, one K, one Y), recovered without duplicate effects. Loaded 48K Altirra matched all 66 frames. 62 frame timestamps fell inside 60 web job intervals including inspection and polling. 24 distinct T and nine distinct K including one K2, final price 12.5 and integrity ok. This does not erase the M10b-2a sustained failures or the M10d-1 38/39 history.

## Reproduction

Use fresh disposable roots only. F is the firmware checkout, Q the renamed sibling fujinet-qhandler, W=/tmp/m10d2 here. For the standard regression environment source build/m9b/env as in M10d-1 and set J to its W before exporting the new W. Keep the previous baselines immutable. The following are the essential PC commands, run from F with its build virtual environment and Playwright available.

```sh
for t in ON OFF; do
  cmake -S . -B "$W/$t" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug -DFN_ENABLE_DATABASE="$t"
  cmake --build "$W/$t" --parallel 12
  cmake --build "$W/$t" --target dist
  ctest --test-dir "$W/$t" --output-on-failure
done
cmake -S . -B "$W/default" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug
g++ -std=c++20 -Ilib/database -Ilib/sqlite tests/SqlConversionTests.cpp "$W/ON/lib/database/libfuji_database.a" "$W/ON/lib/sqlite/libfuji_sqlite.a" -o "$W/conversion"
"$W/conversion"
bash tests/sql_rebuild_build.sh "$W/ON" "$W/proof"
python3 -B tests/sql_rebuild.py "$W/proof"
for t in sql_schema sql_admin sql_catalog sql_advanced; do python3 -B tests/$t.py "$W/ON/dist"; done
python3 -B tests/sql_status.py "$W/ON/dist" "$W/OFF/dist" --browser
SQL_SCREENSHOTS=1 python3 -B tests/sql_advanced_browser.py "$W/ON/dist"
export PYTHONPATH="$Q/tests/q-cio-m1:$F/tests:$PYTHONPATH"
python3 -B "$Q/tests/q-m10c/sql_schema_sessions.py" "$W/ON/dist" "$F" rollback
```

Use the M10d-1 scratch setup for baseline/gate.so, space.so and failure.so. Copy tests/q-m10d2 fixtures to W, apply native.patch on top of the M10d-1 scratch native.py and copy cycle.py into native alongside QDEV.COM. For loaded Altirra reuse M10c extra.sh lifecycle with this traffic.py and cycle.py in extra, followed by capture.py. Never run a fault fixture against a live service.

```sh
cd "$W"
gcc -shared -fPIC storage.c -ldl -o storage.so
for t in faults boundaries reconnect cancel; do python3 -B "$t.py" ON/dist; done
for mode in clean open dirty partial transaction unrelated reset console devices invalid; do
  python3 -B sessions.py "$W/ON/dist" "$F" "$mode"
done
bash measure.sh
python3 -B measure.py measured
(cd native && python3 -B native.py "$W/assets" "$W/ON/dist" stress)
```

Ran the [prior gate](q-m10d-1-validation.md) scripts in W. Fresh historical replay via /tmp/m10c/history.sh, then prep.sh, tiers.sh live, run.sh core rom devices probes pinned ctest, postfault.py from postA/B, tiers.sh other, recheck.py liveA liveB, verify.sh and benchmark.py link/resident.lst coreA coreB. Used M10c recovery and policy harnesses. Both rounds passed 76 ON/75 OFF CTests, 7 core, 27 ROM, 6 device, 265 console commands, 82 guide commands, 2 disabled/admission, both mismatch directions, pinned ABI and lease, synthetic faults and D1/N1 after malformed frames. Both historical pairs include 17 legacy cases. 3596 CIO/4004 wire, 25 stored effects, Windows 338/370. Benchmark unchanged except elapsed time. Recovery 126 total, 43 fenced. No rebaseline.

Default configuration OFF. nm -C found zero sqlite3, DatabaseService or SqlStore matches in OFF. No test pace/fault strings in ON. Debug text/data/BSS ON 8154325/132952/88184 (+96566/+208/+16). OFF 6107225/111072/85432 unchanged. In a local disposable clone with source changes and platformio.local.ini copied, ran PATH="$HOME/.platformio/penv/bin:$PATH" make build and CMAKE_BUILD_PARALLEL_LEVEL=8 make atari-lwm. Default 75 passed. Q-excluded ESP RAM 117300 and flash 3470735 unchanged. Existing flash warning expected 16 MB, found 2 MB. No flash, filesystem upload, physical SIO or embedded SQL testing.

SHA-256

```text
2c2829362b97dfd66d07d40df9da1b3aa1d83f7ada93ad748517b08c84f8e1fd  ON/dist/fujinet
6e8015065ea3b6243c021c9b77471e646e0e631f25872dd70b6352c3ccfb7b60  OFF/dist/fujinet
8cbb773d10a11b8248ac4ca98c134cec54d3c8b7ef8eca1faf1ca54c2df93819  firmware.bin
4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98  QDEV.COM
f146b6c926cc1714aea0bddb066011977848737df9cb6c39f1163c0ec9662674  FujiConsole.atr
c00fa0c57e9f7a4eb74b8e754f96a9a2e4b8187d28d92cd4491bd5ff05c923cd  block.atr
2ff43c135b6d38ec3cb137166e9eb8253d32dd96205254d21c9f472b51b53012  q.atr
ef79bbf665d904f1170e054c554a4153be765778ef705c9871c9dfddd31cecd7  release.atr
6d60d6a1bffe6f7cd9863ae41dade5553416f2a3d796506ac4dc7401b33b55b6  historical diff
9c8b627f5a3acc1d340435b45546928daa62f2211a9827e80502f2aa01d0ecbe  core
d584eedc26ea2eae618b2696fd349df1a67073d70c56b52fb8aece1336d25c72  Windows
```

Still unqualified: true volume exhaustion, allocator exhaustion or hard process heap ceiling, independent VM-only and total deadline exhaustion, expiry inside a copy, precise queue timing, simultaneous unrelated dirty console handles during Force, full session idle expiry during a job and power loss. TEMP high water was not measured independently. Diagnostic counts enumerate detected causes, not every possible simultaneous violation. Keep the limits. Stop for review before M10e or import/export.

## Strict Altirra result

First A+B 25/26 exact. Original B 800-basic frame 34 repeated U (79 55 01 00 cf), giving 67 frames against 66. Strict verification stopped at the mismatch. The independent read-only comparison still confirmed all 26 integrity checks and prices. Isolated bash repeat.sh B matched 66/66. Repeated the entire matrix in freshB with the same inputs. The verifier changed only the current B output directory and kept the original expected traces. Original A plus fresh B passed **26/26**, including the independent prices (12.5 for BASIC, 7.99 elsewhere), integrity and screenshots. Aggregate 38/39 across three full rounds. No frame filtering or rebaseline. Retained original evidence under /tmp/m10d2 for local review.
