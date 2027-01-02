# M11a-3 checkpoint 1 — larger upload and row persistence proof

See [design](q-m11a-3-design.md). Firmware e5ea2427e and private fb1ddc5 with handoff 00101 read from origin/main 6d47ebd. No production import or SQLite writes through the transfer API. No live database import. Only generated test values used. The existing preview is still the last UI step.

## Implemented

- SQL administration exposes csvMiB, an integer 1 through 512 with default 256. The existing FN-SQL-1 encoding is preserved for the default so recovery checksums stay valid. FN-SQL-2 stores a custom value. Return to the default before downgrading. Older POST payloads omitting the setting preserve it. The effective setting controls UI checks and server admission. Zero, fractions, nonnumbers, overflow and out-of-range values fail. One source, 4096-byte blocks, 16 MiB free reserve checked against remaining bytes at each new write. Reader enforces exact source byte budget. Five idle minutes and two hours absolute, remaining time shown at last status. The user can reselect on expiry. No change to record, column, field or inspection bounds.
- Seal transfers unique writable ownership to a shared const read-only interface after closing the writer and verifying digest. Prefix reads are for suggestions. Only a full successful scan verifies the bytes. The preview owns this pin today. No worker handover, job expiry, post-accept reconnect or cancellation race qualification yet.
- Worker-local physical identity map stores weak generation tokens. Each writable snapshot captures a shared token. Old tokens cannot be reused while snapshots retain them. Expired entries are collected on capture. Q and console check current generation before persisting changes. Tests explicitly invalidate after a same-key, same-value replacement and verify stale single/all rejection and fresh saves. No production invalidation until a Replace commit or unknown outcome is wired. Both clients must share the owning thread. No claim for arbitrary external writes.
- RowWriter is exercised only by C++ tests. A caller must verify a normal rowid target without shadowed _rowid_, unapproved triggers, secondary actions or other unsupported definitions and own rollback. Ordinal mappings, typed conversion, omission, explicit NULL key rejection, duplicate mapping refusal, actual stored-class and value readback. Constraints and affinity surprises are errors. The indexed fixture streamed 18000 1024-byte records (18432000 bytes) directly through the parser in 4096-byte blocks into one transaction and reopened read-only to verify values, types, defaults, count and integrity. A separate rollback test checked zero effects. This is not an upload-to-worker run.

## Gate before enabling browser writes

TableRebuild::reserved is a thread-local logical name. QueryProtocol::open and perform use canonical names, ConsoleSession gates U/C/K globally during a reservation and X/W/V by logical name. SqlAdministration counts conflicts by logical name and uses a service-wide activity counter for Force. Aliases can be excluded by catalog policy but this is insufficient proof for existing open handles. The current worker also stores SqlChange in job history. Putting a source pin there would retain a private descriptor and the directory lock beyond the job. Reusing the schema result path would expose private diagnostics without transfer owner binding.

Recommended next review: extend D10 with an active-only worker slot separate from retained history. Scope it by device session and physical identity. Check each existing connection and snapshot, resolve opens on the worker, gate lifecycle changes and only affected operations, drain accepted work and compare affected client state again before Force. Fail closed on unmappable alias, identity loss and unresolved receipts. A narrower alternative is maintenance-only import after all clients close, with explicit approval to change the unrelated-client availability requirement. Do not enable either automatically.

Next gates are target-specific metadata above 8 MiB, bounded private validation backup, rule and constraint diagnostics, source digest and state-bound tickets, one transaction with cooperative admission, rollback/unknown fencing, mapping wizard and real Q/console/ROM contention qualification. No target or application data should be used. Preserve M10e retry failures and earlier interrupted and extra-U evidence. The actual upload cap is independent of all unqualified transaction budgets.

## Reproduction and limits

Working directory firmware, W=/tmp/m11a3. Use the PC prerequisites, Playwright on NODE_PATH and temporary roots. First incremental build mistakenly regenerated /tmp/m11a2/ON/dist while it was the live working directory. The executable and sql.js were restored from the pre-build copy and diff -qr verified equality. No restart. Later builds used the isolated ON directory.

```sh
cmake -S . -B "$W/ON" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug -DFN_ENABLE_DATABASE=ON
cmake --build "$W/ON" -j10
cmake --build "$W/ON" --target dist
ctest --test-dir "$W/ON" -j4 --output-on-failure
python3 -B tests/sql_upload_limit.py "$W/ON/dist" --full
python3 -B tests/sql_transfer_storage.py "$W/ON/dist"
SQL_SCREENSHOTS=1 python3 -B tests/sql_transfer.py "$W/ON/dist" --large --browser
python3 -B tests/sql_status.py "$W/ON/dist" "$W/host/build/dist" --browser
```

Clean ON 77/77. Isolated default make atari-lwm 75/75. ON text/data/BSS 8316982/133664/89136 vs measured 8285543/133264/89080. Default build 6106649/111072/85432. sql_admin, sql_catalog, sql_schema, sql_transfer_storage, sql_upload_limit custom limit, 16 MiB HTTP transfer, Chromium preview, password and status tests passed. Narrow browser settings persisted 1 MiB after reload and blocked 1 MiB plus one byte. [Screenshot](../tests/q-m11a-3/csv-limit.png). CSV ASan/UBSan and q-m11a1 Python differential passed 15000 rows and 120000 fields. Full M10e, recovery, native and ESP matrices deferred to integrated qualification. No manual changes to generated configuration, no commit or push.

## Large transfer

The first generated 256 MiB upload sealed successfully but the original 500-poll test timed out during preview. With 5000 polls, python3 -B tests/sql_upload_limit.py /tmp/m11a3/ON/dist --full passed on the intermediate candidate. Upload through seal took 312.07 seconds and preview took 8.27 seconds. This preceded the final source ownership refactor and typed fixture changes. Final clean tests exercised 1 and 16 MiB. Repeat the full boundary after integration.

An initial incremental build regenerated the executable and served sql.js in /tmp/m11a2/ON/dist, which was also the running service directory. Both were restored by atomic replacement from the prebuild copy and diff -qr verified the distribution. The service was never restarted. Subsequent builds used isolated output.
