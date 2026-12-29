# M9b · firmware integration qualification

2026-12-29 · [Scope](../chat_to_chat/00078-chatgpt.md) · [Accepted M8f validation and rollback](q-m8f-validation.md) · [Test instructions](../tests/q-baseline/README.md)

## Provenance and rollback refs

Both checkouts started clean. The local private directory is now ~/atari/fujinet-qhandler. Corrected the old origin URL with approval and fetched main from git@github.com:mbegley/fujinet-qhandler.git. HEAD, origin/main and local m9b-pre-sync point to 2b617bdeafeb91a8119d5724f517c353b6f1b827. Its parent 23cdfddae384e0db52655ecb0ede02f305056b97 records M8f. The native sources remain those of d12f3e82a4435d6264a529e888f46e7934a26ea2. Active commands now use the renamed directory. Historic handoffs, stage assets, digests and old evidence retain their original names.

Firmware refs after fetching origin master and fuji-development and fetch-only upstream master follow. Upstream push remains DISABLED.

* Local m9b-pre-sync, fuji-development and origin/fuji-development stayed at 2a221ed91953a845c32308df68283ebe51a85930.
* Personal origin/master and official upstream/master both resolved to f5346f054801c3c5be77322852f1c42ef44e98a2. No newer upstream head at fetch. Merge base 3f8bc3c889c60769814278c2f85f256b60fa8e29. Left/right count 112/26.
* Local m9b-upstream-integration worktree at firmware build/m9b/fw. Merge e6e74260fa494a5c69f78b4e2bf13897f35ef243 has those development and master parents in that order. Tree 12b6d3d46e8a7981fe6b2b3a66a8d240ef26f18c matched git merge-tree. The only follow-up updates the sibling path in firmware AGENTS.md. **Tested tip dbce0ada33c6a0b11adebaec6f40d9064735a8cb, tree 887f29b8afa65c866572c916a10fcc9ea82f1daf.** Both ancestors verified. Preserve this local branch and worktree through review.

## Merge audit

The upstream side changed 667 files. Commit inventories and patch statistics are retained locally under build/m9b in upstream.log, q.log, merge.log and delta. The path intersection contained only fujinet_pc.cmake and tests/CMakeLists.txt. Both merged automatically in independent sections. No conflict markers, manual conflict choices, additional fixes or dropped Q patches. Relative to synchronized master the candidate has 43 changed files (+302226/−19), including 291907 added lines in lib/sqlite. Inspect with the following read-only commands in the firmware checkout.

~~~sh
git rev-list --left-right --count f5346f054...2a221ed91
git show -s --format='%H %T %P' e6e74260f
git diff --stat f5346f054 dbce0ada3
git diff f5346f054 dbce0ada3 -- . ':(exclude)lib/sqlite'
git diff 2a221ed91 dbce0ada3 -- lib/database lib/sqlite lib/bus/sio lib/device/sio/sioDatabase.cpp lib/device/sio/pclink.cpp src/main.cpp include/fujiDeviceID.h
~~~

* The 26 development commits added the optional PC database engine, catalog, worker, console and query layers, device registration, SIO handling and tests. The final diff against master retains those changes. The last command above is empty. H/START admission, session ownership, replay, snapshots/edits, quotas, temporary storage and write gates have no implementation changes.
* Upstream disk changes cover ATR/ATX detection, geometry, read-only status and formatting, XEX behavior, retry timing and ESP ejection. CONFIG autorun images also changed. None supersedes the shared receive fixes. Keep both bounded reads in FujiSIOPacket.cpp, caller-owned terminal errors, the PCLink error path and NetSIO preservation of COMMAND_ON. No changed channel capacity or duplicate device registration.
* PC source and test lists gained upstream AFP, FTP, image and network work while preserving the Atari-only database gate and the independent malformed-frame test. AFP uses the existing Mbed TLS crypto library. The ON executable link command includes one libfuji_sqlite.a, one libfuji_database.a and one libmbedcrypto.a. OFF omits the database and SQLite libraries. ESP-IDF keeps its distinct components/sqlite3 (3.50.4, ESP VFS) with Q excluded. No new storage backend. Upstream SD mount/retry changes need hardware validation.
* Upstream also changed IEC, Pico, CI and non-Atari media. The HTTP service installs WebDAV body capture and TCP_NODELAY on ESP connections. No new SQL route, management permission or config dependency.

## Build reproduction

Use a fresh absolute scratch root W. Keep the original evidence at firmware build/m9b intact. F is the personal firmware checkout, Q its fujinet-qhandler sibling. For reproduction clone the **local** tested branch into W/fw because it has not been published. The actual build used the approved worktree created by git worktree add -b m9b-upstream-integration "$W/fw" 2a221ed91 followed there by git merge --no-ff f5346f054 and the guidance-only commit.

~~~sh
set -eu
F=$HOME/atari/fujinet-firmware
Q=$HOME/atari/fujinet-qhandler
W=$(mktemp -d)
git clone --no-hardlinks -b m9b-upstream-integration "$F" "$W/fw"
test "$(git -C "$W/fw" rev-parse HEAD)" = dbce0ada33c6a0b11adebaec6f40d9064735a8cb
(
  . "$F/build/.venv/bin/activate"
  cmake -S "$W/fw" -B "$W/default" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug
  grep '^FN_ENABLE_DATABASE:BOOL=OFF' "$W/default/CMakeCache.txt"
  for t in ON OFF; do
    cmake -S "$W/fw" -B "$W/$t" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug -DFN_ENABLE_DATABASE=$t
    cmake --build "$W/$t" --parallel 10
    cmake --build "$W/$t" --target dist
  done
)
git clone --no-hardlinks "$W/fw" "$W/esp"
cp "$F/platformio.local.ini" "$W/esp/"
(cd "$W/esp" && PATH="$HOME/.platformio/penv/bin:$PATH" make build)
~~~

Same WSL2, GCC 13.3.0, CMake 4.5.2, system Python 3.12.3, py65 1.2.0, cc65 package 2.19-1, SQLite 3.45.1 oracle and 3.55.0 Q engine as M8f. PC Mbed TLS 2.28.8. Fresh default config confirmed OFF. No compiler warnings in PC build logs. Configure warnings involved cJSON/libsmb2 minimum versions and libssh CMake policy. Both dist builds succeeded.

| PC Debug | File bytes | text / data / BSS | Change from M8f |
|---|---:|---|---|
| ON | 39160264 | 7803225 / 132264 / 89704 | +95159 / +2936 / 0 |
| OFF | 32254080 | 6106977 / 111040 / 85432 | +97127 / +2936 / +32 |

Both modes grew with the upstream integration. Debug binaries include build paths and version data. Local SHA-256 values follow.

~~~text
080c6574df45cae5e02cfd4c2133ee52ebc3bd91a2db27d54193a9a5a25b41d2  ON/dist/fujinet
6b9b37a42da0f35f46dafcb13b011d34265eba9798273ebdece1eeab00e29dda  OFF/dist/fujinet
4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98  link/QHANDLER.XEX
f146b6c926cc1714aea0bddb066011977848737df9cb6c39f1163c0ec9662674  link/FujiConsole.atr
c00fa0c57e9f7a4eb74b8e754f96a9a2e4b8187d28d92cd4491bd5ff05c923cd  link/block.atr
2ff43c135b6d38ec3cb137166e9eb8253d32dd96205254d21c9f472b51b53012  link/q.atr
ef79bbf665d904f1170e054c554a4153be765778ef705c9871c9dfddd31cecd7  link/release.atr
8e73e09b6004ed72f405926c9c064071079202c88420d2538c4ebc8a0aa11470  console/console.xex
~~~

The isolated fujinet-atari-v1 build (fujinet-v1, espressif32 6.10.0, ESP-IDF 5.4.0) passed. RAM 117300/327680, flash 3470211/10485760. Versus the prior Q-excluded build/m8d2/esp.log this is +64 RAM and +75344 flash bytes. M8f had no ESP measurement. The existing PlatformIO warning about 16 MB board flash versus SDK selection of 2 MB recurred. No hardware probing, config correction, upload or embedded Q claim.

## Native and test inputs

Use the [M8f commands](q-m8f-validation.md) for stage.sh, build-console.sh, build.py, package.py, release_disk.py with both modes and package-console.py. Run from Q at the private pin instead of extracting the old source. Use the following paths in a fresh shell after defining F, Q and W as above.

~~~sh
cd "$Q"
export CC65_HOME="$F/build/fuji-demo/tools/usr/share/cc65"
export PATH="$F/build/fuji-demo/tools/usr/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$F/build/fuji-demo/tools:$Q/examples/atari"
export fuji="$Q"
M="$F/build/m7"
B="$F/build/m8f"
ASSETS="$W/assets"
cp -r "$B/assets" "$ASSETS"
bash tests/q-baseline/stage.sh "$W/a" "$F/build/m8/assets"
T="$Q/tests/q-baseline"
PREV="$B/prev/link"
~~~

M8a staged its original 82 sources, 21 assets and three disks, including pre-amber overlay. The current handler, resident and loader binaries, console XEX and labels, release, block, console and standard disks all matched M8f byte for byte. Only absolute source paths differed in listings and console map. q.atr is FujiQ-v1.18.1-p1.atr, 46 listings, 381 sectors free. No rename. Handler 1.18.1, signature $24, wire 3.0/profile 1, service metadata 1.0.0.

## Regression evidence

Run the two [M8f passes](q-m8f-validation.md#acceptance-runs) with T set as above, the candidate ON/OFF trees, staged historical clients and M/dist, and fresh output directories. The previous pinned service is B/pinned/dist. Use the original integration script from build/m8d/c/src/tests/q-baseline/windows.py with staged M8a. Run the candidate windows.py from T. Use the same ROMs, deadlines, 360-second child limit and fixture setup. For the isolated emulator matrix copy only matrix.sh, retry.py, watch.ps1, hub.py and isolated.ini from each B/liveA and B/liveB into new corresponding directories. Supply empty isolated-sd directories, matching ON and OFF dist copies and the same private emulator fixture d as M8f. In this run d was /tmp/fuji-m0.nE52tJ. Each case uses a new disposable database. Never reuse a live profile.

Local execution records under W include env (new checkout paths), history.sh, tiers.sh, run.sh, postfault.py, verify.sh, frames.py and per-tier stdout, logs and captures. These scratch helpers invoke the checked-in scripts. For equivalent calls use bash history.sh, bash tiers.sh followed by each of pinned, core, rom, devices, probes, ctest, other and live as separate arguments to separate invocations, then bash verify.sh. Set W, F, Q, B, M, d and fuji for the new run. Provide a fresh W/pinned/dist copy first. Use original test entry points for portable reproduction. Keep historical signatures and expectations unchanged.

| Gate | A | B |
|---|---:|---:|
| Debug ON CTest |76/76|76/76|
| Debug OFF CTest |75/75|75/75|
| M8a core / historical legacy |7/7 and 17/17|7/7 and 17/17|
| Candidate core / ROM |7/7 and 27/27|7/7 and 27/27|
| Devices / disabled |6/6 and 2/2|6/6 and 2/2|
| Opposite wire mismatches |2/2|2/2|
| Console / guide commands |265 and 82|265 and 82|
| Mixed ON / OFF requests |4000 and 2000|4000 and 2000|
| Expiry probe pairs / rollback seconds |120 / 60.264|120 / 60.282|

All prior CTest names retained. Upstream added 14 tests in each mode. The CTest names below share the suffix _tests.

~~~text
afp_gcrypt afp_loop afp_macroman afp_server_list afp_socket afp_uam
fnjson ftp_client ftp_stream ical_protocol image_format s3_protocol
tcp_client webdav_util
~~~

* Both original comparisons and the 1.18.1 checks agreed with M8f. Core 3596 CIO observations including 157 fault cases, 3999 → 4004 wire, 25 independent price effects, 22 SQL cases and three negative checks. Windows 338 CIO and 369 → 370 wire. Only M8f-approved H/deferred START, version, frame shape and version metadata differences. No new exception. Raw captures retained. The following SHA-256 values matched for both passes.

~~~text
6d60d6a1bffe6f7cd9863ae41dade5553416f2a3d796506ac4dc7401b33b55b6  M8a core
9c8b627f5a3acc1d340435b45546928daa62f2211a9827e80502f2aa01d0ecbe  candidate core
d584eedc26ea2eae618b2696fd349df1a67073d70c56b52fb8aece1336d25c72  candidate Windows
~~~

* Exact $4500 installation passed, +1 refused. Both mixed repeat orders preserved the first copy. HATABS conflicts, full table, canaries and hook checks passed. Both matched and pinned version/lazy probes passed. A read-only H precedes the first locally valid OPEN. Invalid admissions leave the older writer able to finish. Exact two K2 attempts on lost cancel response and subsequent recovery passed synthetic and live gates. Recovery, mutation uncertainty, snapshots, replay, process interruption, expiry and M0 passed.
* sio_receive_tests checked short data, missing checksum and bad checksum on PCLink and printer. Loopback verified Q errors followed by valid status and the demo. Two extra disposable postfault.py runs inserted a D1 sector 1 read and N1 query (command 255, AUX R, expected @) after each of the three failed Q writes, on the same connection before Q status. All six sequences passed without duplicate terminal responses or hangs. The regular suite also checked N1 TCP reads.
* The [M8f performance table](q-m8f-validation.md#optimization-ledger) still applies. Compared benchmark.py output across all paths excluding only the separate SIOV wall-time column. Instructions, cycles, stack, request and byte counts matched. Resident 6647 bytes, 6656 reserved (26 pages), 1009 fixups, 9270 staged, 9282 XEX. Boot 1/32 plus first OPEN 5/239 gives 6 requests and 271 bytes. Later OPEN 2/103. Native block 22960 instructions, 77053 cycles, 20 stack bytes, 31/1962 excluding install. Bridge times 106.48 and 114.24 ms versus M8f 108.22–110.19 ms. Whole-process cancel/capacity VmHWM in KiB was 12476/12272 and 12504/12216 versus M8f 12220/11520 and 12340/11916. Peaks increased by 164–752 KiB depending on case and pass. Two samples do not isolate Q heap use or establish a timing trend.

### Altirra and independent effects

Altirra 4.40 NTSC and DOS 2.5 passed 13/13 in A and 13/13 in B using isolated ports 11278/20178 and 11279/20179. All 26 ordered device $79 command-frame sequences matched the corresponding M8f captures. All 13 screenshot pairs agreed byte for byte between A and B. See liveA and liveB matrix.log, per-case PNGs, device logs and databases, plus verified.log and frames.log.

* Both 48 KiB 800 replacement OS and 64 KiB XL Rev 2 with Rev C BASIC showed MEMLO 14080 and FRE 25614. Idle issued one H. HELLO returned book 1 at 7.99. RELEASE saved 12.5 and finished with DONE 42 in 66 calls. The fresh native block run reported BLOCK OK 136/10 RAW 3 in 32 calls.
* The 40 KiB and Altirra BASIC 1.59 HELLO checks passed. XL WARMSV via USR(58484) produced two fresh H/T/U sequences in 25 calls. Disabled service left MEMLO 7276 and FRE 32418. BASIC-off XL amber 40-column SQL Manager returned 42 for SELECT 42.
* Opened each saved database independently with SQLite mode=ro. PRAGMA integrity_check returned ok on 26/26. SELECT price FROM books WHERE id=1 returned 12.5 on the four RELEASE fixtures and 7.99 on the 22 other fixtures.

## Recommendation and recovery

All in-scope gates exited 0 in both passes, with zero failures and zero skips. Recommend accepting the local candidate for PC/emulation. The firmware integration and original worktrees are clean. Private guide and evidence edits await review. No publishing, protected branch merge, PR, flash or language migration. Hold M9c for separate approval.

Keep the original M8f binaries and private disks. To decline this candidate leave fuji-development at 2a221ed91. If running the candidate, first reconcile uncertain writes, finish transactions and close clients. Stop the test service, restore the matching M8f ON or OFF distribution from build/m8f, restart with the appropriate private config and cold boot the original FujiQ-v1.18.1-p1.atr for Q. No migration. Preserve both m9b-pre-sync refs. No reset or history rewrite needed.

M7b, physical SIO, embedded Q, stock 800 OS B, alternate DOS/manual DUP/NDEV coexistence, extended low-memory coverage, COL80, M8e and SQL corpus expansion remain outside this qualification.
