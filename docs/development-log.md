# Fuji development log

Append dated entries with scope, exact repository/branch/commit, what changed, tests and measurements (including failures), outstanding questions and next action. Separate user-reported results from source inspection and locally reproduced tests. This log is not a substitute for the design documents or Jira.

## 2026-12-17 — initial design and SQLite proof of concept

### Design
- Initial documentation and ADRs committed to mbegley/fuji/main.
- [Language draft 0.1](language-specification.md) includes procedural syntax, static inference, loops and enumerators, local/remote storage, metadata/cursor navigation, async operations and 6502 stack constraints. Draft revision c40193b5871299dda50bbba75ab45b2cfde26a88.
- F: and Q: are candidate services for embedded Ruby-like execution and direct SQL. Neither is implemented. Proposed mruby plus small ORM rather than full Rails.

### Firmware environment and progress
- User installed Altirra and Windows FujiNet-PC bundle; booted a TNFS-hosted ATR and tracked ISS using stock FujiNet-PC. Mount and boot from CONFIG with OPTION (Altirra F4).
- User completed unmodified PC build (Mbed TLS 3.x dependency was an initial blocker) and unmodified ESP32 build. Exact board configuration and upstream SHA for the measurement were not explicitly recorded; verify before comparing.
- User integrated SQLite into the PC CMake build and confirmed the database smoke test populates a persistent file. First implementation in [a26aa0975](https://github.com/mbegley/fujinet-firmware/commit/a26aa0975bee24ad250ec15722d05672609d0d36) on mbegley/fujinet-firmware/fuji-development, parent 3f8bc3c88. Fork origin is personal and upstream is official. The accidentally opened upstream PR was reported closed/deleted without merge; no upstream changes requested.
- Source inspection confirmed lib/sqlite/CMakeLists.txt builds fuji_sqlite; lib/database/CMakeLists.txt builds fuji_database linked to fuji_sqlite; fujinet_pc.cmake includes/links both. SQLite options include THREADSAFE=1, OMIT_LOAD_EXTENSION, TEMP_STORE=3, DQS=0, DEFAULT_CACHE_SIZE=-128.
- lib/database/fnDatabase.cpp implements open/close/execute/error/connection; current bare bool result API predates review of upstream conventions and should be brought into compliance when revisited. The PC-only smoke test near main() calls SQLite after main_setup and before fn_service_loop, creates test, inserts a row each launch, selects/prints rows. Hardcoded local absolute path is temporary; replace with configurable test DB path and opt-in test hook. SQLite does not expand ~ or create missing directories.
- No code changes or builds were executed as part of this handoff; smoke test success is user-reported.

### Unmodified ESP32 build baseline (reported by user)

| Metric | Used | Capacity | Utilization |
|---|---:|---:|---:|
| Static RAM | 117,236 bytes | 327,680 bytes | 35.8% |
| Firmware flash | 3,394,883 bytes | 10,485,760 bytes | 32.4% |

Static RAM is not runtime free heap. Flash capacity is the build's application limit, not necessarily physical device total. Record board, build type, upstream revision, toolchain and runtime internal free/minimum/largest block and PSRAM total/free/minimum before comparing. Existing firmware debug loop reports internal heap metrics; inspect/reuse it. No post-SQLite ESP32 measurements yet.

### Outstanding
- [ ] Reproduce PC smoke test and run upstream host tests; verify modified PC build works with Altirra/NetSIO and normal disk/network operations.
- [ ] Make smoke test configurable/opt-in and add repeatable tests; check pinned SQLite version and license, close/finalize behavior, upstream status types and README conventions.
- [ ] Validate ESP32 build and VFS/SD storage, memory limits, rollback journaling, persistence/recovery; confirm board and backup/recovery path before authorized flashing.
- [ ] Establish baseline and post-change runtime memory metrics; test concurrency and timing.
- [ ] Design bounded asynchronous request/result/metadata service; implement minimal query over SIO. Verify command/device IDs and PROCEED dispatch.
- [ ] Investigate embedded Ruby, bindings and ORM; implement F/Q host support and compiler vertical slice.
- [ ] Keep Jira and specs in sync when explicitly requested.

Next action: review current source and gaps, then agree a small PC regression/test and ESP32 integration plan before writing code.

## 2026-12-18 — SQLite SIO design follow-up

Fuji main at d3843f9, firmware fuji-development at a1006a90f. Added [message 3](../chat_to_chat/00003-codex.md) proposing retry-safe chunk reads, lifecycle rules and fixture tests. No protocol decision frozen or firmware changed. Source inspection confirmed that run-fujinet forwards -c on restart and main.cpp accepts the configuration path.

Earlier Codex baseline: `make atari-lwm` for Atari PC Debug passed 60/60 CTests after a sandbox-related Snap CMake failure and approved retry. Restored the overwritten dist configuration and verified its checksum. No new tests this session. WSL NetSIO traffic is user-reported. Modified-build Atari boot, disk/network operation and SQLite-enabled ESP32 remain unverified. Next: review the proposed READ/STATUS contract and isolate the startup smoke test once authorized.

## 2026-12-18 — PC fixture implementation and NetSIO test

Fuji main 3375491 and firmware fuji-development a1006a90f with local uncommitted changes. Implemented the [experimental v0 contract](fujinet-protocol.md#experimental-atari-fixture-v0). Removed startup database writes. Added a worker-owned read-only fixture, optional $79 registration, bounded SIO data/checksum reception, host tests, SQL fixture, XEX and a Python NetSIO harness. The database is outside SD and the web root.

- Firmware checkout: `make atari-lwm` passed after wrapper isolation. The first adapter build had an incorrect include path. After correction, `CMAKE_BUILD_PARALLEL_LEVEL=8 make atari-lwm` passed 61/61 including nine database cases. Tests cover busy close, missing storage, type/encoding errors, replay, 256/512/600-byte streams, split prefixes, empty results, maximum total and overflow, cancellation and idle expiry. Preserved and verified the original dist config after builds.
- From build/fuji-demo with extracted cc65 2.19-1 and py65 1.2.0 in tools: `bash assemble` ran ca65 and ld65 with atari-asm-xex.cfg. `sqlite3 demo.db < ../../../fuji/examples/atari/demo.sql` created the separate fixture. The XEX is 490 bytes. Reproduction commands are in [examples/atari](../examples/atari/README.md).
- `PYTHONPATH=tools:../../../fuji/examples/atari python3 ../../../fuji/examples/atari/loopback.py` passed against the final PC binary. Initial boot-sector probe hit the real-drive priority delay. The disposable config disables that delay. D1 sector 1 and N1 local TCP open/status/read/close passed with service disabled and enabled. Bad checksum, truncated payload and missing checksum did not open a session. py65 ran the XEX with a DCB bridge to the real PC firmware over UDP. The display buffer contained Hello from FujiNet after a deliberately lost READ response and identical retry.
- `PATH="$HOME/.platformio/penv/bin:$PATH" make build` succeeded for fujinet-atari-v1 with service excluded. Static RAM 117236/327680 and flash 3394859/10485760 bytes. No upload. The existing ESP-IDF components/sqlite3 is 3.50.4, distinct from PC 3.55.0. Its VFS sync and locks are no-ops and config_ext.h disables authorization and thread safety. Resolve these and initialization before porting the service. No SD durability or runtime resource measurements.
- With Mike's approval switched WSL FujiNet-PC to the demo launcher and a private configuration copy. The first /run attempt left the disk browser visible. After the later emulator boot, run-fujinet restarted at 05:55:20 UTC after the final rebuild. The live hub log shows 10 device $79 frames (C S O S X S R S C S), a 39-byte EXECUTE and a 20-byte READ. The XEX validated the row before closing. A read-only Altirra 4.40 window capture confirmed **Hello from FujiNet**. Artifacts are local to firmware build/fuji-demo (demo.xex, demo.db, altirra.png, live.log). Do not publish private config or logs.
- The PC fixture milestone passed in Altirra. D1 boot-sector reads and N1 TCP were tested in loopback only. Full CONFIG/disk/network regression in Altirra, physical SIO, SD durability and service-enabled ESP32 measurements remain outstanding. Next investigate the ESP-IDF SQLite configuration and VFS before enabling the service there.

## 2026-12-18 — Native database console on FujiNet-PC

Fast-forward check of private Fuji main returned already current at 9230645. Implementation started from firmware personal fork fuji-development 18c29fc1d. These are base revisions. Changes remain local. See the [console guide](../examples/atari/console.md) and [experimental protocol](fujinet-protocol.md#experimental-console-v1-atari-pc).

### Implementation

The v1 console shares the v0 database worker and optional $79 registration. It adds session fencing, retryable outcomes, file-backed immutable snapshots, typed rows, bound parameters, one-based cursor navigation, cancellation and expiry. The native cc65 client uses the OS editor and direct SIOV. Added a deterministic 180-book SQL fixture and a second reference executable. The original demo and its XEX remain unchanged.

Read-only tests passed before enabling opt-in writes. Write access and the optional private named catalog require explicit local configuration. A separate PCLink correction sends ERROR once on parameter and write-frame failure. It leaves the shared packet implementation untouched. Keep the two PCLink branches and the firmware-local receive regression test separable during review.

### Reproduced results

- From the firmware checkout, `CMAKE_BUILD_PARALLEL_LEVEL=8 ./build.sh -p ATARI -g -- -DFN_ENABLE_DATABASE=OFF` passed 61/61 CTests. The equivalent `-DFN_ENABLE_DATABASE=ON` passed 62/62, including 16 database cases and malformed PCLink and printer transfers. The distribution build overwrites fnconfig.ini. Restored the original and compared it byte for byte. No ESP build or upload for this PC-only change.
- From firmware build/fuji-demo, using cc65 package 2.19-1, `../../../fuji/examples/atari/build-console.sh rebuild` and `cmp rebuild/console.xex ../../../fuji/examples/xex/console.xex` reproduced the tested 14,909-byte executable. Linker BSS 8,148 bytes. The request and page buffers are 512 and 256 bytes. Original demo.xex remains 490 bytes and matches its reference.
- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools:../../../fuji/examples/atari python3 ../../../fuji/examples/atari/loopback.py` passed D1 boot-sector reads and N1 TCP with the device off/on, malformed writes and v0 lost READ recovery.
- With the same environment, `python3 ../../../fuji/examples/atari/console_test.py` passed 76 scripted inputs using py65 1.2.0 and the real PC binary. It ran v0 successfully before and after v1, replayed lost EXECUTE, NEXT and DROP completions, and verified SQL, transactions, typed values, overflow, paging, bindings, name reuse, catalog changes and error recovery. Measured peak software/hardware stack deltas 84/22 bytes from main with OS calls bridged. These exclude Atari OS, interrupt and startup stack use. Last Linux firmware process peak RSS 16,604 KiB, for the entire debug binary. This is not an incremental SQLite or ESP memory figure.
- An early client build exposed incorrect optimized diagnostic byte handling. Splitting the conversion into explicit statements fixed it. Temporary Altirra 4.40 boot and help worked offline. Two real read-only Altirra runs then used a separate portable profile with netsio-port10000.atdevice and the official [emulator bridge](https://github.com/FujiNetWIFI/fujinet-emulator-bridge/tree/59d41f803cfbc42e2232cf1278e1abfd977bda6b), TCP 10000, local UDP 19997. Both connected to isolated FujiNet-PC with both fixture paths enabled. The first displayed 180 records, title and author labels, index 100 and **Byte Trails 100, Ada Green**. The second showed two 180-row handles at positions 1 and 2 while the copied local string retained **Byte Trails 180**. Local screenshots are build/fuji-demo/console-altirra.png and console-cursors.png. Stopped test instances and verified the original Altirra and WSL demo processes remained in place.

### Remaining verification

The live Altirra runs exercised reads. Writes, DDL, transaction rollback, named database management and lost responses were exercised in isolated automated tests. No physical SIO or service-enabled ESP32 test. Before extending beyond trusted local use, revisit authentication, SQLite memory and temporary storage limits, filesystem isolation, and the existing embedded VFS limitations. Leave the default CMake option off for ordinary upstream builds.

### 2026-12-18 — Books CSV fixture

Replaced the synthetic rows with the 100 records from [books.csv](../examples/atari/books.csv). Added ISBN, publisher and price. The seed fixes a random five unavailable titles and supplies sample notes. The test query now generates NULL and empty strings explicitly. Verified every imported field against the CSV, 100 unique ISBNs, 95 available titles and a maximum note size of 113 bytes. From the firmware build/fuji-demo directory, ran `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools:../../../fuji/examples/atari python3 ../../../fuji/examples/atari/console_test.py` against FujiNet-PC. All 78 commands and the original demo replay passed. Refreshed books-demo.db and retained books-before-csv.db locally. No live emulator retest for this dataset.
