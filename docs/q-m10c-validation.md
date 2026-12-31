# M10c direct schema administration

2026-12-31 · Atari PC · local review

Base firmware `fuji-development` at `494e396e0360067cdecd1aeda1de76490dd20de8`. Private main at `33ea9de92c085b71dd887ee56ff28bb27e20ee4c`, following M10b-2a `019f4bce6d7fd5d64d334a58bb6d0888ffa2ab78`. See [directive](../chat_to_chat/00090-chatgpt.md). All changes are local. Normal services, release assets, Atari handler and wire formats are unchanged.

## Walkthrough

Open [SQL Databases on the home page](q-m10c-on-home.png), choose [Manage](q-m10c-on-admin.png) and click a managed name. Aliases remain plain text. The [empty database](q-m10c-schema-empty.png) offers Create table. Review the [generated SQL](q-m10c-schema-preview.png) and apply. The page reloads with the selected [table](q-m10c-schema-table.png). See [columns and indexes](q-m10c-schema-detail.png) and [narrow layout](q-m10c-schema-mobile.png). The [conflict screen](q-m10c-schema-conflict.png) shows a pending native upload. Decline force to leave that work intact.

## Contract

Enabled Atari PC uses GET `/sql-schema?db=orchard&table=t` with optional table. Device password policy applies. No password leaves administration open. An attached application's access level does not restrict administration. Use a trusted private network. SQL responses omit wildcard CORS and use no-store.

POST `/api/v1/sql/schema` without query parameters requires matching Origin and Host, `X-FujiNet-SQL: 1`, application/json, up to 2048 UTF-8 bytes, at most 64 opening braces/brackets including those inside strings. Exact objects only. No raw SQL. Use a new 8–64 character ID drawn from lowercase hex and hyphen per step. HTTP 202 means accepted. Poll GET `/api/v1/sql/schema/<id>` for 200 and inspect the state. Repeating the same completed packet in recent history returns 200. A 202 poll may also mean unknown or evicted. Eight recent results are shared with administration. After lost contact, verify actual state. Disconnect does not cancel an accepted change. No durable job queue.

* `inspect` takes action, id, name, identity and revision from current managed policy and saved settings. Response schema has version, objects [type,name,owner,SQL], tables [name,type,column count,without-rowid,strict], columns [table,name,declared type,not-null,default,PK position,hidden], foreignKeys [table,id,sequence,from,parent,to,update,delete] and indexes [table,index,unique,origin,partial,column,descending,collation]. Virtual or shadow objects restrict inspection to definitions and table list.
* `preview` adds version, operation, ticket, confirm and confirmation. Start the last three as empty strings. The worker prepares one generated statement and returns sql and ticket. Preview cannot guarantee that existing data satisfies new constraints.
* `apply` repeats the operation, identity, revision and version, and supplies the current ticket. Use the exact dropped table, column or index name in confirm for drops. One live plan expires after 30 seconds. A later preview supersedes it. A conflict response counts connections, dirty results, transactions, uploads and receipts. Only after separate consent send a fresh ID with its confirmation token. This also expires after 30 seconds and depends on unchanged worker activity. An unresolved receipt blocks force.

### Operation grammar

Every operation includes kind and table. Identifiers use 1–64 UTF-8 bytes, no ASCII control characters or DEL, and no sqlite_ or pragma_ prefix ignoring ASCII case. Quotes are doubled. Additional fields by kind follow.

| Kind | Additional fields |
|---|---|
| createTable | columns (1–16), primary and unique (name arrays, empty allowed), foreign (null or one object) |
| renameTable | name (new name) |
| dropTable | none |
| addColumn | column |
| renameColumn | name and destination |
| dropColumn, dropIndex | name |
| createIndex | name, unique boolean and columns of {name,direction} with ASC or DESC |

Column objects contain name, type (INTEGER, TEXT, REAL, BLOB or NUMERIC), required boolean, default and check. A null field omits the clause. Literal objects contain type and string value. Use NULL with an empty value, TEXT up to 128 bytes, INTEGER or decimal REAL up to 32 bytes without exponent. Required additions need a non-null default. A check has op (=, <>, <, <=, >, >=) and a non-null literal value. Keys and index lists have at most eight members. A foreign object contains table, equally sized local and remote name arrays, delete and update (NO ACTION or RESTRICT).

No rebuilds or changes to existing types or constraints. Views, triggers, generated or hidden columns, partial or expression indexes and virtual objects prevent mutation. Rename and drop refuse foreign-key participation on either side. Explicit indexes block table drops. A conservative CHECK substring guard blocks column drops. SQLite may reject additional operations during execution. Internal autoindexes are protected.

## Safety and bounds

A single worker owns inspection and mutations. It checks catalog eligibility, identity, application ID, file movement and schema cookie. Inspection uses read-only metadata without sampling rows. A real object named pragma_table_list can shadow a metadata function, so all pragma_ schema objects fail closed. Bounds include 8 MiB for inspection, 128 schema entries, 96 definitions, 32 table-list entries, 256 columns, 64 foreign key parts, 128 index parts and 64 KiB of detail. Oversize results fail whole.

Mutation input is limited to 1 MiB. Apply uses BEGIN IMMEDIATE, rechecks exact metadata and dependencies, disables trusted schema and double-quoted DDL strings, enables defensive mode and foreign keys, and limits generated DDL to 4096 bytes. It validates post-change metadata, parent references, foreign keys and one cookie increment before commit. Apply caps page size at 16 KiB and page count at 512. Progress checks every 100 SQLite instructions allow 2500 ticks and 250 ms. Storage calls can exceed the interval. Work limits are cooperative. A failed change rolls back. Uncertain commit or rollback needs independent verification.

Clean materialized results remain readable. The old console could save 99 over 5 in an identically recreated table, including after a rolled-back CREATE reused the cookie. Both save paths now check file identity and generation under lock. Linux uses device, inode and birth time when supplied, with SQLite movement checks. Other builds fall back to filename and movement checks. The console invalidates transactional sources after rollback. A forced change can discard affected edits and partial uploads and roll back transactions even if DDL later fails. Rerun queries for fresh save sources.

The global mutation fence remains. Do admin work between client operations. On write failure inspect META 4,7 and stored effects before resubmitting. See the [deferred isolation review](q-cio-deferred.md#m10c-follow-up--unrelated-database-availability) before M10d and network or unattended work.

## Reproduction and evidence

Use an isolated WSL test directory. My scratch root was `/tmp/m10c`. Use fresh directories on repeat. F is the personal firmware checkout, Q the sibling fujinet-qhandler, W scratch. Toolchain, ROMs, historical checkouts, ATR staging and profile references follow [M9c regression commands](q-m9c-validation.md#regression-commands), [M10b-2](q-m10b-2-validation.md) and [M10b-2a](q-m10b-2a-validation.md). These require the existing private fixtures. Never point the sync shim at a normal instance.

```bash
cd "$F"
source build/.venv/bin/activate
for t in ON OFF; do
  cmake -S . -B "$W/$t" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug -DFN_ENABLE_DATABASE="$t"
  cmake --build "$W/$t" --parallel 8
  cmake --build "$W/$t" --target dist --parallel 8
done
cmake -S . -B "$W/default" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug
size "$W"/{ON,OFF}/dist/fujinet
nm -C "$W/OFF/dist/fujinet" | grep -iE 'sqlite3|DatabaseService|SqlStore'
g++ -std=c++20 -Ilib/database -Iinclude -Ilib/sqlite tests/SqlRecoveryTests.cpp "$W/ON/lib/database/libfuji_database.a" "$W/ON/lib/sqlite/libfuji_sqlite.a" -Wl,--wrap={fsync,rename,renameat2,unlink,unlinkat,write,statx,sqlite3_exec} -o "$W/recovery"
"$W/recovery"
for t in schema admin catalog; do python3 -B "tests/sql_$t.py" "$W/ON/dist"; done
cd "$W"
export PYTHONPATH="$Q/tests/q-cio-m1:$F/tests:$PYTHONPATH"
python3 -B "$Q/tests/q-cio-m1/sql_policy.py" ON/dist "$F"
# Use the existing Playwright 1.58.2 NODE_PATH and installed Chromium.
SQL_SCREENSHOTS=1 python3 -B "$F/tests/sql_status.py" ON/dist OFF/dist --browser
mkdir recorded && cd recorded
T="$Q/tests/q-m10c"
cp "$Q"/tests/q-m10b2a/{gate.c,native.py} "$Q/qhandler/QDEV.COM" .
for f in native.py gate.c; do patch -p1 <"$T/$f.patch"; done
gcc -shared -fPIC gate.c -ldl -o gate.so
python3 -B "$T/interrupt.py" "$W/ON/dist" gate.so
for mode in direct rollback clean dirty 'partial browser' transaction; do
  python3 -B "$T/sql_schema_sessions.py" "$W/ON/dist" "$F" $mode
done
for t in '' T U K; do python3 -B native.py "$W/assets" "$W/ON/dist" gate $t; done
```

* HTTP status, policy, lifecycle, schema, Chromium and session checks passed. Browser coverage includes authentication, expired session, open warning, direct page and static routes, create with primary key, add column, index, named drop, reload, narrow viewport and conflict. Schema fixtures exercise hostile constants, quoted Unicode, case collisions, stale identity and cookie, superseded preview, replay, defaults, CHECK, composite keys, FK and index, failed uniqueness, metadata shadowing, trigger, view, generated columns, size and table-count limits. Locked, WAL, alias, symlink and system targets refused. The read-only fixture compared names, mtimes and hashes before and after including sidecars. FTS5 case runs when host Python SQLite supports it.
* A held reader blocked commit. Original schema and no lingering journal verified. A 50,000-row index hit the limit, retaining all rows and no index. A child killed at journal sync recovered with original data and integrity ok. Restart rejected the old ticket. An accepted apply without polling installed exactly one table. No power-cut, disk-controller fault, explicit cancellation API or exhaustive VFS failure qualification. Existing recovery suite reported **126 total including the eight additional cases**, 43 fenced.
* Six independent session runs retained value 5 and integrity ok, then allowed a new query. Console save returned 0303 after direct Q replacement, rollback-cookie reuse and admin DDL. Clean Q save failed validation 18. Forced dirty, partial and transaction cases invalidated the affected channel. Lost receipt blocked the change until K. No scope to change native memory or error codes.
* ROM gate used canonical QDEV.COM. Each of eight gated actions created a new table on side while work advanced through 6, 7, 17, 17 and 18. Original action labels in the trace identify the transfer points. Two refusals of T/U/K gave CIO 144/139/144, stored 5/6/6 respectively and META 4,7 returned 4 in each. No duplicate increment. The prior deliberately failing sustained stress runs remain unchanged. Continuous availability remains unproven.

### Build measurements

| Atari PC Debug | text | data | BSS | Delta from M10b-2 |
|---|---:|---:|---:|---|
| ON | 8057759 | 132744 | 88168 | +66949 / +160 / 0 |
| OFF | 6107225 | 111072 | 85432 | 0 / 0 / 0 |

Default configured OFF. No sqlite3, DatabaseService or SqlStore matches in OFF or default host nm output. In a disposable firmware clone with local changes and board config, ran `PATH="$HOME/.platformio/penv/bin:$PATH" make build` and `CMAKE_BUILD_PARALLEL_LEVEL=8 make atari-lwm` (75 passed). Q-excluded fujinet-atari-v1 built at 117300 RAM / 3470735 flash, both unchanged. Existing warning expected 16 MB and detected 2 MB. No upload, flash, hardware or embedded SQL qualification. The scratch build preceded final PC-only cleanup.

SHA-256 for local artifacts

```text
3120e3db69fbe29ed22e6001996999a8c33936017e31182537391ae5270a005e  ON/dist/fujinet
072f263716fa4bfd30baa90aad0bcb929b2f667a7a6c76bc7ec933a57b94d64a  OFF/dist/fujinet
fa9dc43600526b0abcdd51b7e8ec105c9020e8928fb5dcfc3212e124d57e14e3  ON/dist/data/www/sql-schema.html
5fe6bd66f87875f2ffca290bf6463353e4437abdc7cdecc6b70965b2e3ace7dd  ON/dist/data/www/js/schema.js
84d891038eda882dcd81e41fd79e666167be8b9e3db838e5c061563bdc4c63a7  firmware.bin
4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98  QDEV.COM
f146b6c926cc1714aea0bddb066011977848737df9cb6c39f1163c0ec9662674  FujiConsole.atr
c00fa0c57e9f7a4eb74b8e754f96a9a2e4b8187d28d92cd4491bd5ff05c923cd  block.atr
2ff43c135b6d38ec3cb137166e9eb8253d32dd96205254d21c9f472b51b53012  q.atr
ef79bbf665d904f1170e054c554a4153be765778ef705c9871c9dfddd31cecd7  release.atr
```

## Two-pass regression

Used the private M9b env via `source /tmp/m10c/env`. Scratch scripts below reuse the documented M9c commands. Historical pair runs used `bash history.sh` in /tmp/m10c with the pinned distribution, twice each. The final directory links to those same immutable historical results, assets and media. ON/OFF test copies add only an ephemeral loopback listener wrapper around fujinet.bin. The final ON copy matches the hash above.

```bash
source /tmp/m10c/env
cd "$W/final"
export W=$PWD
bash prep.sh
# Separate terminal with the same environment
bash tiers.sh live
# Main terminal
bash run.sh core rom devices other probes pinned ctest
for n in A B; do (cd post$n && python3 -B ../../postfault.py); done
bash verify.sh >verified.log
python3 recheck.py liveA liveB >independent.log
python3 "$Q/tests/q-baseline/benchmark.py" link/resident.lst coreA coreB >bench
diff <(awk '{$NF="";print}' "$J/bench") <(awk '{$NF="";print}' bench)
```

Both passes completed the 76 ON and 75 OFF CTests, 7 current core, 27 ROM, 6 device, 2 disabled/admission, and both mismatched pairings. Historical runs covered 7 core, 17 legacy and window probes per pass. Console and guide passed 265 and 82 commands each time. Installation, synthetic faults, lazy negotiation, versions, pinned K2 and leases passed. Expiry after 120 probe pairs measured 60.258 and 60.260 seconds. Both runs exercised D1 and N1 immediately after bad checksum, short and missing frames. Benchmark fields matched after excluding elapsed time.

The first candidate `2d26cae897225c4cfe6cebbad4a62be409a90e4037431388cc8602ddee9d71e4` (8056983/132744/88168) matched 25/26 strict Altirra cases. Pass B 48K BASIC had an extra T at frame 29, `79 54 26 00 f3`, 67 vs 66. All 26 databases had expected prices and integrity. The isolated repeat matched 66. Original logs and repeat remain separately under /tmp/m10c. After discovering metadata function shadowing, the final candidate repeated the current gates in /tmp/m10c/final. No frame filtering or replacement of failed evidence.

In a separate scratch copy of unmodified tests/q-m10b2a with its original gate.so and canonical QDEV.COM, ran `python3 -B native.py "$W/assets" "$W/ON/dist" $mode` for normal, poll, gate, gate T, gate U, gate K, stress and transactions. The first six passed. Sustained stress still failed at OPEN (3,144,1) and transactions at BEGIN (11,139,1). Both post-stop reads showed 5 and integrity ok. Logs remain in /tmp/m10c/prior-native. These intentionally red cases demonstrate the cost of the shared fence.

Final verification passed **26/26 exact frame sequences** across two sets of 13 Altirra 4.40 fixtures. All screenshots were present. Independent read-only integrity checks returned ok on all 26, with 12.5 on BASIC and 7.99 elsewhere. Both 48K BASIC runs had 66 frames. Each frozen core comparison counted 3596 CIO, 4004 wire and 25 stored effects, Windows 338 CIO / 370 wire. Both passes matched SHA-256 `9c8b627f5a3acc1d340435b45546928daa62f2211a9827e80502f2aa01d0ecbe` (core), `d584eedc26ea2eae618b2696fd349df1a67073d70c56b52fb8aece1336d25c72` (Windows), and historical diff `6d60d6a1bffe6f7cd9863ae41dade5553416f2a3d796506ac4dc7401b33b55b6`.

### Separate Altirra contention run

After the strict passes, used the M10b-2a isolated 48K BASIC packet recorder on 11288/20188 with the final binary and release.atr. In scratch extra/traffic.py create a managed side fixture with sql_status.create, alternate sql_schema.plan/run for createTable scratch(id INTEGER) and dropTable scratch, and use the run date for packet timestamps. Ran `source /tmp/m10c/env; export W=/tmp/m10c/alt; cd "$W"; bash extra.sh lifecycle; python3 capture.py`. The fixture retains its lifecycle directory name. This separate loaded run had **75 vs 66 frames**, six extra U on channel 1 and three on channel 2. 58 frame timestamps overlapped HTTP job intervals. All 73 schema changes completed, side cookie advanced from 1 to 74 and scratch existed. There were 24 T packets, all unique, and nine distinct K receipts matching transfer identities including one K2. BASIC stored 12.5. Both books and side passed independent integrity checks. No normalization or substitution into the strict baseline.
