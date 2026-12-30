# M10a validation, 2026-12-30

Review candidate on personal firmware fuji-development at dbce0ada33c6a0b11adebaec6f40d9064735a8cb and private fujinet-qhandler main at 170b89caa2b3b97da83026fc57ae699352ef57af. These are base commits. Mike requested uncommitted changes in both trees. No deployment, upstream sync, physical test or change to a live configuration.

## Interface

On Atari PC enable experimental features, then open /#sql-databases. This is a section of the existing protected home page. The switch controls visibility only. Local JS renders text nodes and retries a busy response up to three times at 200 ms intervals. No SQL text, database paths, rows, usage estimates, mutation, new settings or remote execution. Use a trusted private network. Without a device password anyone who can reach the device can read this metadata. Plain HTTP has no transport confidentiality.

The existing device session gates GET /api/v1/sql. No request parameters or body (400), unsupported method (405), unauthenticated JSON (401) and normal login redirect for HTML (303). Both HTTP adapters omit wildcard CORS and send no-store for SQL route responses only. The existing authentication gate handles denial before routing. Mike approved these headers and restoring two missing password panel elements after Chromium reproduced a null style error on the untouched M9b UI. Removing the password now restores the warning immediately. No auth policy change.

* compiled and state distinguish disabled, unconfigured and running (200), busy (202) and stopped (503). A compiled service need not be running.
* Running includes query, invalidLimits, console, consoleWrites, consoleCatalog, managed, managedWrites and catalogAdmin. Effective Q limits when enabled are maxRows, maxColumns, snapshotBytes, poolBytes, idleMinutes and uploadMinutes.
* catalog is disabled, missing, invalid, incomplete or ready. databases holds name, kind and access. Legacy demo has fixed-read policy. The books and archive aliases use existing path and collision checks. Access describes new local opens (read-only, confirmed-write, console-only or unavailable), without testing a live open or granting permission.
* The SIO-owned DatabaseService publishes a weak monitor after configuration. Readers try the mutex once and share one pending refresh. The worker prioritizes existing work and expiry, drops the lock for inspection and publishes a one-second snapshot. Shutdown clears metadata and stops retained readers. The HTTP adapter has no SQLite or SIO dependency.
* The monitor uses existing private-root and catalog eligibility rules, a 128-entry preflight and 16 eligible name limit. Overflow suppresses the managed list. It skips WAL-format files before reading application_id to avoid creating sidecars. Existing native lookups retain their previous policy. A directory check assumes a stable private root. Slow filesystem calls can still delay the worker.

## Build and isolated deployment

Use the firmware checkout as F, its sibling fujinet-qhandler as Q and /tmp/q-m10a as W. Toolchain matched [M9b](q-m9b-validation.md) with GCC 13.3.0, CMake 4.5.2, Python 3.12.3, bundled SQLite 3.55.0, cc65 2.19-1 and py65 1.2.0. Commands from F with build/.venv activated and Playwright 1.58.2 available via NODE_PATH were

```bash
for t in ON OFF; do
  cmake -S . -B "$W/$t" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug -DFN_ENABLE_DATABASE=$t
  cmake --build "$W/$t" --parallel 12
  cmake --build "$W/$t" --target dist
  ctest --test-dir "$W/$t" --output-on-failure
done
cmake -S . -B "$W/default" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug
nm -C "$W/OFF/dist/fujinet" | grep -Ei 'sqlite3|DatabaseService'
size "$W"/{ON,OFF}/dist/fujinet
(cd "$W" && SQL_SCREENSHOTS=1 python3 "$F/tests/sql_status.py" ON/dist OFF/dist --browser)
```

Default cache OFF. OFF had zero matching database symbols. GNU size in bytes relative to M9b

|Build|Text|Data|BSS|Change|
|---|---:|---:|---:|---|
|ON|7824885|132408|89704|+21660 / +144 / 0|
|OFF|6107209|111072|85432|+232 / +32 / 0|

Isolated clone with changed files and local board selection, PlatformIO make build for fujinet-atari-v1 succeeded. Q excluded, SQL panel absent. RAM 117300 unchanged, flash 3470711 (+500). Existing 16 MB versus 2 MB configuration warning remains. No embedded Q claim.

The Python launcher copied the matching dist/data tree into each temporary cwd and ran dist/fujinet -c test.ini -s SD -u http://127.0.0.1:PORT with absolute paths and isolated UDP. Both processes were stopped. SHA-256 from served.log and the build directories

```
pid 3784891 cwd /tmp/tmpvfp1noxs port 42101 sha256 b23a208f401fdaa7873606e56cdce66b038962dd5f409b892297074813142ac1
served page sha256 d648e62577d0dc762de5d57e9b8d8006b7cf79226e3d8ae73598c7fa8635108b
on [ 202, 200, 200, 200 ] []
pid 3785205 cwd /tmp/tmp8js2fy_e port 48787 sha256 235ecd287dfb11386c0ddbfca07451da63812defef22d29300e99b92abf24392
served page sha256 5f5c1b48daaf758b5a07e04d63db39fda7fc661e5cfdcb1954cc89d6a5c45b0b
off [ 200, 200 ] []
16adb015a1b89450e2f02dc308a0fa985768a8d72a78493e4809a71557f51f89  ON/dist/data/www/index.html
8ed69ae7ce17ab7037afee5b4101b870c6a633f0cfe5a42298751fc8893a5889  ON/dist/data/www/js/sql.js
bb889f321c7e4ce9420b809ca5107d3acd419ec0e85ce0ef7ca0a6e43841d2ef  ON/dist/data/www/css/core.css
```

ON/OFF generated hashes match. Runtime template expansion changes the returned page. The tests checked the rendered section and password token substitution, and compared live JS and CSS byte for byte. Chromium checked experimental visibility, two fixture records, refresh, disabled state, authenticated warning suppression and password removal without console errors. Screenshots [ON](q-m10a-on.png) and [OFF](q-m10a-off.png) use fixtures only.

The new doctest covers monitor lifetime, closed service state and shutdown during refresh. The separate HTTP suite checks disabled, unconfigured, missing/invalid/private roots, invalid and clamped limits, aliases, grants, collisions, links, unsafe and reserved names, WAL, catalog overflow, unchanged file fingerprints, existing status, body/method rejection, direct protected URLs, password set/change/remove, invalid and stale cookies and logout.

## Concurrency

Repeated the core, rom, devices and expiry runners using a disposable ON dist wrapper. It execs the identical binary with a separate loopback HTTP port and runs a child polling GET every 40 ms until the server exits. All 7 + 27 + 6 cases passed, including staged edits, transactions, cursor operations, replay, cancellation, console, mixed disk and network. The core digest was unchanged. Expiry after 120 probe pairs took 60.283 seconds. Across 50 process launches, 47 supplied responses. 5242 running, 13 unconfigured and 255 busy. There were 138 refused connections, 44 resets and one disconnect outside the first-to-last response interval of each process, none between responses. Scheduling does not guarantee a sample in every transient state.

## Native regression

Follow [M9c regression commands](q-m9c-validation.md#regression-commands) with the same matched historical and pinned assets and the new ON/OFF builds. Scratch reproduction after staging, from F

```bash
source /tmp/q-m10a/env
cd "$W"
bash history.sh
bash prep.sh
bash run.sh core rom devices other probes pinned ctest
bash tiers.sh live
bash verify.sh
python3 "$Q/tests/q-baseline/benchmark.py" link/resident.lst coreA coreB >bench
```

Use fresh output directories. The testON and testOFF copies exec the built binaries with -u http://127.0.0.1:0. Altirra 4.40 uses private hubs 11278/20178 and 11279/20179, disposable SD, configs and copies of the four rebuilt disks. Historical comparisons retain the previous matched firmware. The local scripts and inputs stay outside both repos.

Two passes each passed 76 ON / 75 OFF CTests including one added case inside database_tests. Separate CMAKE_BUILD_PARALLEL_LEVEL=8 make atari-lwm passed all 75 default tests. Per pass, 7 historical core and 17 historical cases, 7 current core, 27 ROM, 6 devices, 2 disabled and both mismatch directions passed. Console 265, guide 82, mixed 4000 enabled / 2000 disabled. Current and pinned admission, Windows, synthetic two-attempt K2, live loss/recovery, installer bounds and immediate D1/N1 after checksum, short and absent frame checks passed. Lease rollback at 60.281 and 60.284 s. Linux peak KiB for cancel 12136 / 12612, capacity 12364 / 12084. Native release 1962 bytes, SIOV 111.05 / 106.31 ms. Block 22960 steps, 77053 cycles, stack 20. Benchmark excluding elapsed time matched M9b.

Each pass matched the approved 1.18.1 profiles, 3596 CIO, 4004 wire, 25 price effects, Windows 338 CIO and 370 wire. Frozen comparisons unchanged. SHA-256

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

No native changes. QDEV.COM remains 9282 bytes, 1.18.1 signature $24 wire 3.0 profile 1, 6647 resident bytes in 26 pages with 9 slack, 1009 fixups and 9270 staged bytes. Disk readback matched M9c.

## Emulator results and retry

First-pass 400 HELLO stopped at READY with Q installed, one handshake and unchanged 7.99. The cause is unknown. The original log, screenshot and DB remain in liveA. Pass B completed independently. After B, replaying lines 1–8 and 15 of liveA/matrix.sh in retryA with the identical 155 tick budget produced the expected 13 frames. verify.sh uses that retry for this case only.

All 26 accepted databases passed independent read-only integrity and price checks. Every ordered $79 command trace matched its M9b counterpart. Each pass had 13 cases. 48K and stock HELLO/BASIC/block/idle had 13/66/32/1 frames each. 400 and alternate HELLO had 13, warm 25, disabled 56 and console 13. Only the two BASIC writes per pass changed 7.99 to 12.50. These are PC and emulator results only.
