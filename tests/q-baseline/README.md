# M8a test design and coverage ledger

Proposed before collecting transcripts. The [reference](../../qhandler/reference.md) defines the actions and property numbers. Rows describe obligations, not passes. Each scenario starts with fresh books.sql unless it declares an ordered sequence. Run short checks first.

|Tier and ID|Prior evidence to reuse|Additional oracle or gap|
|---|---|---|
|Portable SQL (seconds)|DatabaseTests, independent SQLite|Explicit typed literals, duplicates, extrema, joins, aggregates, subqueries, aliases, empty results, encoding and precision. Check type and value, including empty BLOB versus NULL.|
|Service (minutes)|ON/OFF CTest, QueryProtocol, recovery.py process and mixed controls|Keep all eight slots, grants, quotas, spool accounting, collision/replay, START, T/U/K1/K2/Y, barriers, expiry and crash schedules. Verify DB effect separately.|
|INSTALL (ROM, minutes)|rom_test.Handler.install, release_check|Missing/old service, repeat/signature, full/occupied, low memory, DOSINI, IOCB0 and DCB. Check canaries and stack.|
|MASK (ROM)|blocks, catalog_checks, bootstrap, gate 0–3|CIO 3/12 Q:/Q1:, AUX1 and all 256 AUX2 values, ordinary and special aliases. XIO 70 GET/SET sweep fixed permissions, rejection and unchanged effective flags.|
|READ (ROM)|blocks, traversal, fields, metadata, binary, BASIC listings|5/7/9/11/13, 37/38, 64.1–6, 65, 66.0–1, 67.0–2, 68.1–3. Compare typed payloads across 224/256 boundaries, partial counts, EOF, eviction, offsets and latches.|
|META (ROM)|metadata, mutations, saves, edits, catalog_checks|69 categories 1:1–12, 2:1–7, 3:1–18, 4:1–10, 5:1–10, 6:1–7, 7:1–23, 8:1–6, 9:1–10. Audit selectors r,c,d,i,f, failed slot, pages, invalid and unknown.|
|WRITE (ROM)|writes, edits, saves, bind, reload, raw, raw-save, stream|71.1, 72.2/4, 74 types 0–4, 75 ordinal/name, 76, 77.1–3, 78–80, 81–84, 85 replace/append × text/blob, 86–87. Check conflict, poison, abandoned edits and rollback independently.|
|LIFE (ROM)|async, cancel, recovery, low/default-capacity/capacity|72.1 and illegal 3, 73 zero/deadline, BREAK, unknown, stale, loss, busy and confirmation. Preserve explicit fault order.|
|System (long)|M0, legacy clients, console, guide, release disks, M7a Altirra profiles|48/64 KiB AUTORUN, HELLO, native, writable BASIC, other devices. Manual DUP and 16 KiB unsupported. Hardware deferred.|
|Metrics (separate)|release_check, linker listing, VmHWM|CPU steps/cycles, SIO calls and bytes, latency, stack and group sizes outside equality.|

Compare exact bytes, statuses, counts, DVSTAT, typed DB values and ordered events. Only unordered SQL results use a typed multiset with multiplicity. Assign random tokens first-seen bijective labels per run (A,B,A becomes 1,2,1). Keep zero distinct. For unscheduled core polling only, omit zero or more U BUSY samples after requiring an uninterrupted matching terminal U (same case, command, slot, size, transport status and first 20 bytes). Retain every raw observation locally. Never collapse scheduled faults. Keep elapsed time, paths, PID, ports, addresses and build IDs in separate evidence. No whitespace or float rounding. Compare same-wire packets separately from application behavior.

Reviewed [sqltest](https://github.com/elliotchance/sqltest/tree/1951ddffaef7943c4efd68926a1e7b90b746eca9) at 1951ddffaef7943c4efd68926a1e7b90b746eca9. Elliot Chance's code carries MIT terms (2023). The README describes standards-derived BNF and separate redistribution constraints. No corpus or grammar imported. Use original SQLite expressions and relational cases. Dialect support and Q policy (including single statement and writable RETURNING restrictions) require separate expectations.

## Reproduction

From the fujinet-qhandler root, use Linux Python 3.12 with py65 1.2.0, localhost UDP/TCP, and no Python optimization. Set ASSETS to a private folder with ATARIBAS.ROM and ATARIXL.ROM, plus console.lbl from `sh examples/atari/build-console.sh "$ASSETS"`. Compare its XEX to examples/xex/console.xex. Place the historical handlers under ASSETS using the relative paths in [manifest.json](manifest.json). Missing assets fail the relevant tier. Use the [client build](../../qhandler/compatibility.md#reproduce-the-client-checks) and set LINK to its output directory. DOS is only needed for the disk profiles. Never supply live databases or an active emulator profile.

Use separate Atari Debug dist trees with FN_ENABLE_DATABASE ON, OFF and an archived M6a service for ON, OFF and OLD. Use the same absolute paths for both repetitions. WORK is a new empty output root outside source control. Use each run.py invocation as a tier entry point. Each subprocess has a 360 second deadline, unique cwd and private SD/config. Keep the output for diagnosis. Failures stop the tier. Use --handler PATH to select a candidate without changing the reference. Current tests default to `qhandler/QDEV.COM` and stage it as `QDEV.COM`. The legacy tier selects each archived `QHANDLER.XEX` explicitly. For matched wire-2 regressions use the staged M8a runner, ROM driver and service together.

```sh
set -eu
T=tests/q-baseline
mkdir -p "$WORK"
python3 "$T/cases.py"
for pass in A B; do
    for tier in core rom devices legacy; do
        python3 "$T/run.py" "$tier" "$ASSETS" "$ON" "$WORK/$tier$pass"
    done
    python3 "$T/run.py" off "$ASSETS" "$OFF" "$WORK/off$pass"
    python3 "$T/run.py" old "$ASSETS" "$OLD" "$WORK/old$pass"
done
python3 "$T/compare.py" "$WORK/coreA" "$WORK/coreB" --check "$T/core.json"
python3 "$T/benchmark.py" "$LINK/resident.lst" "$WORK/coreA" "$WORK/coreB"
```

Run CTest separately with the firmware build venv active, once per ON and OFF build directory per pass (`ctest --test-dir "$BUILD" --output-on-failure`). Repeat manual full emulator checks using the [matrix](../../qhandler/compatibility.md) on isolated ports and disposable fixtures. Boot q.atr and run HELLO, then cold boot release.atr, ENTER "D:RELEASE.LST", RUN and verify SAVE independently. Reseed and boot block.atr. Do not install from live DUP. The real ROM probe intercepts SIOV. The release clients also run through the full emulator. See [results](results.md) for scope.

## Comparison boundary

[core.json](core.json) pins sorted-key JSONL SHA-256 digests, preserving line order. The comparator first compares the complete records and reports the first difference by stream and index. It then verifies the agreed digests. Retain raw cio.jsonl, wire.jsonl, metrics.jsonl, test.log and q.log locally. No automatic golden update. Recreate the reference from the pinned revision and input hashes. Any change to test inputs or expectations requires review and both complete runs again.

The paths, names, properties, rows and masks cases record exact IOCB data, request and return counts, native status, STATUS bytes and intercepted wire payloads. For example OPEN input 513a9b with count 3 now yields 170, and length 2 gives 132. Identity substitutions at packet bytes 4–11 and U bytes 48–55 share one map per stream. Binary row values compare little-endian tags and lengths with exact IEEE-754 or integer bytes. The duplicates case also verifies an unordered multiset independently. Its raw sequential delivery remains recorded for the pinned SQLite build.

Fault schedules in recovery.py retain their original assertions and raw logs. Native fault CIO records and the independent write_test mutation sequence compare exactly. BUSY counts in those logs are diagnostic. Scheduled fault wire packets are checked in the harness rather than included in the core wire digest. Other ROM modes, BASIC text, console, old clients, process tests and CTests retain their independent assertions and logs. Their variable runtime, startup tokens and output formatting do not become global transcript targets. The installed signature, version reporting and allocation assertions still check this build. Review intentional version changes separately before applying to another version.

For the reference checkout run `python3 tests/q-baseline/verify.py "$ASSETS" "$LINK"` with dos.atr also in ASSETS and all three generated disks (q.atr, release.atr, block.atr) in LINK. The manifest records local PC executable hashes separately for provenance. Rebuilt Debug executables can include checkout-specific debug paths. Keep historical client binaries local and recover by digest from existing private builds. Never replace a missing old-image test with a current client.

## Accepted M8a staging for M8b

From the fujinet-qhandler checkout with cc65 configured and private inputs as above, run
`bash tests/q-baseline/stage.sh "$WORK/ref" "$ASSETS"` with a new output path.
The manifest now identifies 2b2d4dc as the committed input. The staging script
takes the console source, test, executable and associated docs from its parent
a29c5d0, regenerates the labels, and extracts the log prefix before the amber
entry. The original hashes verify those choices. Only provenance fields changed.
Run the core tier from the staged src tree with ref/assets and the pinned ON
dist. Compare two fresh outputs with staged core.json. Keep this tree separate
from candidates and use freshly built amber labels for current console tests.

## Additional M8c checks

Set `FUJI` to the absolute path of the fujinet-qhandler checkout. Keep windows.py outside the frozen core. In each of two new working directories
with a sibling dist containing the pinned enabled PC build, use QHANDLER.XEX with the historical
Windows script and staged M8a sources, then QDEV.COM with the current script. With py65 and examples/atari on
PYTHONPATH, run from each directory using absolute paths.

```sh
python3 "$FUJI/tests/q-baseline/windows.py" "$ASSETS/ATARIBAS.ROM" "$ASSETS/ATARIXL.ROM"
python3 "$FUJI/tests/q-baseline/windows.py" --compare "$REFERENCE" "$CANDIDATE"
```

Run the comparison once both captures exist. The test temporarily lends IOCB 0
to Q after installation, restores the editor, and validates unchanged books
through rom_test. For relocation run from fujinet-qhandler with each corresponding image
and page count (29, 28, 27) using the same reference exchange.

```sh
python3 tests/q-cio-m1/install_bounds.py "$IMAGE" "$REFERENCE_CORE/paths/wire.jsonl" "$PAGES"
```

## Profile 1 candidate

Keep the staged wire 2 sources, executable, raw run and comparator together.
For 1.18.0 captures use the M8d-2 checkout and its ROM expectations.
Run the core tier and windows.py separately with the matching PC service. From this
directory compare the corresponding raw directories with assertions enabled.

```sh
python3 profile.py "$OLD_CORE" "$NEW_CORE" --check profile1.json
python3 profile.py "$OLD_WINDOWS" "$NEW_WINDOWS" --windows --check profile1-windows.json
```

Use the archived implementation for start_loss.py and historical clients.
Run lazy.py and expiry.py by absolute path in separate fresh working directories
with ../dist/fujinet from the new build and the ROM fixture environment used by
run.py. Copy QDEV.COM into the lazy working directory. Allow over a minute
for expiry.py. Use an isolated loopback port with no competing service.

For current 1.18.1 captures only the START patch word and named META 8,5
output change. Keep the two original profile 1 digests intact.

```sh
python3 profile.py "$OLD_CORE" "$NEW_CORE" --v1181 --check profile1-1181.json
python3 profile.py "$OLD_WINDOWS" "$NEW_WINDOWS" --v1181 --windows --check profile1-1181-windows.json
```

Run versions.py with the corrected service to check version extremes, malformed
admission and old receipts. Use --pinned for versions.py or lazy.py only with
the original 1.18.0 service. The latter loads the actual 1.18.1 client and
maps a rejected SIO write to 144 in the ROM interception layer. Both must leave
the earlier writer able to commit. Run tests/q-m8d3/faults.py with accepted
and candidate link directories as its two arguments for synthetic packet tests.
The same two executable images can be checked for mixed duplicate installs by appending
the other executable path and its page count to install_bounds.py's normal arguments.
