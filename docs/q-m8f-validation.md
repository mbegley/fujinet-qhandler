# M8f private validation manifest · 2026-12-29

**Recommend closing M8 for PC and emulation.** Two complete passes met [00076](../chat_to_chat/00076-chatgpt.md). No unexplained behavior or artifact differences remain. Native 1.18.1, signature $24, wire 3.0 profile 1, service metadata 1.0.0. The ABI, capabilities, default-off build option, tests and deadlines remain unchanged.

## Inputs and reproduction

* Private mbegley/fuji main d12f3e82a4435d6264a529e888f46e7934a26ea2. Checkout 1a9831e8fdd98d260b7b2843abacc47d4e62447a adds only the handoff. Personal mbegley/fujinet-firmware fuji-development 2a221ed91953a845c32308df68283ebe51a85930.
* Frozen M8a private 2b2d4dcb878b1e3a469804dd90d81609c2bb5c0c and firmware ac4adc79a2b9425bc800756677f4e8846ce6069d. [Stage manifest](../tests/q-baseline/manifest.json) includes pre-amber overlay a29c5d0f7582cfabc53e7606bafbd070d5497343. Stage verified 82 sources, 21 assets and three disks. Use archived compatible dist and original console labels. Historical Windows integration uses windows.py from 22cd631c55d32e08d85b59715e8fe40368f68d0f with staged client.
* WSL2 Linux 6.18.33.2-microsoft-standard-WSL2, GCC/G++ 13.3.0, CMake 4.5.2, Python 3.12.3, py65 1.2.0, Ubuntu cc65 package 2.19-1 (tools V2.18), Python SQLite 3.45.1, bundled 3.55.0. Altirra 4.40 NTSC, DOS 2.5, XL OS Rev 2, Atari BASIC Rev C. Use private ROMs and writable copies of disks.
* Local evidence root W is firmware build/m8f. Preserve it. Reproduce with a fresh absolute W, F pointing at the pinned firmware checkout, M at F/build/m7 and current directory the private repository. Use the firmware build virtualenv for CMake and the cc65 PATH, CC65_HOME and py65 PYTHONPATH from build/m7/env for Atari tests. ASSETS is a copy of the current build/m8d4/assets including amber labels.

~~~sh
set -eu
mkdir -p "$W/src"
git archive d12f3e82a4435d6264a529e888f46e7934a26ea2 | tar -x -C "$W/src"
git clone --quiet --no-hardlinks "$F" "$W/fw"
bash tests/q-baseline/stage.sh "$W/a" "$F/build/m8/assets"
for t in ON OFF; do
    jobs=12
    if [ "$t" = OFF ]; then jobs=7; fi
    cmake -S "$W/fw" -B "$W/$t" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug -DFN_ENABLE_DATABASE="$t"
    cmake --build "$W/$t" --parallel "$jobs"
    cmake --build "$W/$t" --target dist
done
cd "$W/src"
sh examples/atari/build-console.sh "$W/console"
python3 qhandler/build.py "$W/link"
python3 qhandler/package.py "$ASSETS/dos.atr" "$W/link/q.atr"
python3 tests/q-cio-m1/release_disk.py "$ASSETS/dos.atr" "$W/link/release.atr"
python3 tests/q-cio-m1/release_disk.py "$ASSETS/dos.atr" "$W/link/block.atr" --native
python3 examples/atari/package-console.py "$ASSETS/dos.atr" "$W/link/FujiConsole.atr"
~~~

Both native builds agreed with M8d-4 including linker outputs, console map/labels and disk readback. q.atr is the scratch copy of FujiQ-v1.18.1-p1.atr (46 listings, 381 sectors free). SHA-256 inventory follows.

~~~text
4988cb41121921f997ab17a59dd1909fece9273699eba0c6fbaafae104aa27b0  assets/ATARIBAS.ROM
a77050b2d81db2d11eaa3dbafd8ec2531b478abcc3bcc4b0d846b634e885edb1  assets/ATARIXL.ROM
9b78d9f276e58ee5ac13a9cab252a0de98116e9d4fe87fbdd80b1a40b3ddfcb7  assets/dos.atr
4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98  link/QHANDLER.XEX
f146b6c926cc1714aea0bddb066011977848737df9cb6c39f1163c0ec9662674  link/FujiConsole.atr
c00fa0c57e9f7a4eb74b8e754f96a9a2e4b8187d28d92cd4491bd5ff05c923cd  link/block.atr
2ff43c135b6d38ec3cb137166e9eb8253d32dd96205254d21c9f472b51b53012  link/q.atr
ef79bbf665d904f1170e054c554a4153be765778ef705c9871c9dfddd31cecd7  link/release.atr
8e73e09b6004ed72f405926c9c064071079202c88420d2538c4ebc8a0aa11470  console/console.xex
324afafc48d1dbe59f29baa2756b0429cdc248514aab16b6da595bf7d43e641f  ON/dist/fujinet
5bb4ce338f2053ae8b6924d1200133dae086b0832cf39e8fcd8243ee0e85d7e9  OFF/dist/fujinet
e8895eff2375f8963a96594a7f126f340ebcd30c748cd9e833c83c37c960a6d9  a/dist/fujinet
c79302023f4ae2de19ca5dc39f5bef472b87a8c78caeb5a27532663d364eaf49  pinned/dist/fujinet
a0d66cb5b25a8a5a1dce606e10445486690fbd79e3baa1735ca24a0481ea83b2  block.xex
~~~

a/dist is the archived M8a ON binary. pinned/dist is the original 1.18.0 service from build/m8d4/old/dist. Debug ON/OFF files measured 38,223,808 / 31,301,928 bytes. Expect build-specific hashes. Compared with [M8d-4](../chat_to_chat/00075-codex.md), loaded section size growth (+640/+608) was confined to .rodata with absolute paths, revision and build timestamps changing. Machine code section lengths remained 5,480,418 / 4,086,914. PC reproduction is functional.

## Acceptance runs

From the extracted private source with the variables above, run the following with isolated loopback access. Keep fresh directories for each probe. Follow [baseline instructions](../tests/q-baseline/README.md) for fixtures and [compatibility](../qhandler/compatibility.md) for native block assembly and emulator setup.

~~~sh
T="$W/src/tests/q-baseline"
A="$W/a"
H="$W/link/QHANDLER.XEX"
for n in A B; do
    for t in ON OFF; do
        ctest --test-dir "$W/$t" --output-on-failure
    done
    for t in core legacy; do
        python3 "$A/src/tests/q-baseline/run.py" "$t" "$A/assets" "$M/dist" "$A/$t$n"
    done
    for t in core rom devices; do
        python3 "$T/run.py" "$t" "$ASSETS" "$W/ON/dist" "$W/$t$n" --handler "$H"
    done
    python3 "$T/run.py" off "$ASSETS" "$W/OFF/dist" "$W/off$n" --handler "$H"
    python3 "$T/run.py" old "$ASSETS" "$M/dist" "$W/old$n" --handler "$H"
    python3 "$A/src/tests/q-baseline/run.py" old "$A/assets" "$W/ON/dist" "$W/oldClient$n"
    python3 "$T/profile.py" "$A/core$n" "$W/core$n" --v1181 --check "$T/profile1-1181.json"
done
python3 "$T/compare.py" "$A/coreA" "$A/coreB" --check "$T/core.json"
python3 "$T/benchmark.py" "$W/link/resident.lst" "$W/coreA" "$W/coreB"
python3 "$T/benchmark.py" "$A/link/resident.lst" "$A/coreA" "$A/coreB"
~~~

For each pass use separate probe directories under probeA or probeB with sibling dist copied from ON. Copy the XEX into the lazy and windows directories. Run the absolute scripts below from their respective directories. Repeat lazy and versions with --pinned under the original service. For the old Windows captures use the historical script above in a/windowsA and B with a/dist and staged XEX. Compare those two directories with windows.py --compare. PREV is the qhandler build directory from private 7b5b599d2ba71bc4224d2f5994abfa2a6f2f2d0b.

~~~sh
python3 "$T/lazy.py" "$ASSETS/ATARIBAS.ROM" "$ASSETS/ATARIXL.ROM"
python3 "$T/versions.py"
python3 "$T/expiry.py"
python3 "$T/windows.py" "$ASSETS/ATARIBAS.ROM" "$ASSETS/ATARIXL.ROM"
python3 "$T/profile.py" "$A/windows$n" "$W/probe$n/windows" --windows --v1181 --check "$T/profile1-1181-windows.json"
python3 "$W/src/tests/q-cio-m1/install_bounds.py" "$H" "$W/core$n/paths/wire.jsonl" 26 "$PREV/QHANDLER.XEX" 27
python3 "$W/src/tests/q-m8d3/faults.py" "$PREV" "$W/link"
~~~

**Results per pass, A and B identical counts.** All listed gates exited 0, zero failures or skips in scope. Logs and raw captures remain under W by tier and pass.

* Atari Debug ON 62/62, OFF 61/61. Candidate core 7/7, ROM 27/27, devices 6/6, OFF 2/2, mismatches 1/1 each direction. M8a core 7/7 and matched wire-2 legacy 17/17. Device checks included M0, loopback, process recovery, amber console 265 commands and guide 82 inputs. Mixed traffic completed four runs per mode, 4,000 individual H/D1/N1/S requests enabled and 2,000 D1/N1 disabled.
* Frozen core and candidate each recorded 3,596 CIO observations including 157 fault cases and 25 price effects. Normalized wire counts 3,999 → 4,004. SQL oracle 22 cases plus three negative checks. Windows integration 338 CIO each, 369 → 370 wire. Checked ordered results, statuses/DVSTAT, partial transfers, typed bytes, multiplicity, identity relationships and DB effects. Only reviewed version, H and deferred START negotiation, framing/event shape and named META 8,5 version output differ. Preserved all historical expectations. SHA-256 of comparison outputs follows.

~~~text
6d60d6a1bffe6f7cd9863ae41dade5553416f2a3d796506ac4dc7401b33b55b6  a/diff.json
9c8b627f5a3acc1d340435b45546928daa62f2211a9827e80502f2aa01d0ecbe  coreA/B.json
d584eedc26ea2eae618b2696fd349df1a67073d70c56b52fb8aece1336d25c72  windowsA/B.json
~~~

* Installer passed exact $4500 and refused +1. Checked HATABS conflict/full, placement, hook chain, canaries, stack and duplicate installs in both 26/27-page orders. One read-only H at boot. Only a locally valid first OPEN starts a session. Profile and capability refusals preserve existing work and allow subsequent valid operations. Original 1.18.0 service accepts H then rejects 1.18.1 START (intercepted 144). No cross-version support promise.
* Lost cancel response produced exactly two K2 attempts and recovery in the synthetic production path. Live recovery, replay, receipts, dirty and uncertain writes, cancellation, reconnect, transient state and pending work versus META passed. Expiry rolled back after 120 accepted/refused probe pairs in 60.287 / 60.283 seconds. Earlier v112 timeout, exit 143 and cancelPending failure remain historical. None recurred.
* Altirra 13/13 per pass. Reuse isolated liveA/B matrix.sh, retry.py, portable profiles and private hubs (11278/20178 and 11279/20179). Boot a disposable D1 copy per case with freshly seeded books.sql. On both 48 KiB 800 replacement OS and 64 KiB stock XL run idle, HELLO, RELEASE and native block disks. Idle one H, HELLO row 1 Da Vinci Code,The at 7.99, NAV 1 2 1, ROWS 100, TRAP 144, SAVED 12.5, STATE 2, DONE 42 and BLOCK OK 136/10 RAW 3. Release and block took 66 and 32 requests including install. Additional HELLO on 40 KiB and Altirra BASIC 1.59 passed. XL X=USR(58484) between HELLO runs gave two fresh H/T/U sequences, 25 calls total. OFF returned service unavailable and READY with original memory. BASIC-off XL amber SQL Manager returned 42 for SELECT 42 in supported 40-column ANTIC 2. COL80 remains deferred.
* Independent read-only SQLite checks across all 26 saved databases returned ok for PRAGMA integrity_check. SELECT price FROM books WHERE id=1 returned 12.5 on four RELEASE runs and 7.99 on the other 22 including every reseeded block run.

## Optimization ledger

M8a linked and CPU metrics use staged builds and fresh captures. M8a DOS readings are [historical](../tests/q-baseline/results.md), PC sizes use archived binaries. Current DOS readings agreed on both principal profiles. Base MEMLO/FRE 7276/32418, aligned start $1D00. Operation cells give instructions/cycles then SIO requests/bytes. CPU excludes SIOV. Native totals exclude install and include first use.

| Measure | M8a | M8f |
|---|---:|---:|
| Resident code + data |6399 + 937|5734 + 913|
| Linked bytes |7336|6647|
| Pages / reserved bytes / slack |29 / 7424 / 88|26 / 6656 / 9|
| Alignment / DOS cost |148 / 7572|148 / 6804|
| MEMLO / BASIC FRE |14848 / 24846|14080 / 25614|
| Installer before payload / fixups |501 / 1213|603 / 1009|
| Staging / XEX |10265 / 10277|9270 / 9282|
| PC ON text/data/BSS |7706394/129328/89704|7708066/129328/89704|
| PC OFF text/data/BSS |6009242/108104/85400|6009850/108104/85400|
| Install |57494/221882 · 3/136|48611/183891 · 1/32|
| First OPEN |1372/4365 · 2/103|3421/11248 · 5/239|
| Later OPEN |1168/3754 · 2/103|1186/3883 · 2/103|
| Stage byte | 325/1022 · 0/0 | 329/1046 · 0/0 |
| SUBMIT | 6150/21179 · 2/153 | 6385/22618 · 2/153 |
| Cold GET | 691/2243 · 1/256 | 732/2336 · 1/256 |
| Hot GET | 349/1127 · 0/0 | 352/1136 · 0/0 |
| META | 1141/3659 · 2/103 | 1162/3822 · 2/103 |
| SCALAR | 862/2818 · 1/256 | 906/2945 · 1/256 |
| RESUME | 38597/140085 · 2/512 | 39572/142768 · 2/512 |
| NAV | 1144/3686 · 2/100 | 1163/3845 · 2/100 |
| INPUT | 825/2722 · 1/256 | 871/2838 · 1/256 |
| CONFIG | 1077/3436 · 2/103 | 1087/3550 · 2/103 |
| ASYNC | 1555/5280 · 1/41 | 1609/5615 · 1/41 |
| WAIT | 1102/3574 · 2/96 | 1135/3781 · 2/96 |
| STATUS | 635/1994 · 1/64 | 642/2067 · 1/64 |
| RESULT | 954/3187 · 1/256 | 1003/3312 · 1/256 |
| CLOSE | 945/3041 · 2/96 | 961/3173 · 2/96 |
| Native block |20410/67111 · 28/1826|22960/77053 · 31/1962|

The 689 linked bytes saved returned 768 application bytes (10.34% of the original reservation). Another page requires 247 more linked bytes. Install plus first OPEN moved from 5 requests/239 bytes to 6/271. Subsequent traffic is unchanged. Submit cycles rose 6.8%, hot GET 0.8%, resume 1.9% and the native workload 14.8%. Stack peaks for install/core/native moved from 14/16/20 to 10/18/20 bytes. Native SIOV measured 116.36–117.47 vs 108.22–110.19 ms including host bridge overhead. Current cancel/capacity process VmHWM was 12,220/11,520 KiB in A and 12,340/11,916 in B. These measurements include the whole process and give no embedded RAM, flash or physical timing estimate.

## Installation, rollback and limits

Follow the [install guide](../qhandler/README.md) with a private NetSIO configuration and an unused temporary directory. From the extracted private tree, with INI pointing at that configuration, start the matched PC first.

~~~sh
sample=$(mktemp -d)
export FUJINET_CONSOLE_DB="$sample/books-demo.db"
sqlite3 -bail "$FUJINET_CONSOLE_DB" < examples/atari/books.sql
unset FUJINET_DEMO_DB FUJINET_QUERY_MAX_ROWS FUJINET_QUERY_MAX_COLUMNS
unset FUJINET_QUERY_MANAGED FUJINET_QUERY_CATALOG FUJINET_QUERY_MANAGED_WRITES FUJINET_QUERY_ERRORS
unset FUJINET_QUERY_WRITES FUJINET_CONSOLE_WRITES FUJINET_CONSOLE_ROOT FUJINET_QUERY_ARCHIVE_DB
cd "$W/ON/dist"
./run-fujinet -c "$INI"
~~~

Cold boot D1 with FujiQ-v1.18.1-p1.atr and BASIC enabled. Use ENTER "D:HELLO.LST" then RUN. Only for the reseeded writable matrix set FUJINET_QUERY_WRITES=disposable before starting the service. For the local matrix use fresh copies of the live scripts with ../dist and ../off/dist from ON and OFF, export fuji pointing to the extracted tree and d to the private emulator fixture containing q.atdevice, default.ini, ROMs and shot.ps1, then run bash matrix.sh in each copy. Preserve captured DBs outside the new working directories.

Repeat install keeps the first resident. To roll back, reconcile outstanding writes, finish transactions and close clients. Restore private 7b5b599d2ba71bc4224d2f5994abfa2a6f2f2d0b and firmware 16b26c7b6199399e8da51cee11b91fd1dc0990a6 in separate trees. Restart the original 1.18.0 service and cold boot its matching disk. No schema migration.

Review of the reference, compatibility notes, README, BASIC examples, install flow and console guide found no required contract changes. No physical SIO, stock 800 OS B, alternate DOS, manual DUP, NDEV coexistence or special low-memory qualification. The 40 KiB case covers HELLO only. M7b needs hardware and embedded backend work including storage, locking, durability, memory and timing tests. Builds excluding Q cannot validate that backend. No hardware release or distribution.
