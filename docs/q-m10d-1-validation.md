# M10d-1 worker proof

## Design recorded before implementation

Baseline private main 8ab5651 above eb35122, firmware fuji-development 02c7a0db5. Repeated the M10c held-journal ROM gate against the original binary. Across gate and exhausted T/U/K trials, 94 SIOV calls measured 1705/2328/3306 microseconds (median/p95/max, excluding harness gap). The global flag rejects even unrelated T/U/K before the protocol can inspect a slot. Inspection already avoids it. Preview prepares read-only SQL and needs serialization with admin jobs but does not intrinsically need global native refusal. Leave shipping admission unchanged here.

One internal test job uses the monitor mailbox, worker and eight-result history. No HTTP admission or production controls. Drain accepted native requests, check catalog identity, saved revision, schema cookie and conflicts under existing admission. Require exact managed private file with no aliases or sidecars. Keep conflict and receipt reconciliation before discard. Reserve by canonical name on the worker. Serialize admin and catalog actions. Bound ordinary work between copy steps to one serviceClients round. Permit unrelated channel work and receipt delivery, deny target OPEN and state changes, retain materialized reads. Preserve START semantics and cancel on shutdown. SQLite progress only checks time, work and cancellation. Never service requests from a progress callback.

| Proposed proof limit | Reason |
|---|---|
| 1 job, 1 connection, 8 outcomes | Existing worker and mailbox |
| 1 ordinary table, 8 columns, 1 explicit index | Exact canonical DDL equality, no inferred constraints |
| 256 KiB input, 4096-byte pages, 256 output pages | Bound journal, replacement and atomic index work |
| 8 MiB available | Allow 1 MiB each for output, journal and scratch plus reserve |
| 4096 rows, 4096 bytes per row, 16 per slice | At most 64 KiB payload per copy slice |
| 128 KiB requested cache, memory temp, 2 million instructions, 10 s | Bound overall work separately from synchronous storage |
| 25 ms cooperative slice budget | Check at SQLite progress points, allow rollback to finish |

Prove one nullable column becoming required. Compare regenerated canonical definitions exactly. Stream by signed rowid, bind original values, compare storage class and bytes, rebuild named index, check integrity and final schema before single commit. Refuse unknown clauses and dependencies. Test old/new state independently including cancellation, stale tickets, lock and runtime failures. Compare held gate, native stress, original strict fixtures and fresh independent contents.

## Implemented contract

The proof is compiled by tests/sql_rebuild_build.sh only. It links four worker translation units with FN_REBUILD_TEST, tests/SqlRebuild.cpp and a local pipe controller in front of the existing Debug ON static library. No production queue action, HTTP route, UI or handler change. The test controller is the caller. It owns no database connections. Never deploy the test binary.

The controller accepts `start id name identity revision version "table" "column" "confirmation"`, `status` and `cancel id` via stdin. Obtain identity and revision from the managed entry and saved configuration, and version from the isolated reference database. The driver writes PROOF lines on stderr. Start uses the normal monitor statuses (202 accepted or same active packet, 200 retained replay, 409 conflict, 503 unavailable). Status is latest ID, phase (0 idle, 1 queued, 2 preparing, 3 copying or streaming verification, 4 replacing, 5 committing, 6 finished), copied rows and logical bytes, estimated SQLite instructions from progress callbacks, peak slice microseconds, commit microseconds, final cache bytes and terminal state. No invented total. Only the active or latest test snapshot is addressable here. Eight worker results retain normal replay behavior. Cancel returns 0 requested, 1 too late or 2 unknown. A mutex arbitrates entry to commit. No cancellation after that point. An uncertain cleanup fences further mutations via the existing damaged-store path. Restart requires independent verification. IDs are process-local and never a durable receipt.

Read-only preflight can inspect the committed schema during a local writer's journal lifetime. An initial attempt rejected that journal too early, masking an unresolved receipt. The corrected path checks receipts and fresh force consent before cleanup. Execution refuses any remaining sidecar. It checks effective managed root, catalog reservations, one owned file link, Linux identity, application ID, schema version, page geometry, format, settings revision and actual file movement. Administration authority is separate from attached-client policy. Shared catalog and settings actions are excluded. The single worker assigns a thread-local reservation before starting the write transaction. It briefly uses the global fence for admission and conflict handling, releases it for client rounds, and restores it for completion. Setting SQL_REBUILD_TEST_PACE adds a fixture-only interruptible wait up to 5 ms per yield. This extends overlap deliberately. It does not measure unpaced throughput.

Q requests are classified in perform/open on the worker. Target OPEN and target mutation or execution report Busy. Metadata, field access, position, seek and close remain available with normal restrictions. U, K and materialized buffers use the existing protocol. Console target execution and edits are refused and management C/K/U is conservatively unavailable during reservation. Unrelated open Q channels and already selected unrelated console work can run. START, reset and expiry keep their original cleanup behavior. A reset does not commit the worker transaction. Shutdown requests cancellation at a yield. No SQLite callback dispatches client work. A transfer queued in a final atomic interval can be serviced after release. Existing save guards still apply. An unrelated slow client, contention during admission, final DDL, commit and OS calls remain latency risks. Shipping short-operation fences and earlier sustained failures remain unchanged.

## Exact scope and adjustments

The only internal operation adds NOT NULL to one existing nullable non-key column. UTF-8 ordinary rowid tables must match regenerated quoted SQL byte for byte. INTEGER, REAL, NUMERIC, TEXT and BLOB declarations and existing NOT NULL are supported. Optional table-level INTEGER PRIMARY KEY and one single-column explicit ASC/DESC index, optionally UNIQUE. Primary key aliases, signed sparse rowids, storage classes, NULL elsewhere, embedded NUL text, empty and binary values are compared directly. A second ordered cursor pair verifies values and counts before dropping the old table. The random scratch name is checked under BEGIN IMMEDIATE. Recreate the index, compare final SQL, require cookie +3 or +4, integrity ok and stable identity before COMMIT. Foreign keys remain enabled. A single exact table definition excludes incoming and outgoing FKs. No default, CHECK, autoindex, trigger, view, generated or virtual column, expression/partial index, custom collation, AUTOINCREMENT, STRICT, WITHOUT ROWID or other table is accepted.

The initial 4096-row indexed trial exceeded 25 ms during atomic work and returned limit. Final cap is **512 indexed**, 4096 without index. Tests passed at both caps and refused the next row. The 4096-byte logical row charge includes rowid and each field including any key alias. The connection also limits records and SQL to 8192 bytes, 16 SQLite columns and zero attachments. File geometry and free space bound expected use. With 64 input pages at most, the proof permits 256 pages including source and replacement. Eight MiB free leaves room for the output, rollback pages, metadata and reserve. Memory temp storage and the cache target do not impose a hard process heap quota. SQLite instruction counts are estimates and the cooperative time check excludes client rounds. The transaction can outlast the deadline during blocking calls or rollback. No claim of per-device storage guarantees.

## Focused results and limitations

* Python history case passed invalid identity, same active ID, competing ID, eight-result eviction and stale replay. Sixteen additional cases exercised empty, mixed, quoted Unicode, signed rowid extremes with and without alias, unique descending index, both row limits, NULL, oversized value, stale version, cancellation, collation, CHECK, default, FK and partial index. The first replay assertion encountered transient monitor contention. The fixture now retries only the identical retained packet on 503. The earlier traces remain in engine.log and engine2.log.
* Twelve fault scenarios in faults2.log passed independent contents and integrity checks. Child killed during copy and at a held journal sync, graceful shutdown, busy reader preventing commit, cancellation before commit and late cancellation while commit owned the boundary. Injected SQLITE_FULL before drop, IOERR on ALTER and index recreation, IOERR on rollback, and fsync EIO on the journal. Failed rollback and sync reported uncertain. The tested late cancellation returned too late and the verified change committed. Synthetic return codes and process death cannot establish physical power-loss behavior.
* Paced 512-row sample peaked at 11,792 KiB RSS, nine open descriptors, 40,960 main bytes and 21,032 journal bytes. Cache measured 57,720 bytes at validation. Unpaced 4096 rows copied 86,838 charged bytes, approximately 157,100 progress-counted instructions and 140,408 cache bytes. Peak measured cooperative slice 665 µs, separate commit 16,589 µs in engine6.log. One earlier empty case measured 403,230 µs including synchronous completion under build load. No hard latency guarantee.
* Four session cases passed clean, dirty, partial and unconfirmed transaction flows. During a paced job target UPDATE and OPEN returned Busy. Stale Q save returned validation 18 and console V returned 0303. Fresh query succeeded, all 4096 values stayed 5, NOT NULL was visible and integrity passed. Transaction case returned unresolved, then conflict after K, then completed after scoped force. No change to resident binary or wire.
* Patched ROM stress started while the paced job was copying. Twenty-five independent BEGIN/update/COMMIT/read cycles advanced work from 5 to 30. Final stress2.log recorded 444 transfers, 103 unique T and 100 unique K identities, zero refusals, median/p95/max 1324/2358/3107 µs excluding the harness gap. Side retained all 4096 values and cookie +3. These are observed SIO call durations, not isolated queue times. Do not equate the held baseline gate with natural traffic or infer an uninterrupted service guarantee.

Unqualified cases include real low disk, allocation failure, separately exhausted VM instruction budget, absolute heap ceiling, exhaustive sidecar and dependency combinations, expiry races during active copies, target console force with multiple unrelated dirty handles, precise queue delay and physical storage. Existing lifecycle, policy, recovery, authentication and expiry fixtures cover production behavior separately. Revisit before any live enablement.

### Proposed conversion policy for M10d-2

Keep NULL only if allowed. Preserve BLOB as BLOB. Preserve TEXT bytes and spelling including leading zeros. Preserve signed 64-bit INTEGER exactly. Consider INTEGER to REAL only on exact round trip. Consider finite integral REAL to INTEGER only in range with exact round trip and an explicit signed-zero decision. Refuse implicit TEXT/numeric conversions, formatting changes, overflow, lossy affinity changes, fallback defaults and mixed representations pending review. Determine whether to allow explicit canonical decimal grammar, negative zero and UTF-8 normalization separately. No type conversion enabled here.

### Additional isolation and admission cases

Three more session scenarios passed. An unrelated transaction with a pending receipt reconciled K during copy, committed 8, saved 9 via its clean result and created another table. An attempted catalog drop was refused. A START reset rolled back the unrelated uncommitted change to 7 without promoting any partial target copy. A forced console transaction rolled back 42 and reopened with all values still 5. Original test assumptions that catalog OPEN would succeed during reservation and that a restricted forced console could edit without reopening were wrong. Corrected assertions explicitly require Busy and reopen, respectively.

Sixteen admission cases passed, including STRICT, WITHOUT ROWID, AUTOINCREMENT, 8 KiB pages, oversized main file, triggers, views, generated fields, incoming FK, expression index, virtual table, additional scratch-like table, extra autoindex schema, direct schema drift, competing writer, and rejection of rebuild on all three mutation routes. Rejections preserved names, hashes, timestamps and SQLite integrity. A STRICT fixture initially used an INTEGER for a BLOB field and was corrected to valid BLOB input.

### Loaded Altirra comparison

Used the M10c private 48K BASIC recorder with the proof child and release.atr. The first harness retained the obsolete process pipe during the emulator's startup restart. The failed attempt is in alt/lifecycle. The corrected recorder resolves the current child and starts the proof after five Q frames. In alt/retry, 4096 rows and 86,838 logical bytes completed in 2.643 seconds including deliberate pacing. Twenty-two frame starts overlapped the job. Side had identical rows and expected cookie +3. BASIC stored 12.5, integrity ok. All 66 frames matched. T 24 distinct, K nine distinct matching receipt identities, including one K2. M10c loaded comparison had 75 frames and nine additional U polls. Workloads differ.

| Firmware logged command duration, ms | Calls | Median | p95 | Max |
|---|---:|---:|---:|---:|
| M10c loaded | 75 | 5 | 54 | 91 |
| M10c during jobs | 58 | 5 | 54 | 91 |
| M10d-1 loaded | 66 | 6 | 52 | 54 |
| M10d-1 during job | 22 | 4 | 51 | 52 |

Computed from per-frame SIO CMD processed records and absolute HTTP or controller job intervals. Percentiles use floor of p times (count minus one). The serial transfer is included. No proof of hard latency, elimination of underlying contention, or equivalence of a paced copy and 73 short M10c jobs.

## Reproduction

Firmware base `02c7a0db5dee2a55b4378f6fde24884c3d08bb4c`, private base `8ab56513294653380e5b929f43847169844286e2`. Use F and Q for the respective sibling checkouts. Scratch W was /tmp/m10d1. Use a fresh directory on repeat. Toolchain, isolated ports, ROMs, py65, cc65, browser runtime, original media, monitor scripts and pinned comparisons follow [M10c](q-m10c-validation.md) and [M9c](q-m9c-validation.md#regression-commands). Never use a live configuration or data folder.

```bash
cd "$F"
source build/.venv/bin/activate
for t in default OFF ON; do
  a=()
  if test "$t" != default; then a=(-DFN_ENABLE_DATABASE=$t); fi
  cmake -S . -B "$W/$t" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug "${a[@]}"
done
bash /tmp/q-m10a/build.sh OFF ON
bash tests/sql_rebuild_build.sh "$W/ON" "$W/proof"
python3 -B tests/sql_rebuild.py "$W/proof"
source "$W/env"
export PYTHONPATH="$Q/tests/q-cio-m1:$F/tests:$PYTHONPATH"
T="$Q/tests/q-m10d1"
cd "$W"
mkdir baseline native
cp "$Q"/tests/q-m10b2a/{gate.c,native.py} "$Q/qhandler/QDEV.COM" baseline/
(cd baseline && patch -p1 <"$Q/tests/q-m10c/gate.c.patch" && gcc -shared -fPIC gate.c -ldl -o gate.so)
gcc -shared -fPIC "$T/failure.c" -ldl -o failure.so
gcc -shared -fPIC "$T/space.c" -ldl -o space.so
for t in faults admission limits policy_rebuild; do python3 -B "$T/$t.py" proof; done
for mode in clean dirty partial transaction unrelated reset console; do
  python3 -B "$T/sessions.py" "$W/proof" "$F" "$mode"
done
cp "$Q/tests/q-m10b2a/native.py" "$Q/qhandler/QDEV.COM" native/
(cd native && patch -p1 <"$T/native.patch" && python3 -B native.py "$W/assets" "$W/proof" stress)
```

Baseline timing used the original M10c gate variant in baseline with monotonic_ns around net.sio and `python3 -B native.py /tmp/m10c/assets /tmp/m10c/ON/dist gate $t` for empty, T, U and K. For the loaded test, copy the M10c extra fixture, set DIST to the proof directory, pipe stdin and stderr on both launch paths and pass `lambda:proc` to the supplied traffic function. In a disposable isolated-sd fixture directory use `TRAFFIC=retry TAG=-basic DISK=../link/release.atr KEYS='PRINT FRE(0)~NEW~ENTER \`D:RELEASE.LST\`~RUN~' TICKS=230 python3 -B retry.py 800`. Use literal Atari key delimiters around D:RELEASE.LST.

The reserve shim reported 7 MiB available without filling the filesystem. Admission returned unavailable. Stopping the isolated child during the first paced yield for 10.2 seconds exhausted the deadline, returned limit and rolled back. Policy fixtures changed application access to read, rejected the old revision, rebuilt under administrator authority and rejected a concurrent policy POST with 409. Read-only access remained in force. A same-name replacement with matching schema cookie failed the old identity check.

## Builds and regression

The clean ON and OFF binaries measured 8057759/132744/88168 and 6107225/111072/85432 text/data/BSS. Both match M10c with zero change. The test-only executable measured 8113255/132968/88568 including controller and injections (+55496/+224/+400). Default remained OFF. No SQLite, DatabaseService or SqlStore matches in OFF via nm -C. After adding the conditional test hooks, rebuilt the production fujinet target. Stripping debug sections and the build ID left only three dirty-version marker substitutions (02c7a0db5 to 02c7a0db*). The rebuilt ON suite passed all 76 again. No production browser or API extension, so no new UI screenshots.

Used an isolated local clone and copied the edited worker translation units and platformio.local.ini, then ran `PATH="$HOME/.platformio/penv/bin:$PATH" make build` and `CMAKE_BUILD_PARALLEL_LEVEL=8 make atari-lwm`. Default host passed 75. Q-excluded fujinet-atari-v1 built at unchanged 117300 RAM and 3470735 flash, with the existing 16 MB expected vs 2 MB found warning. No hardware, upload, flash, physical SIO or embedded SQL claim.

Followed M10c scripts in fresh W with a new environment file sourcing build/m9b/env and exporting J for the prior gate and W=/tmp/m10d1. Ran `bash prep.sh`, `bash tiers.sh live` and `bash run.sh core rom devices other probes pinned ctest`. Both postA/B executed `python3 -B ../postfault.py`. Verification used `python3 recheck.py liveA liveB`, `bash verify.sh`, and `python3 "$Q/tests/q-baseline/benchmark.py" link/resident.lst coreA coreB` compared with J/bench excluding only elapsed time. Initial frozen profiles use unchanged M10c archival inputs. Repeated the historical pairs separately via `bash /tmp/m10c/history.sh` in W/history with its own outputs. Recomputed profile.py --v1181 and --windows against the new pairs. Browser and service checks used the M10c recovery.sh and sql_schema.py, sql_admin.py, sql_catalog.py, sql_policy.py and sql_status.py --browser commands with W set to this scratch directory.

Both current rounds passed 76 ON/75 OFF, seven core, 27 ROM, six device, two disabled/admission and both mismatch directions. Console 265 and guide 82 each. Pinned and current negotiation, synthetic fault, bounds and lease checks passed. D1 and N1 immediately followed checksum, short and missing frames twice. The prior gate also exercised D1/N1 while administration held a journal sync. No separate ordinary device run inside the paced copy. Recovery reported 126 total, 43 fenced. HTTP, lifecycle, policy, M10c schema and browser checks passed. Benchmarks matched excluding elapsed. Frozen profiles matched 3596 CIO/4004 wire, 25 stored effects and Windows 338/370.

Strict Altirra first pair had **25/26 exact**. Pass A 48K BASIC frame 34 repeated U `79 55 01 00 cf` (67 vs 66). The strict verifier exited 1 at that comparison. Independent recheck.py confirmed all 26 SQLite integrity results and expected prices, including 12.5 on BASIC, 7.99 elsewhere. B matched 13/13. Isolated `bash repeat.sh A` matched 66/66. The original failure is retained. Earlier M10c frame and sustained M10b-2a failures remain documented. No automatic filtering or new baseline.

SHA-256

```text
d333c34c7996c2ac1351f0929aa84097e4cc0abfd9d60e5443f5130a5e77381a  ON/dist/fujinet
f5c24130add0de62b059b11ac9beeab3f4b6ea94157d7874d70a4c4a7924a319  OFF/dist/fujinet
5b73137554723a370cb507f1d7e4abcd2126db5a8869eb59b7b82622f8bbe5ec  ON/fujinet after relink
55adb6ce30707a7f6ef68113f79ec3c7484643b6bb3690922e4c731b794adb13  proof/fujinet
21357f8066c327ed767b413550a8d4da96dd67afbd2c9f842831b2b072bff1d3  firmware.bin
4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98  QDEV.COM
f146b6c926cc1714aea0bddb066011977848737df9cb6c39f1163c0ec9662674  FujiConsole.atr
c00fa0c57e9f7a4eb74b8e754f96a9a2e4b8187d28d92cd4491bd5ff05c923cd  block.atr
2ff43c135b6d38ec3cb137166e9eb8253d32dd96205254d21c9f472b51b53012  q.atr
ef79bbf665d904f1170e054c554a4153be765778ef705c9871c9dfddd31cecd7  release.atr
9c8b627f5a3acc1d340435b45546928daa62f2211a9827e80502f2aa01d0ecbe  core profile
d584eedc26ea2eae618b2696fd349df1a67073d70c56b52fb8aece1336d25c72  windows profile
```

The fresh historical replay completed seven core and 17 legacy cases twice, both profile comparisons and the archived Windows comparison. The pinned historical comparison SHA-256 was `6d60d6a1bffe6f7cd9863ae41dade5553416f2a3d796506ac4dc7401b33b55b6`. No archived fixtures were rewritten.

### Final complete Altirra repeat

Ran all 13 cases again in /tmp/m10d1/rerun/liveA using the same matrix, isolated ports, ROMs, release media and matched production binaries. All 13 matched, including 66 frames on 48K BASIC. With the unchanged passing B round and freshly replayed historical data linked into rerun, `python3 -B recheck.py liveA liveB` verified 26 exact traces, expected prices and independent integrity. `bash ../verify.sh` exited zero with the original strict comparisons. This was one additional complete A round, not two new rounds. Across the three complete rounds 38/39 traces matched. The isolated BASIC repeat and separate loaded run are excluded from that count. Original logs remain in liveA and liveB. The final packaged fault and session fixtures also passed all 12 and seven scenarios respectively.
