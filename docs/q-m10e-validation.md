# M10e integrated PC stabilization

2026-12-31. Clean starting heads fujinet-firmware fuji-development 63088ea3d4bf25ca7b94754d0203565e3e05d698 and fujinet-qhandler main 2a58a7b4317362a6b4c3e73a72823599c8ca5b97. Read 00096 from local origin/main 61b5492. Work remains uncommitted. No sync, upstream operation, live restart, upload or publication.

## Findings

Use the [quick start](q-m10e-quickstart.md) and [validation entry point](../tests/q-m10e/validate.sh). New Debug builds in a fresh root, isolated INI and private storage. Confirmed alias-only startup, restart and schema creation without Q managed grants. Existing catalog, policy, status, schema, password, hostile markup and browser checks passed. Baseline [screenshots](images/m10d2/validated.png). Current [storage](images/m10e/setup.png), [permissions](images/m10e/permissions-mobile.png), [preview](images/m10e/validated.png), [expiry](images/m10e/expired.png), [failure](images/m10e/diagnostics-mobile.png) and [reopened result](images/m10e/reconnected.png). The browser disabled Apply at 30 seconds, revalidated explicitly and required the name again. The server independently enforces expiry and rechecks under lock. Admin links to active and retained validation jobs. No row previews on summaries. Unknown, cancelled, stale, failed, discarded, uncertain and confirmed outcomes remain distinct. Tested cancel during delayed copy, closure and reconnect during real commit, Force conflict, password rotation/logout, wrong origin, headers and body. Did not wait for authenticated cookie idle expiry during a job.

## Capacity decision

Retain the exact [M10d-2 limits](q-m10d-2-validation.md). Source cap 256 KiB across all tables, 4 KiB pages, nonsparse UTF-8 DELETE journal, 8 MiB admission floor, 256 pages per main or TEMP database, 128 KiB requested cache, 8 fields, 4096 logical bytes per row, 4096 rows or 512 with an explicit index or proposed UNIQUE group. No change to general SQL or direct DDL. One worker yields every 16 rows. Cooperative 25 ms step, estimated 2M VM instructions, 10 seconds overall excluding uninterruptible completion. 2048-byte request and eight volatile outcomes. New bounded limit reason codes improve feedback without changing policy.

Fixture-only wider link allowed 4 MiB sources, 2048 pages, 50k rows, 20M instructions and 1 s steps. On a throwaway independent target the streaming variant dropped and recreated the exact fixture index on the scratch destination inside the transaction, with a five-step cookie check. It only understands the test index. No production path or control. All successful experiments compared actual rows, rowids, types, explicit index, new definition and integrity. Refusals compared old state. The 10-row target alongside 300 KiB of unrelated data was refused at baseline, successful only in the wide link with unrelated bytes intact. Both 513-row indexed and UNIQUE proposals returned indexedRows. Results are samples, not guarantees.

| Rows / mode | Preview ms | Apply ms | Index ms | Verify ms | Peak step ms | Commit ms |
|---|---:|---:|---:|---:|---:|---:|
| 0 |6.72|10.55|0|0.10|0.42|3.78|
| 40 × 4060-byte blobs |7.62|36.46|0|0.15|16.53|9.19|
| 512 indexed |10.45|17.31|0.17|0.33|0.75|6.79|
| 4096 plain |24.82|35.05|0|0.51|0.85|13.05|
| 10k post-copy index |48.25|67.93|6.99|5.28|14.63|4.29|
| 10k streaming |43.22|78.54|0|3.94|12.19|11.20|
| 50k plain |162.69|265.02|0|4.47|5.35|14.87|
| 50k post-copy index |228.90|232.05|43.91|19.32|64.76|5.61|
| 50k streaming |200.65|302.49|0|22.29|23.82|18.95|
| 50k UNIQUE |188.00|240.17|0|18.89|19.78|9.58|

[Raw counters](../tests/q-m10e/scale.txt) give mode, rows, case, phase, state, reason, HTTP milliseconds, process high water KiB, sampled main and journal bytes, phase microseconds, TEMP end pages, estimated instructions, cache and SQLite heap bytes. Page count before rollback measures occupied TEMP pages, not peak allocator overhead. 50k indexed TEMP 460 pages, process 14112 KiB, main 2572288, journal 618048 bytes, SQLite apply heap 1815536, cache 140408 bytes and 2820400 VM. Streaming doubled sampled journal to 1220200 and used 2620500 VM. An earlier streaming run reached a 27.02 ms step. Indexed throughput about 8.1 MB/s of source vs 6.2 streaming. Do not relax limits.

Separate VM-only injection lowered the threshold to 10000 on apply. Pacing between slices exercised the real deadline at 10041 ms with 453 μs peak step. Three-page TEMP cap returned space. A SQLite hard heap limit of one byte during transfer failed safely. A prior additional 16 KiB allowance succeeded by shrinking cache. A process file-size cap first disconnected on SIGXFSZ. A fresh isolated child ignoring that signal returned uncertain on actual kernel write failure, independently old and intact. No private mount or FUSE device available. No volume filling. Retained sync, reader, identity, restart, policy, 5/250 ms delay, synthetic ENOSPC, low free space, failed rollback, creation, drop, index, ALTER, shutdown and kill checks. Actual quota-volume exhaustion at every stage, power cuts, SD and physical SIO remain unqualified. Exact cancellation at every internal instruction boundary remains untested.

## Concurrency

[Raw latency summary](../tests/q-m10e/latency.txt) lists transfer count, median/p95/max μs, refusals, final value and independent integrity. Each fresh ROM case aimed for 25 transactions from 5 to 30. Three idle runs completed without refusals. Loaded with 16 alternating rebuilds, runs one and three stopped with CIO 139 and value 11. Run two reached 30 with ten refusals. The same M10d-2 binary workload reached 30, 12, 30. Preserve all failures, including earlier M10b-2a sustained results. No evidence this is newly introduced, no proof of scheduling cause. A separate timing link recorded 16 previews and applies. Queue median/max μs 76/984 and 77/9355, worker duration 13083/31712 and 21198/38279, initial admission fence 813/2861 and 1357/4177. No change to admission, retries, packet format or concurrency. Schedule schema changes between client operations.

Paced fixture verified idle, partial upload and open transaction expiry at 60.8 seconds during copying with an independent writer and unchanged value. Initial silent wait lost hub contact, so maintained H compatibility probes. Production fixtures checked target Busy, stale Q save and fresh query, console stale save, unresolved receipts and K reconciliation, unrelated transactions, reset, D1/N1 during delayed copy and after malformed traffic. Force rolled back the target transaction. Immediate unrelated save was blocked until returning to demo. Both dirty handles then saved 41 and 42 independently. No implicit replay. The historical extra U at frame 34 followed a 36-byte T. Both reads completed about 65 ms apart before K. Logs lack payloads to distinguish busy polling from retry. Keep strict oracle unchanged.

## Regression and reproduction

Both full rounds passed 76 ON and 75 OFF CTests, 130 conversions, recovery 126 with 43 fenced, current 7 core / 27 ROM / 6 device, console 265 and guide 82, historical 7 core / 17 legacy, disabled/admission and mismatch directions, ABI and lease. Pinned initially lacked its archived dist directory. Restored the disposable fixture copy and reran both passes. Profiles matched 3596 CIO / 4004 wire and 25 effects, Windows 338/370. Benchmark unchanged excluding elapsed. Strict Altirra **26/26 on the first pair**. All integrity checks and prices correct, 12.5 for BASIC and 7.99 elsewhere. Historical 38/39 discrepancies remain recorded for both M10d rounds. QDEV rebuilt at 9282 bytes, 6647 resident, 26 pages, SHA-256 4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98. Reused canonical media. SHA-256 for FujiConsole, block, q and release respectively:

```text
f146b6c926cc1714aea0bddb066011977848737df9cb6c39f1163c0ec9662674
c00fa0c57e9f7a4eb74b8e754f96a9a2e4b8187d28d92cd4491bd5ff05c923cd
2ff43c135b6d38ec3cb137166e9eb8253d32dd96205254d21c9f472b51b53012
ef79bbf665d904f1170e054c554a4153be765778ef705c9871c9dfddd31cecd7
```

Follow the quick start for self-contained build and test commands. The new shell driver was syntax checked. Its component commands were run separately, not as a second end-to-end invocation. For the full historical gate reused [M10d-2 commands](q-m10d-2-validation.md#reproduction) with W=/tmp/m10e, M10d-2 scratch wrappers, M10c historical replay, M9b environment, archived services, pinned handlers, ROMs and Windows emulator. Ran tiers.sh live, run.sh core rom devices probes pinned, postfault.py twice, run.sh pinned other ctest, recheck.py liveA liveB, verify.sh and benchmark.py. The wrapper scripts, private ROMs and historical paths are external to the new fast-start workflow.

For extra Linux probes use a fresh W with ON as built by validate.sh and copy tests/q-m10e Python files there. Export F, Q and PYTHONPATH as in the driver. Run python3 link_probe.py then python3 scale.py. Use python3 expiry.py probe "$F" expiry and python3 multi.py ON/dist "$F" console. Run python3 timing.py for the separate timing link. In the M10d-2 native scratch directory run native.py with absolute assets, dist and stress. In idle copies set cycle count and expected schema delta to zero. For timed runs route child stderr to device.log as well and save as timing.log. Use stats.py in W. Keep the fixture links out of dist. The experimental index substitution is specific to the quoted fixture and unsuitable for live databases.

## Upstream review

Local upstream/master and merge base f5346f054801c3c5be77322852f1c42ef44e98a2 dated Dec 29, two calendar days before review. No remote freshness claim. git diff --numstat upstream/master...HEAD before stabilization gives 81 files, +309154/-28. Additions by area: lib/sqlite 291907, lib/database 9447, tests 5525, data/webui 1143, lib/http 859, lib/device 237, lib/bus 6, data/boards 1, fujinet_pc.cmake 9, include 1, src 7, AGENTS 12. This is a large review dominated by SQLite 3.55.0 public-domain amalgamation. Existing components/sqlite3 3.50.4 uses ESP VFS and ESP flags. PC builds use the separate pinned source with extension loading omitted, DQS off and column metadata. Review shared source pinning and provenance before proposing vendor changes. No additional dependency introduced by M10e.

Atari PC plus explicit FN_ENABLE_DATABASE gates the service. Debug ON 8154709/132952/88184, +384/0/0. OFF 6107225/111072/85432 unchanged. Default configured OFF. No SQLite, DatabaseService or SqlStore symbols in OFF, no fault, pacing or experiment selectors in ON. ON SHA-256 de1d994253e8a20e50216644a4143bc8e3441d732a9ac353317bb5b3612cd0a9. OFF browser and route checks passed. In an isolated clone make build for fujinet-atari-v1 retained 117300 RAM / 3470735 flash, existing 16 MB vs 2 MB warning. make atari-lwm passed 75. No embedded SQL claim. No tracked generated file churn. Scoped path review found no personal home or scratch test paths in the service, browser scripts or SQL tests. No comprehensive credential audit. Keep personal AGENTS notes, ROMs and private evidence out of a proposed submission.

Suggested review order:

1. Separate SIO timeout/checksum, NetSIO and PCLink error responses. Test malformed frames followed by normal D1/N1 and physical bus behavior across targets.
2. PC build gating and vendor choice, verify default and non-Atari exclusion. Review device ID allocation before merging service wiring.
3. Worker, catalog ownership, companion persistence and recovery. Review dense control flow, error typing and test-only hooks against upstream style before proposing. Require crash, permissions, memory and receipt tests.
4. SQL HTTP policy and adapters, then shared templates and browser tests with OFF, signed-in and open access. Review common page impact separately.
5. Keep advanced replacement isolated until latency under sustained administration, quota, heap and hardware questions are resolved. No official merge recommendation.

## Additional loaded Altirra trials

Separate from the strict 26. Ran the prior extra.sh lifecycle plus capture.py twice with the current matched dist and 60 alternating web rebuilds per run. First trial 67 vs 66 frames, 63 in job intervals. At 18:02:41.549363 UTC frame 26 U received NAK, then at .594298 the same U received ACK and its 64-byte reply. Confirmed in the NetSIO capture. The admission fence can reject queryRead. The trace establishes the retry, not which condition produced that NAK. This differs from the earlier acknowledged double reads. Fresh trial 66 exact with 62 in job intervals. Each trial had 24 unique T and nine unique K, one K2, price 12.5 and integrity ok. The companion main checkout was at 61b5492 by final review. Only 00096 changed between the two baseline heads.
