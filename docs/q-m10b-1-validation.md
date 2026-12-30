# M10b-1 validation — 2026-12-30

Working changes against private main 97ec7d7c3c19001771fb87cffbf1ba220ae884d5 (only 00084 since ecd350c) and personal firmware fuji-development 068a7542beb468211179660dd36b68a8a99cb33b. Both started clean. No commits, pushes, live instance changes, native changes, upstream sync or hardware actions.

## Configuration and policy

The existing fnConfig::save opens the selected file for overwrite and ignores short writes and close errors. Mike approved a private SQL companion and a single administration-only worker before service enablement. Config.load precedes registration. The ATARI PC owner uses Config.get_general_config_path plus .sql and Config.get_general_SD_path. No alternate application SQL connection exists. Registration publishes a weak monitor. A compiled-out build has neither a worker nor the admin route.

Linux FN-SQL-1 stores a monotonically increasing revision, service switch, Q managed read/write/catalog gates, rows, columns, idle and upload minutes, quoted root and up to 16 logical name, file identity and access records. A checksum detects accidental corruption. The operator must protect the INI directory, keep it outside exports and use a single writer. Reads and writes use an owner-only regular single-link file. The worker writes an exclusive .new file, fsyncs, verifies canonical contents and the previous settings, renames and syncs the directory. A failed write leaves the old policy and edits intact. A directory sync or cleanup failure fences the service and reports uncertain. Resolve the actual disk state before restart. A damaged companion blocks service. Absence is indistinguishable from a fresh install, so keep the INI and companion together.

Defaults with no override are disabled, no root or Q grants, 4096 rows (1–32768), 16 columns (1–32), 60 idle / 5 upload minutes (1–65535, upload capped by idle). Existing byte limits remain fixed. Apply limits at next query with existing client caps and timeouts on next activity. Root and service changes require manual restart. Root changes drain managed sessions and pause catalog access. An effective disable drains and blocks application work. No migration or automatic restart. Full settings replace one revision atomically. Refresh shows saved and effective values separately.

Startup overrides retain their FUJINET_ prefix. Absent uses saved settings. A present QUERY_MAX_ROWS or QUERY_MAX_COLUMNS must be valid decimal or Q is disabled, including empty. Invalid or empty QUERY_IDLE_MINUTES and QUERY_UPLOAD_MINUTES fall back to 60 and 5. CONSOLE_ROOT overrides the path including empty. QUERY_MANAGED, QUERY_MANAGED_WRITES, QUERY_CATALOG and QUERY_ERRORS require exactly 1. Write and catalog imply managed read. Explicit enabling fixtures take precedence over the saved switch. DEMO_DB and CONSOLE_DB require nonempty paths and retain legacy demo and books behavior. QUERY_ARCHIVE_DB remains a read-only alias with the original path requirements. QUERY_WRITES and CONSOLE_WRITES require disposable and the existing books-demo.db restrictions. No alias migration. A browser cannot edit these development variables.

An unruled file initially inherits its existing gates. An explicit rule binds Linux device, inode and birth time. Missing identity support prevents assignment. A mismatch denies access, including replacement under the same name. Application creation has local RW policy subject to gates and refreshes a previous recorded identity. DROP checks policy and retains a tombstone when a rule exists. Q confirmed writable OPEN and catalog grants remain distinct. SQL Manager retains the separate disposable gate. Disabled denies use. RO blocks direct SQL writes, edits and saves. Clean Q snapshots survive a downgrade. Increases need a fresh writable open. The worker rechecks managed eligibility and identity, never treats absence from the advisory list as authorization, and omits WAL and locked targets.

## Requests and conflict behavior

The [rendered module](q-m10b-1-on.png) extends the experimental panel. [OFF](q-m10b-1-off.png) exposes no controls. Existing GET /api/v1/sql stays compatible. GET /api/v1/sql/admin returns saved/effective settings, overrides, restart, blocked, damaged, policies and operations. Existing session checks cover all routes. When no password exists any network client can administer the device. Use trusted private HTTP only. Browser POST requires an exact HTTP Origin matching Host, application/json and X-FujiNet-SQL set to 1. No wildcard CORS, no-store. There is no browser SQL.

POST to the same admin URL accepts a flat JSON object up to 2048 bytes with id (8–64 lowercase hex or hyphens), revision and confirmation, initially empty. Include either enabled, managed, writes, catalog, rows, columns, idle, upload and root together or name, identity and access (disabled/read/write). Duplicate, unknown and out-of-range fields fail. No nested structures. POST 202 is acceptance. Check the id in GET operations. Eight outcomes retained, identical duplicates replay, changed duplicates rejected. A single queued operation expires after five seconds waiting for dispatch. Once dispatched it finishes independent of the browser. Busy, stopped and stale outcomes require a refresh. A browser timeout is not cancellation.

The worker runs after protocol delivery, fences admissions during persistence and releases its mutex around I/O. Affected dirty work, transactions or partial input return conflict with counts. Resubmit the exact change with a fresh id and the returned single preview confirmation within 30 s. Intervening protocol activity can conservatively require a new preview. Unconfirmed or uncertain Q outcomes refuse force. Forced work discards affected edits and rolls back affected transactions after persistence, without a save or commit. Disabled or discarded Q handles report stale, requiring reopen. Unrelated work remains available. No general scheduler or durable outcome queue.

## Reproduction

F is the firmware checkout, Q the sibling fujinet-qhandler, W /tmp/m10b1. The same toolchains and matched historical fixtures as [M10a](q-m10a-validation.md) were used. Fresh Debug ATARI CMake trees built in W with the virtual environment active. Playwright 1.58.2 was available on NODE_PATH. Use PYTHONPATH with py65 and the existing Atari harness. Commands include

```bash
for t in ON OFF; do
  cmake -S . -B "$W/$t" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug -DFN_ENABLE_DATABASE=$t
  cmake --build "$W/$t" --parallel 12
  cmake --build "$W/$t" --target dist
  ctest --test-dir "$W/$t" --output-on-failure
done
cmake -S . -B "$W/default" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug
(cd "$W/final" && SQL_SCREENSHOTS=1 python3 -B "$F/tests/sql_status.py" ON/dist OFF/dist --browser)
python3 -B tests/sql_admin.py "$W/ON/dist"
python3 -B "$Q/tests/q-cio-m1/sql_policy.py" "$W/ON/dist" "$F"
```

The final browser launcher used temporary working directories with the matching dist/data, private SD, config, NetSIO and HTTP loopback. Served asset bytes matched the generated CSS and JS. Both targets shared generated hashes. Process, runtime page and build evidence

```
pid 3868578 cwd /tmp/tmpz3jy4dk6 port 49625 sha256 60f15a7c7469d6eec092c42b9cc63f78df58955dca353ba84cb449883437a59b
served page sha256 ba82a99152b0216a8d024dbb92cb0266e997f2bacbcdc60cf9c19d0a4290e55f
pid 3868681 cwd /tmp/tmp0biv2wtj port 44391 sha256 96529948e1bee3c066980743437ace1eacd2248cb5894caa1e69408820ede561
served page sha256 cedbe4565a74d89099b717cb8483ef7313fb63add46efd93fd1abac4188f8ed6
deddc8596a566f9974e2624874707358a47d0730bae61c8053d17e93458159c4  ON/dist/data/www/index.html
2e5363ecd34df734e1d8eed3b92ee6352578c8ab569752d56f84e504d9da0272  ON/dist/data/www/js/sql.js
8f630045198a71cdf1b95d084e6d8927591d600815cad525ac005ae913de827b  ON/dist/data/www/css/core.css
```

Chromium reported no page or console errors. It verified visibility, authenticated writes of policy and limits, reload and password removal. HTTP tests exercised invalid inputs, stale revisions, replay, concurrent file replacement, unsafe files, WAL and exclusive locks, corrupt config, failure before rename, precedence, enable/disable restart, origin, methods, type, logout, stale sessions and disconnect after acceptance. NetSIO fixtures verified lost receipt refusal, transaction conflict, re-confirmation, failed forced persistence, actual rollback, dirty results, unfinished upload, no automatic elevation, RO DDL/DML/SAVE denial, unaffected books, console rollback, disabled rejection, Atari DROP/CREATE and global grant reductions.

32 racing submissions at the same revision produced 22 accepted and 10 busy responses with exactly one saved revision. Median/max observed HTTP time for 100 admin GETs was 3.420/154.841 ms, POST 9.694/11.617 ms including local scheduling. These are samples, not deadline guarantees. The additional 40 polling cases (7 core, 27 ROM, 6 device) passed with identical core digest. 5322 running, 12 unconfigured, 262 busy responses. Across process startup and shutdown 226 connections refused, 46 reset. Lease rollback after 120 probes at 60.264 s.

GNU size text/data/BSS for ON 7945332/132552/88168 (+120447/+144/−1536 from M10a). OFF 6107209/111072/85432 unchanged, no SQLite, DatabaseService or SqlStore symbols. Default CMake cache OFF. Isolated make build for fujinet-atari-v1 with Q excluded used 117300 RAM and 3470711 flash unchanged. Existing expected 16 MB versus detected 2 MB warning. CMAKE_BUILD_PARALLEL_LEVEL=6 make atari-lwm passed the default tests. No embedded database qualification.

## Native regression evidence

Same pinned comparison as [M9c](q-m9c-validation.md#regression-commands). W/a holds a new paired history run against matched historical firmware. W/final contains copied matched dist wrappers execing the tested candidates with loopback HTTP, the prior verified native artifacts, isolated hubs 11278/20178 and 11279/20179, and disposable SQL fixtures. Scratch reproduction after staging

```bash
source /tmp/m10b1/env
cd "$W"
bash history.sh
source /tmp/m10b1/final/env
cd "$W"
bash prep.sh
bash run.sh core rom devices other probes pinned
bash tiers.sh ctest
bash tiers.sh live
bash verify.sh
python3 "$Q/tests/q-baseline/benchmark.py" link/resident.lst coreA coreB >bench
```

The initial candidate crashed during shutdown on Altirra cold reset. A function-local static SIO database was destroyed before the bus atexit hook used it. W/liveA preserves the double-free log. Changed the owner to a namespace-scope unique_ptr established before the shutdown hook. Rebuilt and ran both final passes separately. An earlier wait script terminated with 143 before running the final CTests. Both final CTest passes were subsequently launched and completed directly. No deadline, expected digest or profile changes.

Per pass 76 ON / 75 OFF CTests, 17 historical, 7 matched historical core, 7 candidate core, 27 ROM, 6 device, 2 disabled and both mismatches. Console 265, guide 82, current and pinned probes and two-attempt K2 loss/recovery passed. Immediate D1/N1 after malformed frames passed twice. Expiry 60.311 and 60.276 seconds. Cancel/capacity peak KiB 12496/12348 and 12580/12212, native release 1962 bytes at 105.04 and 110.21 ms. CPU/stack benchmark matched excluding elapsed time. 3596 CIO / 4004 wire, 25 effects and Windows 338 / 370 matched on both runs.

QDEV.COM 1.18.1, signature $24, wire 3.0 profile 1, 9282 bytes, 6647 resident, 26 pages and 9 bytes slack. Reused the matched M10a disks and link artifacts. SHA-256

```
6d60d6a1bffe6f7cd9863ae41dade5553416f2a3d796506ac4dc7401b33b55b6  a/diff.json
9c8b627f5a3acc1d340435b45546928daa62f2211a9827e80502f2aa01d0ecbe  coreA.json
d584eedc26ea2eae618b2696fd349df1a67073d70c56b52fb8aece1336d25c72  windowsA.json
4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98  link/QDEV.COM
f146b6c926cc1714aea0bddb066011977848737df9cb6c39f1163c0ec9662674  link/FujiConsole.atr
c00fa0c57e9f7a4eb74b8e754f96a9a2e4b8187d28d92cd4491bd5ff05c923cd  link/block.atr
2ff43c135b6d38ec3cb137166e9eb8253d32dd96205254d21c9f472b51b53012  link/q.atr
ef79bbf665d904f1170e054c554a4153be765778ef705c9871c9dfddd31cecd7  link/release.atr
```

Both corrected Altirra passes completed all 13 cases without retries. All 26 read-only integrity and price checks and ordered $79 comparisons passed. 48K and stock HELLO/BASIC/block/idle had 13/66/32/1 frames each. Atari 400 and alternate HELLO both had 13, warm 25, disabled 56 and console 13. Only BASIC changed 7.99 to 12.50. The M10a Atari 400 interruption did not recur.

## Limitations and follow-up

Linux file persistence and statx birth time are required for this implementation. No Windows-host persistence, embedded SQL or physical device validation. A trusted operator controls the config, directory structure and external writers. No automatic migration. A stale tombstone can consume one of 16 rule slots. Review explicit reclamation in the lifecycle milestone. Temporary, WAL, locked or changed identities can require external reconciliation. The browser reports errors and grants but has no per-channel memory meter. The five-second queue check does not bound a stalled filesystem syscall. Browser disconnect after acceptance was tested, process power loss during rename, a forced directory-sync failure and a failed SQLite rollback were not injected. No claim of exhaustive race coverage.
