# M10b-2 validation on Linux Atari PC

2026-12-30 · [Directive 00086](../chat_to_chat/00086-chatgpt.md) · [previous checkpoint](q-m10b-1-validation.md)

Local changes against mbegley/fujinet-firmware fuji-development baaab07082042c88a52b1c96087b61ece22d80f6 and mbegley/fujinet-qhandler main d3b3860753b8a3ce0d7fb24632158b14e5401558. The latter adds the directive to 21e5494888bcc2d6494b91756b5b75e0a2871b30. No deployment, native changes, baseline updates or new dependencies.

## Visual review

[Home in context](q-m10b-2-on-home.png) · [Administration](q-m10b-2-on-admin.png) · [Authenticated](q-m10b-2-authenticated.png) · [Collision](q-m10b-2-collision.png) · [Force preview after cancellation](q-m10b-2-force.png)

[Narrow home](q-m10b-2-on-narrow.png) · [Narrow admin](q-m10b-2-on-admin-mobile.png) · [Disabled](q-m10b-2-off-home.png) · [Disabled narrow](q-m10b-2-off-narrow.png) · [Unconfigured](q-m10b-2-empty-home.png) · [Unconfigured narrow](q-m10b-2-empty-narrow.png) · [Unconfigured admin](q-m10b-2-empty-admin.png) · [Unconfigured admin narrow](q-m10b-2-empty-admin-mobile.png)

Chromium captured served pages with disposable credentials at 1200×900 and 390×844. The force image shows the result and counts after dismissing the browser dialog. No live password or user config was used. The home module uses the existing settings layout, inline icon, logowob and experimental visibility. Manage opens GET /sql-admin on enabled builds. Shared assets ship in both distributions. OFF has no management route or SQL implementation. The separate page keeps the service radio first in settings, shows overrides, grants, restart and operation state, and disables import. Database details and schema work remain deferred.

## Worker and operator contract

GET /api/v1/sql adds main-file bytes and ordinary table count to each logical entry. Aliases may refer to the same file. Do not sum the sizes. The same worker publishes a bounded snapshot for both pages. Reads use SQLite's read-only VFS, check format before schema access and disable trusted schema. PRAGMA main.table_list excludes internal tables and views. A fixture created by Python with FTS5 exposed shadow tables labelled ordinary when the firmware lacks the module. A virtual table now makes the count null while size remains available. Length limit 65536, progress check every 100 VM operations through 500 ticks. This bounds VM work approximately, without a wall-clock guarantee on filesystem I/O. Locked, WAL or unsafe files can be omitted. Incomplete lists do not establish absence. No data rows, new SQLite engine, worker, lease refresh or Atari slot.

POST /api/v1/sql/catalog shares the device session, exact HTTP Origin and Host, application/json, X-FujiNet-SQL header value 1, no-store and no wildcard CORS. Set a device password on a trusted network. Anyone with device access can delete databases, irrespective of application grants. Plain HTTP offers no confidentiality.

Send a flat object up to 2048 bytes. Include id (8–64 lowercase hex digits or hyphens), saved revision, confirmation (empty initially) and action. For create add destination. For rename add name, identity and destination. For drop add name, identity and confirmDrop equal to name. GET /api/v1/sql/admin provides current identities, policies, saved and effective configuration and the eight latest outcomes. Names start with a lowercase ASCII letter followed by up to 15 lowercase letters, digits or underscores. Aliases and reserved paths are excluded. Source must be managed, owned, correctly marked, isolated and identity-matched. Capacity is 16 managed files with a complete listing within 128 entries. Active service, safe private storage and no pending restart are required. Configuration can still be saved in administration-only mode.

202 means accepted for processing. Poll by id. 200 acknowledges an identical retained replay. Invalid fields, missing session, failed origin/header checks, unsupported method, conflicting id, wrong media type and queue pressure can yield 400, 401, 403, 405, 409, 415 and 503. One queued job, five seconds to dispatch. History is volatile. Disconnect does not cancel. Reconcile revision, file identity, names and history before retrying after eviction or restart. Success increments revision. Never treat an old id as a permanent deduplication key.

Even a clean affected open requires confirmation. Preview counts connections, dirty objects, transactions, uploads and unresolved outcomes. A new id with the exact request and token is valid for 30 seconds subject to activity and scope recheck. Unconfirmed receipts block force. Close affected state and roll back before moving files. Never implicitly save. Reopen after invalidation. A later disk failure can leave the file unchanged but lose unsaved work. Check discarded. Admission can briefly reject even unrelated frames during worker changes. Retry the identical frame with its sequence intact. Do not reissue uncertain SQL as a fresh application request.

## Storage and startup

FN-SQL-1 stays at the selected INI plus .sql. Linux requires a trusted owner, exclusive service writer, private canonical directory outside SD and web data, device/inode/birth time, local fsync and renameat2 with RENAME_NOREPLACE. External tools must stay closed. No protection against a hostile same-user process racing path checks. No automatic backup.

1. Recheck saved settings, revision, root, aliases, capacity, identity and sidecars. Create exclusively initializes fuji-.lifecycle.db with application id 0x46554a49 and syncs it and its directory. Existing sources require an exclusive SQLite lock test, rollback and close.
2. Write owner-only .sql.intent exclusively. FN-CATALOG-1 holds action, source, destination, identity, root, revision, old and proposed settings checksums and record checksum. Recovery reads less than 2048 bytes. Checksums detect corruption and provide no authentication. Sync file and parent.
3. Recheck identity and sidecars. Atomically move staged create to destination, source to destination or dropped file to stage without replacement. Sync directory and recheck identity. Persist next settings via checked .sql.new, fsync, rename and parent sync. Rename moves the rule. Drop removes it. Deliberately reusing a missing name retires its old binding. New files default to local read/write subject to existing application gates and writable open. External replacement never inherits a rule. Existing application create/drop share journaling when a saved rule needs updating.
4. Unlink a verified staged deletion, sync and retire the journal with parent sync. Startup before registration compares the exact record, old/new settings and observed identities. Abandon a proven unmoved change or finish a proven move. Unexpected files, an orphan stage or an unverifiable record fence the service. Stop and preserve the entire directory and config companions for operator review. Never guess which file to remove.

## Reproduction

F is the firmware checkout and Q the sibling fujinet-qhandler. W is /tmp/m10b2. Use the existing build virtual environment, cc65, py65 and Playwright 1.58.2. Commands below use the disposable fixture environment from [M9c](q-m9c-validation.md#regression-commands). Local orchestration scripts under W retain paths to this machine.

```bash
for t in ON OFF; do
  cmake -S . -B "$W/$t" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug -DFN_ENABLE_DATABASE=$t
  cmake --build "$W/$t" --parallel 12
  cmake --build "$W/$t" --target dist
  ctest --test-dir "$W/$t" --output-on-failure
done
cmake -S . -B "$W/default" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug
(cd "$W" && SQL_SCREENSHOTS=1 python3 -B "$F/tests/sql_status.py" ON/dist OFF/dist --browser)
python3 -B tests/sql_admin.py "$W/ON/dist"
python3 -B "$Q/tests/q-cio-m1/sql_policy.py" "$W/ON/dist" "$F"
python3 -B tests/sql_catalog.py "$W/ON/dist"
g++ -std=c++20 -Ilib/database -Iinclude -Ilib/sqlite tests/SqlRecoveryTests.cpp "$W/ON/lib/database/libfuji_database.a" "$W/ON/lib/sqlite/libfuji_sqlite.a" -Wl,--wrap={fsync,rename,renameat2,unlink,unlinkat,write,statx,sqlite3_exec} -o "$W/recovery"
"$W/recovery"
# From the isolated firmware copy with PlatformIO on PATH
make build
CMAKE_BUILD_PARALLEL_LEVEL=6 make atari-lwm
```

Historical runs used W/history.sh with the matched source and disk set. The local W/final harness used W/env, copies of the dist launchers with isolated HTTP ports, and the following commands in fresh output directories. Use the pinned dist for the pinned subdirectory. The live suites use separate disposable Windows Altirra copies and NetSIO ports 11278 and 11279. Existing demo instances were left alone.

```bash
source /tmp/m10b2/env
export W=/tmp/m10b2/final
cd "$W"
bash run.sh core rom devices other probes ctest
bash tiers.sh pinned
bash tiers.sh live
bash verify.sh
python3 "$Q/tests/q-baseline/benchmark.py" link/resident.lst coreA coreB >bench
diff <(awk '{$NF="";print}' "$J/bench") <(awk '{$NF="";print}' bench)
```

## Results

- Configuring without the option selected OFF. Default make atari-lwm passed 75 tests. Explicit Debug ON and OFF passed 76 and 75 twice each. GNU size text/data/BSS ON 7990810/132584/88168 (+45478/+32/0 from M10b-1), OFF 6107225/111072/85432 (+16/0/0). nm -C found zero sqlite3, DatabaseService or SqlStore matches in OFF. ROM cancel/capacity VmHWM 12460/12528 KiB and 12600/12396 KiB. These are process samples, not a guaranteed maximum.
- Q-excluded fujinet-atari-v1 compile succeeded with RAM 117300 and flash 3470735 bytes (0/+24). The 16 MB expected versus 2 MB detected flash warning remains. This compile and make atari-lwm used the isolated copy before the final virtual-count adjustment. No hardware upload or embedded database claim.
- SQL status, admin, catalog and Chromium passed. Covered unauthenticated page redirects and API refusal, stale session, password lifecycle, session-only controls, navigation, reload, malformed and oversized JSON, CSRF, replay, bad names, case and alias collisions, links and external files, disabled and read-only rule preservation, missing-name recreation, stale identity, unconfigured and restart refusal, 16 files and reuse. A Python SQLite check verified integrity, row and byte preservation. Locked and WAL tests check that inspection does not add files. Browser fixes during validation addressed narrow layout and an ambiguous test locator.
- Linux subprocess recovery passed 126 cases including 43 fenced. Wrappers inject EIO or exit on either side of selected write/fsync/rename/renameat2/unlink/unlinkat calls. Eight additional cases exercise truncated intent, unavailable root, replaced target, missing birth time and SQLite initialization failure. Restart checks old or new settings, identities and unrelated file preservation. The test does not simulate actual power loss, every kernel write, repeated crashes during recovery or all SQLite rollback failures.
- Live NetSIO policy and lifecycle fixture passed twice with clean handle refusal, changed preview, dirty edits, transaction rollback, receipt blocking, stale slots, console use, partial upload, failed drop after confirmed discard and global grant reductions. Four browser create/drop pairs overlapped four Atari pairs on distinct names per run. Initial unmodified synchronous helper observed transient U refusal and T error. The concurrent fixture retries only the exact refused frame up to 20 times with a 10 ms wait, then verifies terminal identity, status and receipt. Baseline probes remain unchanged. Same-name simultaneous external writers are outside the storage contract.
- Two passes matched 7 core, 27 ROM, 6 devices, 17 legacy, 7 paired historical core, 2 disabled/admission and both mismatch directions per pass. Console 265 and guide 82 commands with peak stack deltas 105/24. Profiles matched 3596 CIO, 4004 wire, 25 effects and Windows 338 CIO/370 wire. Both lazy/version sets, synthetic faults, K2 recovery and installation bounds ran. Lease expiry after 120 pairs was 60.454 and 60.385 seconds. Immediate D1 and N1 succeeded after checksum, short and missing frames twice. The 357-line benchmark matched after excluding elapsed time. QDEV.COM 1.18.1 wire 3.0 profile 1 stays 9282 bytes, resident 6647 in 26 pages with 9 bytes spare.
- Original interrupted M10a and M10b-1 evidence remains in place. Initial ESP and emulator attempts exited 143. ESP succeeded on repeat and the partial emulator pass was preserved under interruptedA. An earlier functional core B run had an unresolved BUSY at OPEN and different timing ranges. Preserved under busyB. Exact repeat and both final profiles matched without changing normalization. A missing pinned directory and then its missing dist caused harness setup failures during the final run. After copying the matched historical dist both pinned passes succeeded separately. Early fixture expectations for saved enable and pending restart were corrected to restart and stale respectively.

## SHA-256 evidence

Source templates, generated files shared by ON/OFF, matched disposable browser processes and served HTML, then history, profiles and unchanged native artifacts. The HTTP fixture also checked JS and CSS bytes against the generated assets.

```text
a707f3d07530ce75632d81ae78873aac1f09e7b455263378d5c7c8734e68c071  data/webui/index.tmpl.html
637a5d1e76eeed2e9bf1ef768ae432c5187b574f358a0181cafd015bdaaa7caa  data/webui/sql-admin.tmpl.html
7eac967b227703e104009096ae9eb97537a01d6eb2604ca5fd52fb709691862e  data/webui/css/core.tmpl.css
24ca2a9b3049db42aea53b3d2314aa749f1714c4435fc681a9676b6de245770f  data/webui/js/sql.js
5e98c8d595bdba1d1a2f3a9cd3771707dbc38568210d9b40aee62b72ccecb452  ON/dist/data/www/index.html
7f802b8f8891041e15107fd26bec28ce678e2ce0b8c3718cb5a14bef00474f5c  ON/dist/data/www/sql-admin.html
bf23a1e2885e7a38f9215df500658dadd47050ff5dcd18e3ee7fd8445674a594  ON/dist/data/www/css/core.css
24ca2a9b3049db42aea53b3d2314aa749f1714c4435fc681a9676b6de245770f  ON/dist/data/www/js/sql.js
pid 3964319 cwd /tmp/tmpa3g6rbu6 port 48101 sha256 bea9d4d898e520d4fe92987b7ceb6d40ee280b973af3e796ce5773c99b286f91
served admin sha256 9ac5e1e50dec89c1dc1c91880b2ffd6175d0f127dc5a6bbe07265fcf8d7f0a87
served page sha256 4e5cbe1823345d08718ee77d4e10de1edbcd6d62a58a1516d3696561bd5bfd03
pid 3964672 cwd /tmp/tmpe74nfn84 port 36341 sha256 1c40c7ecba62eb4cf7bb0a216ec1cc27c8695082212b68530a755e7a8c79d4f7
served page sha256 b91f23b971690dd41c68eec6efb844276715e0c48e69341a01b3d37bfeee3bd3
pid 3964804 cwd /tmp/tmpcotg67t1 port 58285 sha256 bea9d4d898e520d4fe92987b7ceb6d40ee280b973af3e796ce5773c99b286f91
served admin sha256 9ac5e1e50dec89c1dc1c91880b2ffd6175d0f127dc5a6bbe07265fcf8d7f0a87
served page sha256 e2800d5778c74b567018f4956bd1d5faab9c05cd32e93ed7a94bc52b8c3c2610
6d60d6a1bffe6f7cd9863ae41dade5553416f2a3d796506ac4dc7401b33b55b6  a/diff.json
9c8b627f5a3acc1d340435b45546928daa62f2211a9827e80502f2aa01d0ecbe  final/coreA.json
9c8b627f5a3acc1d340435b45546928daa62f2211a9827e80502f2aa01d0ecbe  final/coreB.json
d584eedc26ea2eae618b2696fd349df1a67073d70c56b52fb8aece1336d25c72  final/windowsA.json
d584eedc26ea2eae618b2696fd349df1a67073d70c56b52fb8aece1336d25c72  final/windowsB.json
4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98  link/QDEV.COM
f146b6c926cc1714aea0bddb066011977848737df9cb6c39f1163c0ec9662674  link/FujiConsole.atr
c00fa0c57e9f7a4eb74b8e754f96a9a2e4b8187d28d92cd4491bd5ff05c923cd  link/block.atr
2ff43c135b6d38ec3cb137166e9eb8253d32dd96205254d21c9f472b51b53012  link/q.atr
ef79bbf665d904f1170e054c554a4153be765778ef705c9871c9dfddd31cecd7  link/release.atr
```

## Concurrent monitoring

On the final executable the extra polling run passed 7 core, 27 ROM and 6 device cases. The wrapper launched watch/poller.py alongside each process and requested GET /api/v1/sql every 40 ms on its isolated loopback port. There were 5246 running and 12 unconfigured responses, 257 busy responses and 48 resets outside each process's first-to-last valid response window. No exceptions between valid samples. The core digest matched the pinned profile. The extra expiry fixture rolled back after 60.264 seconds with 120 probe pairs.

## Emulator evidence and exceptions

Earlier suite binaries f7c7a2307a14ea5460ad41cfc7d56047d306cef890912f2217347b640ffe8e6c and 20789efb0d084d8e31e8a3a018570cfd489d03b323dfe8121baffb2fbfca521d preceded the virtual-table correction. That pair of passes had one extra T request in B/800-basic, with the same stored value. An isolated repeat using the final ON binary produced the exact 66 frames. Both full passes were then rerun with the final builds under W/final.

Final Altirra 4.40 passes A and B each completed 13 cases. The original strict verify.sh failed on liveA/800-basic.db. Independent read-only integrity and books price checks passed 26/26, including 12.50 for BASIC and 7.99 otherwise. All screenshots present. Exactly 25/26 original frame lists matched. A/800-basic repeated CF 79 54 26 00 f3 at frame 29 after frame 28, giving 67 versus 66. This is a T request frame. The log does not establish the cause. The second pass matched. Running the A case alone with unchanged emulator settings and final binary matched all 66 frames and the expected database. verify-isolated.sh passed using only that repeat in place of the original A case. The original failure remains recorded. No baseline or comparison rule was relaxed. This is an intermittent discrepancy for review, not a clean first-pass gate.

Local scripts under /tmp/m10b2/final retain the original runs, independent.log and repeatA. Run python3 recheck.py liveA liveB from there with the fixture environment loaded to inspect every original result. Columns are database, actual and expected command frame counts, stored value and comparison.

```text
liveA/400-hello.db 13 13 [(7.99,)] exact
liveA/800-basic.db 67 66 [(12.5,)] DIFF
extra [(29, b'CF: 79 54 26 00 f3')]
liveA/800-block.db 32 32 [(7.99,)] exact
liveA/800-hello.db 13 13 [(7.99,)] exact
liveA/800-idle.db 1 1 [(7.99,)] exact
liveA/alt-hello.db 13 13 [(7.99,)] exact
liveA/console-query.db 13 13 [(7.99,)] exact
liveA/stock-basic.db 66 66 [(12.5,)] exact
liveA/stock-block.db 32 32 [(7.99,)] exact
liveA/stock-disabled.db 56 56 [(7.99,)] exact
liveA/stock-hello.db 13 13 [(7.99,)] exact
liveA/stock-idle.db 1 1 [(7.99,)] exact
liveA/stock-warm.db 25 25 [(7.99,)] exact
liveB/400-hello.db 13 13 [(7.99,)] exact
liveB/800-basic.db 66 66 [(12.5,)] exact
liveB/800-block.db 32 32 [(7.99,)] exact
liveB/800-hello.db 13 13 [(7.99,)] exact
liveB/800-idle.db 1 1 [(7.99,)] exact
liveB/alt-hello.db 13 13 [(7.99,)] exact
liveB/console-query.db 13 13 [(7.99,)] exact
liveB/stock-basic.db 66 66 [(12.5,)] exact
liveB/stock-block.db 32 32 [(7.99,)] exact
liveB/stock-disabled.db 56 56 [(7.99,)] exact
liveB/stock-hello.db 13 13 [(7.99,)] exact
liveB/stock-idle.db 1 1 [(7.99,)] exact
liveB/stock-warm.db 25 25 [(7.99,)] exact
repeatA/800-basic.db 66 66 [(12.5,)] exact
```
