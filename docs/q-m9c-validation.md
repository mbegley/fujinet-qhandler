# M9c · QDEV.COM validation

2026-12-29 · [Handoff](../chat_to_chat/00080-chatgpt.md) · [Matched firmware and recovery](q-m9b-validation.md) · [Frozen comparisons](q-m8f-validation.md)

## Scope and pins

Private mbegley/fujinet-qhandler main started clean at ae405e7ffe625c8bfe854f0389f9a715f46a16cf. Its parent f862b521c9243a5ddd4fb20b5a9769177cf61049 is the accepted pre-handoff source. Personal firmware fuji-development and the M9b build worktree both remained at dbce0ada33c6a0b11adebaec6f40d9064735a8cb. No firmware changes or new dependencies.

The single distribution file moved via git mv from qhandler/QHANDLER.XEX to qhandler/QDEV.COM. Build output, both Q packagers, current ROM driver, baseline runner, install and download references follow that name. The extension denotes the same Atari segmented executable. All assembly, banners, handler identity 1.18.1, signature $24, wire 3.0/profile 1 and service metadata 1.0.0 survive unchanged. The examples/xex glob supplies separate clients only.

The case-insensitive inventory included indirect consumers in adapter.py, windows.py, lazy.py, historical.py and replay.py. The active runner stages current inputs as QDEV.COM, even with --handler, and the ROM driver has no filename fallback. Intentional old-name uses follow.

* Archived correspondence, development log, M8f/M9b evidence and this provenance record retain their names. Frozen q-baseline/manifest.json, stage.sh and its archived source build still use QHANDLER.XEX. Original core and profile digests are unchanged.
* The current runner's legacy branch selects each versioned QHANDLER.XEX and explicitly requests --archived-handler. The matched legacy acceptance tier uses the original staged runner, historical service and original driver. The reverse mismatch uses that same staged client with the current service.
* tests/q-m8d/run.sh and check.py operate on archived M8c products. Use 04e6b3975394b26f325c91190b466efb82a1be9a for historical live selector checks. tests/q-m8d3/run.sh and size.py are historical sketch tools for 3459d7faa5b40845dd6081f779c09dcc0d51d2da. Their original filenames are documented. The separate production faults.py consumes resident links.

## Reproduction

Use the private WSL2 environment, Python 3.12.3, py65 1.2.0 and Ubuntu cc65 2.19-1 (V2.18 tools) from M9b. W was /tmp/q-m9c. Choose a new private directory on repetition. Only the M9b binary trees were reused for current service tests. The enabled and disabled Atari Debug builds retained the original hashes and default OFF.

~~~bash
set -eu
cd "$HOME/atari/fujinet-firmware"
source build/m9b/env
export J=$W W=$(mktemp -d)
cd "$Q"
git show f862b521c9243a5ddd4fb20b5a9769177cf61049:qhandler/QHANDLER.XEX >"$W/original"
cp -r "$J/assets" "$W/"
bash tests/q-baseline/stage.sh "$W/a" "$F/build/m8/assets"
python3 qhandler/build.py "$W/link"
sh examples/atari/build-console.sh "$W/console"
python3 qhandler/package.py "$W/assets/dos.atr" "$W/link/q.atr"
python3 tests/q-cio-m1/release_disk.py "$W/assets/dos.atr" "$W/link/release.atr"
python3 tests/q-cio-m1/release_disk.py "$W/assets/dos.atr" "$W/link/block.atr" --native
python3 examples/atari/package-console.py "$W/assets/dos.atr" "$W/link/FujiConsole.atr"
cmp "$W/original" qhandler/QDEV.COM
cmp qhandler/QDEV.COM "$W/link/QDEV.COM"
cd "$W"
for p in link/{*.atr,*.bin,*.lst,*.lbl,payload.inc} console/console.{xex,map,lbl} assets/dos.atr; do
    cmp "$p" "$J/$p"
done
sha256sum original link/{QDEV.COM,*.bin,payload.inc,*.atr} console/console.xex assets/dos.atr "$J"/{ON,OFF}/dist/fujinet
~~~

### SHA-256 and disk readback

~~~text
4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98  original
4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98  qhandler/QDEV.COM
4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98  link/QDEV.COM
50aa7d53ab9635a1ff7704dbc14af38b7849321f80a421f45663e6bfc45cddb9  link/loader.bin
83977c890203efcabb7d6282dbbf1d09aedee12da5c117e633ee93360a5ac115  link/resident.bin
04d3f73d12cf7f4a433362df6e30286880fcf8bd362c646b99aba4097572b901  link/payload.inc
f146b6c926cc1714aea0bddb066011977848737df9cb6c39f1163c0ec9662674  link/FujiConsole.atr
c00fa0c57e9f7a4eb74b8e754f96a9a2e4b8187d28d92cd4491bd5ff05c923cd  link/block.atr
2ff43c135b6d38ec3cb137166e9eb8253d32dd96205254d21c9f472b51b53012  link/q.atr
ef79bbf665d904f1170e054c554a4153be765778ef705c9871c9dfddd31cecd7  link/release.atr
8e73e09b6004ed72f405926c9c064071079202c88420d2538c4ebc8a0aa11470  console/console.xex
9b78d9f276e58ee5ac13a9cab252a0de98116e9d4fe87fbdd80b1a40b3ddfcb7  assets/dos.atr
080c6574df45cae5e02cfd4c2133ee52ebc3bd91a2db27d54193a9a5a25b41d2  ON/dist/fujinet
6b9b37a42da0f35f46dafcb13b011d34265eba9798273ebdece1eeab00e29dda  OFF/dist/fujinet
~~~

All compared bytes matched, including listings, map and labels. The original DOS template was unchanged. The packager checked directory entries, chains and allocation. A second read of the saved files using qhandler.package.read_file verified unique entries, chain contents and a single AUTORUN.SYS per disk. No disk contained a separately named handler.

| Image | Entries | AUTORUN.SYS bytes | Verified contents |
|---|---:|---:|---|
| q.atr (FujiQ-v1.18.1-p1.atr) |50|9282|QDEV.COM, 46 sample listings on disk|
| release.atr |5|9282|QDEV.COM, RELEASE.LST alongside|
| block.atr |4|10061|Installer RUNAD replaced by INITAD at $6000, followed by block.xex without its initial FFFF marker|
| FujiConsole.atr |4|20209|Unchanged console.xex|

### Regression commands

Use the M9b private paths above. M is build/m7 and B is build/m8f. Stage the original M8a and candidate in separate directories as in [M9b](q-m9b-validation.md). The local invocations below use the existing test entry points. Run each probe in a separate empty directory under probeA or probeB with a sibling copy of J/ON/dist. Copy QDEV.COM into the probe directories. For the pinned version and lazy probes use B/pinned/dist instead. The historical Windows captures use the archived M8c script with the M8a QHANDLER.XEX and M/dist next to their working directories.

~~~bash
T=$Q/tests/q-baseline
A=$W/a
H=$Q/qhandler/QDEV.COM
assets=$W/assets
for n in A B; do
    for t in ON OFF; do ctest --test-dir "$J/$t" --output-on-failure; done
    for t in core legacy; do
        python3 "$A/src/tests/q-baseline/run.py" "$t" "$A/assets" "$M/dist" "$A/$t$n"
    done
    for t in core rom devices; do
        python3 "$T/run.py" "$t" "$assets" "$J/ON/dist" "$W/$t$n" --handler "$H"
    done
    python3 "$T/run.py" off "$assets" "$J/OFF/dist" "$W/off$n" --handler "$H"
    python3 "$T/run.py" old "$assets" "$M/dist" "$W/old$n" --handler "$H"
    python3 "$A/src/tests/q-baseline/run.py" old "$A/assets" "$J/ON/dist" "$W/oldClient$n"
    python3 "$Q/tests/q-m8d3/faults.py" "$B/prev/link" "$W/link"
    python3 "$Q/tests/q-cio-m1/install_bounds.py" "$H" "$W/core$n/paths/wire.jsonl" 26 "$B/prev/link/QHANDLER.XEX" 27
    python3 "$T/profile.py" "$A/core$n" "$W/core$n" --v1181 --check "$T/profile1-1181.json"
done
python3 "$T/compare.py" "$A/coreA" "$A/coreB" --check "$T/core.json"
python3 "$T/benchmark.py" "$W/link/resident.lst" "$W/coreA" "$W/coreB"
python3 "$T/run.py" core "$assets" "$J/ON/dist" "$W/defaultCore"
python3 "$T/profile.py" "$A/coreA" "$W/defaultCore" --v1181 --check "$T/profile1-1181.json"
~~~

Run the following in the respective probe directories for each pass n. Repeat lazy and versions with --pinned against the original 1.18.0 service. Keep the M8a historical environment from M9b history.sh for the first command.

~~~bash
python3 "$F/build/m8d/c/src/tests/q-baseline/windows.py" "$A/assets/ATARIBAS.ROM" "$A/assets/ATARIXL.ROM"
python3 "$T/windows.py" "$assets/ATARIBAS.ROM" "$assets/ATARIXL.ROM"
python3 "$T/lazy.py" "$assets/ATARIBAS.ROM" "$assets/ATARIXL.ROM"
python3 "$T/versions.py"
python3 "$T/expiry.py"
python3 "$T/profile.py" "$A/windows$n" "$W/probe$n/windows" --windows --v1181 --check "$T/profile1-1181-windows.json"
~~~

For the emulator use the [M9b matrix](q-m9b-validation.md#regression-evidence) with the new link disks, private ports 11278/20178 and 11279/20179, W/dist and W/off/dist copies and empty isolated SD roots. Set hub.py’s bridge path to F/build/fuji-demo/test-bridge/fujinet-bridge for scratch outside the firmware tree. Run bash matrix.sh from each live directory. Scratch logs, disk checks, scripts, screenshots and disposable DBs remain local under W. No licensed assets are checked in.

## Results

| Gate | A | B |
|---|---:|---:|
| M9b CTest ON / OFF |76/76 and 75/75|76/76 and 75/75|
| Staged M8a core / legacy |7/7 and 17/17|7/7 and 17/17|
| Candidate core / ROM |7/7 and 27/27|7/7 and 27/27|
| Devices / OFF |6/6 and 2/2|6/6 and 2/2|
| Opposite mismatches |2/2|2/2|
| Console commands / guide inputs |265 / 82|265 / 82|
| Mixed enabled / disabled requests |4000 / 2000|4000 / 2000|

* The staged historical suite used the M8a service and archived handlers with no candidate substitution. Both historical passes exited 0. A separate path-only check intercepted the current runner at process launch and checked all 17 staged names and bytes with a nonexistent candidate argument. All current core, ROM, devices, OFF and mismatch staging directories for the current client contained the exact new file with no old-name alias. The extra default-path core passed 7/7 and matched the candidate digest.
* Original M8a comparison 6d60d6a1bffe6f7cd9863ae41dade5553416f2a3d796506ac4dc7401b33b55b6. Candidate core 9c8b627f5a3acc1d340435b45546928daa62f2211a9827e80502f2aa01d0ecbe. Windows d584eedc26ea2eae618b2696fd349df1a67073d70c56b52fb8aece1336d25c72. Each pass preserved 3596 CIO observations including 157 faults, 25 price effects, 22 SQL cases and three negative checks. M8a → current wire 3999 → 4004, Windows CIO 338 each and wire 369 → 370. Only previously reviewed H/deferred START, version, framing and META output exceptions apply.
* Installer exact $4500 passed and +1 refused. HATABS, duplicate installs, signature, stack and canaries passed. Synthetic production cancelPending made exactly two K2 attempts. Live recovery, replay, M0, process, loopback, malformed frames and pinned/current admission checks passed. Expiry rolled back after 120 probe pairs in 60.251 and 60.256 seconds. Both additional postfault.py runs passed immediate D1 and N1 reads after checksum failure, short data and absent checksum.
* Resident 5734 code + 913 data = 6647 bytes, 26 pages/6656 reserved, 9 slack, 1009 fixups and 9270 staged bytes. No instruction, cycle, stack, SIO call or byte differences from the M9b benchmark. Boot and first OPEN still total 6/271, later OPEN 2/103. Native block excluding installation held at 22960 instructions, 77053 cycles, peak 20 stack bytes, 31 calls and 1962 bytes. Native SIOV bridge time varied from 102.63 to 109.09 ms versus 106.48 to 114.24 ms at M9b. These are host timings.

### Execution interruptions

The first 48 KiB BASIC write capture showed unrelated keyboard input at READY. Only the installer H ran and the price stayed at 7.99. Retained liveA/800-basic separately. Repeating exactly that case on 11280/20180 in retryA produced 66 calls, SAVED 12.5 and DONE 42. The first emulator shell exited 143 during the XL disabled case. Closed only its remaining temporary instance and repeated disabled and console in resumedA with fresh fixtures. The original candidate shell also returned 143 after all 14 tier completion markers. The signal source was undetermined. No test deadline, input or expectation was changed.

Repeated all seven candidate tiers twice under W/rerun in fresh directories against the same builds. The aggregate shell exited 0. Both reruns matched all test counts, statuses, profile digests and benchmark CPU/stack/transport measurements. The second complete emulator pass also exited 0. The original interruptions remain recorded above.

### Emulator and database results

Altirra 4.40 NTSC and DOS 2.5 passed 13/13 cases in A after the repeats and 13/13 in B. verifiedA indexes the completed A cases. All 26 ordered device $79 command-frame sequences matched the corresponding M9b logs. Each selected database passed an independent read-only SQLite PRAGMA integrity_check. SELECT price FROM books WHERE id=1 returned 12.5 on the four RELEASE runs and 7.99 on the other 22. The interrupted extra BASIC fixture also passed integrity_check.

* 48 KiB replacement-OS 800 and 64 KiB stock XL Rev 2 with Rev C BASIC each reported MEMLO 14080 and FRE 25614. Idle used one H, HELLO showed row 1 at 7.99, RELEASE completed in 66 requests and native BLOCK OK 136/10 RAW 3 in 32.
* Representative 40 KiB and Altirra BASIC HELLO passed. XL WARMSV between HELLO runs took 25 calls. Disabled service left MEMLO 7276 and FRE 32418. Amber 40-column SQL Manager returned 42 for SELECT 42.

### Recovery and limits

The previous checkout is recoverable at ae405e7ffe625c8bfe854f0389f9a715f46a16cf. To reproduce the old distribution, use a separate checkout there with its original scripts. Disk bytes and firmware are unchanged. No deployment or data migration is needed. Continue to cold boot supported DOS 2.5 images. Do not load over live BASIC, a resident program or DUP. No new DOS, manual loading, COL80, physical SIO or embedded Q qualification. Hold M10 and all migration/import work for separate approval.
