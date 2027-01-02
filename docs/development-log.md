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

### 2026-12-19 — Record variables and keyboard history

Implemented [00008](../chat_to_chat/00008-chatgpt.md) on Fuji cf0082a and firmware 594499cce. The client pins by handle across local bindings. The server adds capability 0x08 and G for a non-moving indexed read. Denied write settings produce a path-free debug startup message. The [walkthrough](../examples/atari/console.md) covers lifetime, input limits and key bindings. No Q: handler or change to the v0 XEX.

- From the firmware checkout, `CMAKE_BUILD_PARALLEL_LEVEL=8 make atari-lwm` with FN_ENABLE_DATABASE=ON passed 62/62 tests. Restored and compared the saved distribution configuration. From build/fuji-demo with the local cc65 2.19-1 tools on PATH and CC65_HOME set, ran `../../../fuji/examples/atari/build-console.sh .`, repeated into records/rebuild and compared both binaries. The reference XEX is 17,830 bytes. Code spans $206F–$5D5C. BSS spans $649A–$984A (13,233 bytes). The harness moved its simulated stack from $9800 to $B400 to avoid overlap. Peak software/hardware stack deltas were 90/24 bytes excluding OS calls. Kept the full 32-entry 4096-byte text budget.
- From that directory with `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools:../../../fuji/examples/atari`, ran `python3 ../../../fuji/examples/atari/loopback.py` and `python3 ../../../fuji/examples/atari/console_test.py`. D1, N1, original v0, standalone native editor checks and 156 scripted inputs passed. Coverage includes both eviction limits, duplicate suppression, wrap, draft, overflow, 180 rows, fixed readers, parent replacement, same-name assignment, quota recovery, database retention, failed navigation, reconnect and lost G/N/D/INSERT responses.
- In isolated Altirra 4.40 with a SQLite backup of the current books file, tested real keyboard input, wrapped commands at the screen bottom, recall, editing, Ctrl+A/E/U, Ctrl+minus recall, Delete, Backspace and ESC. A record at row 1 remained readable after navigating to 2 and dropping the result. Updated book 4 from 7.99 to 8.99, recalled and canceled the update, then verified the copy stayed at 8.99. Local screenshots are in build/fuji-demo/records. The user's server was left running and needs a restart for the new capability. No physical hardware or ESP32 validation.

### 2026-12-19 — Editable result rows and explicit saves

Added shared per-snapshot edits, colon selectors, typed multi-field assignments and quote escaping to the PC console. The [protocol](fujinet-protocol.md) documents capability bit 4 and W/V requests. The [walkthrough](../examples/atari/console.md#edit-records-and-save-changes) covers save eligibility. Direct projections on a single integer-keyed table retain a private source key even when omitted. Saves check projected values and update only changed columns. Ambiguous queries stay usable for in-memory edits. No new SIO device, library dependency, changes to the seed data or v0 XEX.

- On the same branch baselines as the record milestone, ran `CMAKE_BUILD_PARALLEL_LEVEL=8 make atari-lwm` with the database option enabled. Passed 62/62 CTests including 19 database cases. Compared the restored distribution configuration byte for byte.
- From build/fuji-demo using the same local tools and environment as above, ran `../../../fuji/examples/atari/build-console.sh .` and a clean build in records/edit-rebuild. The 19,998-byte XEX matched byte for byte. BSS $6D12–$A0C2, 13,233 bytes. Relocated the editor test scratch buffer to $AF00. Peak software/hardware stack deltas were 105/24 bytes in py65.
- The console regression passed 209 inputs including lost edit and save replies, escaping, failed edits, fixed records, conflict detection and rollback. Two earlier runs timed out at different NetSIO commands. The harness now spaces frames by 2 ms and passes a timeout to the native SIO retry path as status 138. One timeout on the final run recovered through that retry. The underlying cause remains unconfirmed. The original loopback suite passed D1, N1 and v0 replay checks.
- In isolated Altirra 4.40 using a disposable copy, edited row 1 via `r[:price]=2.55`. SQLite still contained 7.99 before save. After `r.save`, a fresh query and the file returned 2.55. A subsequent `r.save_all` reported zero. Closed the isolated instance. Restart the main PC service and boot the new XEX together. No ESP32 or physical SIO testing.

### 2026-12-19 — Author credits

Migrated the live demo and [SQL seed](../examples/atari/books.sql) to 60 author credits referenced by all 100 books. Split on the CSV surname delimiter, preserved initials and compound surnames, kept the Igguldens together and linked four missing credits to Unknown. Verified all credits by ISBN. The private build directory holds a pre-migration backup in books-before-authors.db. Compared every other book field against that backup, preserving one modified book. Recreated the tables twice with the SQLite CLI, dropping books before authors. Both integrity and foreign-key checks passed.

Enabled foreign keys per PC console connection. From the firmware checkout, `CMAKE_BUILD_PARALLEL_LEVEL=8 make atari-lwm` passed 62/62 tests with the database option enabled. From build/fuji-demo, `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools:../../../fuji/examples/atari python3 ../../../fuji/examples/atari/console_test.py` passed 214 inputs including joins, invalid author IDs and referenced-author deletion. The v0 replay passed. Restart the server to apply connection settings and requery after reconnecting. No new XEX or live Altirra test for this schema change.

### 2026-12-19 — List a result with .all

The native Atari console shares the SELECT renderer and uses fixed-row reads for named results. The list includes pending edits and preserves the cursor on completion or cancellation. No firmware change. From firmware build/fuji-demo, ran `../../../fuji/examples/atari/build-console.sh .` with the local cc65 toolchain and `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools:../../../fuji/examples/atari python3 ../../../fuji/examples/atari/console_test.py`. All 229 inputs and v0 replay passed. A separate clean build matched the 20,194-byte reference XEX. Tested through py65 and NetSIO, without a new Altirra session.

### 2026-12-19 — SQL Manager user guide

Published [the user guide](sql-manager.md) and linked it from the project and example indexes. Kept setup and build commands in [console.md](../examples/atari/console.md). Added the guide maintenance rule to AGENTS.md. From firmware build/fuji-demo, ran the local documentation check with `PYTHONPATH=tools:../../../fuji/examples/atari PYTHONDONTWRITEBYTECODE=1 python3 guide-check.py`. It extracted the guide’s command blocks and used console_test.py with a temporary database, py65 and NetSIO. All 69 inputs completed, including page cancellation, saves, transaction rollback and deletion of the test database. Reviewed outputs and checked local documentation links. No executable changes or live emulator run for this documentation update.

### 2026-12-19 — Saving edits through joined results

Added two-table inner equality joins to the optional PC service on the working trees based on firmware 594499cce and Fuji cf0082a. SQLite column metadata resolves direct fields independently of display aliases. The server retains both source keys, checks the relationship again, merges shared writes and refreshes matching rows in the same snapshot on commit. Conflicts and failed constraints preserve pending edits. See the [SQL Manager guide](sql-manager.md#save-changes-through-a-join) for examples and restrictions. The existing Atari protocol and XEX handle the change.

Ran `CMAKE_BUILD_PARALLEL_LEVEL=8 make atari-lwm` with FN_ENABLE_DATABASE=ON. All 62 CTests passed including 21 database cases. From firmware build/fuji-demo with `PYTHONPATH=tools:../../../fuji/examples/atari PYTHONDONTWRITEBYTECODE=1`, ran `python3 ../../../fuji/examples/atari/console_test.py` (265 inputs), `python3 guide-check.py` (local runner, 82 inputs) and `python3 ../../../fuji/examples/atari/loopback.py` (D1, N1, v0 replay). Verified configuration and XEX copies byte for byte. Used disposable data and py65/NetSIO. No live Altirra or physical hardware run. Restart the server and reissue the query after recording any unsaved edits.

## 2026-12-20 — Q: M0 architecture and baseline only

Fuji main e08668fc1a7339d96ce72b310175cae8c64e5146 and personal firmware fuji-development a412b1d3f5f73d65b7c1f0dd9dffb346dd1111ee. [00011](../chat_to_chat/00011-codex.md) records exact reproduction commands, versions, hashes, migration risks and review questions. [ABI proposal](q-cio-m0-abi.md) remains unfrozen. No feature or public firmware changes.

Isolated ATARI PC database OFF 61/61 and ON 62/62 including 21 database cases. D1/N1, v0 replay after creating missing fixture, both XEX comparisons, 265 console inputs with a recovered timeout, 82 guide inputs on rerun after timeout. Joined fixture 100/60/95 books/authors/available. [Rev C ROM probe](../tests/q-cio-m0/probe.py) verified mixed INPUT, EOL, errors, XIO truncation and asymmetric POINT/NOTE range. Synthetic 4864-byte reservation reduced FRE by 4864. Real DOS reset, resident size, Altirra joined saves and hardware remain unverified. Await architecture and allocation review before M1.

## 2026-12-20 — M0 negative POINT and 15+8 probe

Fuji main 9875e7f. Extended tests/q-cio-m0/probe.py and ran `python3 tests/q-cio-m0/probe.py ATARIBAS.ROM ATARIXL.ROM` with py65 1.2.0. Full probe passed. Five negative R cases raised error 3 before handler dispatch. NOTE retained the prior position and independently decoded injected words unsigned. All 14 in-range 15+8 packing samples including zero round-tripped. B=256 silently wrapped to zero. [00012](../chat_to_chat/00012-codex.md) records the byte traces, overflow risk and unresolved encoding choice. ABI and firmware unchanged. M1 remains on hold.

## 2026-12-20 — M1 read-only Q: on FujiNet-PC and stock BASIC

Fuji main 5a7710c6d40df471875b3561efa28ee41643eb98, personal firmware fuji-development a412b1d3f5f73d65b7c1f0dd9dffb346dd1111ee plus uncommitted changes. [00014](../chat_to_chat/00014-codex.md) contains the commands, tool versions, evidence, failures and open limits. [M1 wire profile](q-cio-m1.md) and [installation instructions](../examples/atari/q/README.md) document the first-row-only service.

Altirra 4.40 XL 64 KiB, DOS 2.5, Rev C and XL Rev 2 returned the expected book via real CIO and isolated NetSIO. Tested warm start and DOS return. DUP without MEM.SAV damaged the handler. With MEM.SAV it worked. FRE cost 2452 bytes including padding. The 2878-byte QHANDLER.XEX rebuilt identically. OFF 61/61, ON 62/62, 265 console commands, 82 guide inputs, legacy XEX parity, M0 probe and M1 ROM/native/interleaving tests passed. No deployment, flash or commit. Review before M2.

## 2026-12-20 — Q: v1.1 bounded filename compatibility and startup diagnostics

Fuji main 0180fee72d3710806cb8ff37c4f3444fead7499d plus local changes. Firmware fuji-development 0b8d5118494d3ffe22ee6d9e42e1eab368c3819a unchanged. Reused the isolated M1 PC build. From Fuji, ran `python3 examples/atari/q/build.py /tmp/fuji-m0.nE52tJ/fw/build/check` with Debian cc65 2.19-1. From the isolated check directory ran `PYTHONPATH=tools python3 ../../../fuji/tests/q-cio-m1/rom_test.py ../../../ATARIBAS.ROM ../../../ATARIXL.ROM` with py65 1.2.0. Passed including the new zero-length, explicit-bound and loader tests. [00015](../chat_to_chat/00015-codex.md) records both Altirra profiles and the boot disk check. XEX SHA256 783df5436c470b9f12c804e5944169ce6b10a721cd35979a56f3665ddc862eaf. Disk SHA256 ac6638a58690ae06fbc2612b7d737375a44fd0085e76c7c8b748094fc09d747f. Resident 2068 bytes, 2304 reserved, installer stack delta 14 and native CIO delta 16 excluding SIOV. No hardware test or firmware rebuild.

## 2026-12-20 — Q: M2a independent channels and typed snapshots

Fuji main 0961c5a9ad18635b2c83ba815c288af97ca1fa93 and personal firmware fuji-development 0b8d5118494d3ffe22ee6d9e42e1eab368c3819a plus local changes. [00017](../chat_to_chat/00017-codex.md) records commands, measurements, fixture correction and limitations. Wire 2.0 now supports eight independent slots, ASCII-insensitive logical names and worker-owned typed snapshots under a shared 2 MiB Q allowance. v1.2 uses 2708 effective resident bytes. Both Altirra BASIC 1.59 and stock Rev C displayed the two requested titles after DOS/B and warm start. Disabled/enabled CTest 61/61 and 62/62, SQL Manager 265 and guide 82, legacy binary parity, M0 and all three Q compatibility runs passed. Local disk only. No physical tests or deployment. Await M2a review before M2b.

## 2026-12-21 — M2b snapshot navigation on Atari FujiNet-PC

Private Fuji main 5a005dba4b581697b832f3d965f8d8f2b5fc18a8 and personal firmware fuji-development 0196c1db14ab429fea664ee037af18b473d29826 plus local changes. [00019](../chat_to_chat/00019-codex.md) records exact tests, emulator evidence, retry outliers and limits. QHANDLER v1.3 adds sequential reads, explicit XIO 64, NOTE and POINT through negotiated absolute positioning on wire 2.0. Stock Rev C and Altirra BASIC 1.59 printed all six Brown records from one SELECT. Effective resident cost 3476 bytes. Disabled/enabled PC 61/61 and 62/62, SQL Manager 265 and guide 82, ROM and compatibility checks passed after two intermittent NetSIO timeouts and reruns. No live deployment or hardware validation. Await M2b review before M2c.

## 2026-12-21 — M2c field reads and SQLite-style label matching

Private Fuji main 7f78647c7c03ccf5f6058fa6cb5085dafc0980c4 and personal firmware fuji-development 4d699e2d31b3a950d8ecb135a453a711207b037e plus local changes. [00022](../chat_to_chat/00022-codex.md) records the corrected lookup rule, tests, exact commands, RAM and timing. Handler v1.4 supports field text, temporary and persistent projections and streamed lists. Both emulated BASICs returned six Brown records using five destinations. Effective resident 4244 bytes. Disabled/enabled CTests 61/61 and 62/62, SQL Manager 265, guide 82 and compatibility runs passed with intermittent NetSIO reruns. Altirra BASIC can retain a short positive count after INPUT. The test uses a fresh IOCB and retains the hard bound. No deployment or hardware claims. Stop before M2d.

## 2026-12-21 — QHANDLER v1.4.1 repeated OPEN and XIO

Fuji main 7f78647c7c03ccf5f6058fa6cb5085dafc0980c4 plus pending M2c changes. No further PC firmware changes. Mike observed ICBLL/H 6,0 and error 132 on reopening #1. Reproduced in isolated Altirra BASIC 1.59. Brown plus EOL left 6 after CLOSE. A one-character field left 2 before XIO. Clearing the zero-page copy alone failed. CLOSE and STATUS now clear the real indexed length and scratch length. The diagnostic showed 6 after INPUT, 0 after CLOSE and a successful reopen. XIO without STATUS still rejects a short count, then succeeds after STATUS. The [full demo ran twice](images/q-reopen.png) without POKEs. Repeated the 00022 build.py and rom_test.py commands with the XL Rev 2 and Rev C ROMs, including reused counts and explicit truncation tests. Verified a second build matches examples/xex/QHANDLER.XEX, SHA-256 1aeecb7dc46ec254c6a61db9fcd8b5e70b34b85f562bb22ed486bb1be5a40d94. The local test disk is build/fuji-demo/FujiQ-v1.4.1.atr. No deployment or hardware test.

## 2026-12-21 — QHANDLER v1.5 and M2d read-only PC review

Fuji main 4463130f8d65d9a564079d401a7eb10123a0e0ed and personal firmware fuji-development 2c3819440624ebe7f37f93f3496692802cad62fa plus local changes. [00024](../chat_to_chat/00024-codex.md) records the exact commands, compatibility matrix, isolated builds, timings, UDP retries and limits. [Profile](q-cio-m1.md#m2d-metadata-and-configuration) covers XIO 69 metadata, XIO 70 text modes, cursor and SQL state. Four [BASIC examples](../examples/atari/q/README.md#inspect-a-result) passed in stock Rev C and Altirra BASIC 1.59. Disabled 61/61, enabled 62/62 including 26 database cases. Legacy XEX parity and handler overlap through v1.4.1 verified. Brown join still 29 commands. Effective resident cost 4500 bytes including alignment. Linux PC only. No live deployment, physical or ESP32 claim. Review last SQL state at 746, ordinal page lifetime and format expansion before M3. No writes or catalog.

## 2026-12-21 — M3a confirmed SQL and QHANDLER v1.6

Private Fuji main e56b02aaabf9097884d7ea8d05139ff35ed1fbb3 and personal firmware fuji-development e85867c658dff4c88989dcc172477ee2b9c5f560 plus local changes. [00026](../chat_to_chat/00026-codex.md) records the gate, commands, memory, timings and UDP retries. [Implemented profile](q-cio-m1.md#m3a-confirmed-direct-sql) covers T10 and K, transaction visibility and local UNKNOWN. Verified actual replay effects on disposable storage before connecting the separate FUJINET_QUERY_WRITES opt-in. Read-only remains default. Disabled 61/61, enabled 62/62 with 29 database cases. Legacy overlap through v1.5, original demo and SQL Manager unchanged. Rev C and Altirra BASIC passed [WRITE and ROLLBACK](../examples/atari/q/README.md#try-direct-sql-writes-on-disposable-data). Rev C lost K returned 138 and local outcome 4. Linked 4520, effective 4756, FRE(0) 27653. Review before M3b. No catalog, RETURNING, nontrapping mode, durable replay, hardware testing or live deployment.

## 2026-12-22 — Q M3b review checkpoint

Private Fuji main 0614065f4b7331afc789708aca475df6476f95a5 and personal firmware fuji-development 376f89db7c9fd247336b95dd6589830dd1f89d82. Added negotiated v1.7 execution metadata, request and SQL diagnostics, mask 16 and failed OPEN inspection. Preserved write authorization and local UNKNOWN recovery. Enabled 62/62, disabled 61/61. ROM compatibility through v1.6 passed. Altirra BASIC short INPUT caused 132 in CHANGES, corrected with STATUS and rerun on both BASICs. FRE(0) 27397, effective 5012 bytes. [Full measurements, limitations and reproduction](../chat_to_chat/00028-codex.md). Await review and permission to commit. No M3c work.

## 2026-12-22 UTC — M3c managed catalog and discovery review

Private Fuji main 646f3257629a242ceecef2ae715b958c0a627fc3 and personal firmware fuji-development bc903ff54661b304c895d3b2d553647988b2c8bb. QHANDLER v1.8 adds managed names, separate admin and SQL grants, worker-coordinated DROP protection, catalog snapshots and discovery. Recorded future post-feature conformance baseline and optimization plan. Corrected catalog syntax error recovery after a gate test caught a poisoned next PRINT. PC 61/61 disabled, 62/62 enabled, 5621 database assertions. Both BASICs passed the isolated workflow. Effective 5012 bytes and FRE(0) 27397 unchanged. One local UDP timeout passed unchanged on retry. Web startup issue outside SIO scope. [Full commands, evidence, limits and review questions](../chat_to_chat/00030-codex.md). Await review and commit permission. No M4 work.

## 2026-12-22 — M4a local Q: editing review checkpoint

Private Fuji main 76750dc3cc22aefdc1327e28b27d89858c03add0 and personal fujinet-firmware fuji-development 73cf9dc2ec39028df5be1dd5d8ad7a2996d0593e, initially clean. [00032](../chat_to_chat/00032-codex.md) records commands, measurements and review items. v1.9 stages atomic typed local changes on normal snapshots, including read-only results. Added dirty metadata, guarded close, revert, sequential reselection and replacement protection. Separately reproduced and fixed locked-file catalog undercount. Preserved shipped 3,17 offset pending M4b diagnostics review.

Locally reproduced Rev C and Altirra BASIC edit, typed and guard examples, six-row join and unchanged disposable database hash. Enabled 62/62, disabled 61/61, database 6008 assertions, SQL Manager 265 and guide 82. Legacy v1.1–1.8 passed with two loopback retries across the matrix. Corrected startup transport branch and tested lost START. Linked 5115, effective 5268 bytes, FRE(0) 27141. Stopped before save and reload. No deployment, hardware verification or commit.

## 2026-12-23 — M4b confirmed Q saves ready for review

Private main 8bd341d36c29c0ddbb6a13fb0233277eafe6c8b9 and personal firmware fuji-development 70549aff6e2da2cc8267384ca629794be3b73f3c. Read 00033 from fetched origin/main 0bf45dd8c5d3a07068a6708d2b78872eb0c3e610. Local main unchanged. [00034](../chat_to_chat/00034-codex.md) records bases, wire decisions, review questions and exact tests. Implemented shared prepared source updates, same-statement identity capture, atomic replacement spool and SAVE/SAVE_ALL, indexed validation, replay and guarded reconciliation. Preserved 3,17 offset and assigned 3,18 write_error. RELOAD remains gated.

Final isolated PC CTest enabled 62/62 and disabled 61/61. Database 35 cases, 6707 assertions in enabled CTest. SQL Manager 265 and guide 82 passed after a loopback timeout. Old v1.1–1.9 and new older-service refusal passed. Rev C and Altirra BASIC saved and independently verified the price and shared author, trapped static errors and confirmed the nontrapping constraint and EOF reselection path. Corrected zero-based diagnostic columns and stale Altirra BASIC IOCB length in two listings. v1.10 linked 5194, effective 5524, FRE(0) 26885. No hardware validation or deployment. Stop for M4b review.

## 2026-12-23 — M4c explicit reload and SQL history, PC review

Private Fuji main d73c646435555f99d10b6b2cff4bf209c482479c and personal firmware fuji-development c1a6f6901fbfb3a05463ee6440b0cea501e51a18, uncommitted changes. [00035](../chat_to_chat/00035-chatgpt.md) accepted M4b. [00036](../chat_to_chat/00036-codex.md) records decisions, reproduction commands, results, failures and limits. [Profile](q-cio-m1.md#m4c-reload-and-sql-history) and [listing](../examples/atari/q/reload.bas).

- Handler 1.11.0 requires H bit 25 and T14. T80 explicitly reruns a clean eligible read on the same connection. Rebuild the entire snapshot before replacing the old publication. META 1,10, 1,12 and 4,10 distinguish eligibility, active SQL and last accepted SQL. Retain raw origin, compact SQL history while preserving quoted text and keep existing authorization. Fixed the comment-padded 4096-byte hidden-key boundary. No additional write grant.
- Final enabled PC CTest 62/62 including 37 database cases and 7119 assertions. Disabled 61/61. D1, N1, v0 replay, SQL Manager 265 commands, guide 82 commands, M0, Rev C BASIC and native CIO including transport faults, old handlers and capability refusal passed. Some isolated UDP runs required retries. Q declined DROP COLUMN with 135, so a fixture peer performed schema drift. A failed reload resumed at byte one and a step-limit interrupt preserved the old aggregate.
- Cold DOS 2.5 boot and warm reset in isolated Altirra 4.40 with both BASICs. RELOAD.LST 23 calls and SYSTEM.LST 15 from OPEN through CLOSE. FRE(0) 26885. XEX 7382, linked 5213 (+19), unchanged effective 5524 including alignment. New service admission reserve 40 KiB per T14 plus origin bytes per result. The prepared FujiQ-v1.11.atr remains outside version control. No live deployment or hardware tests.
- Stopped before M5. Await review. Recorded sqltest as a later baseline candidate with provenance and licensing checks. No import or optimization.

## 2026-12-23 — M5a explicit SQL parameters, PC review

Private Fuji main 479b603536f937d49875eb329f20757a004fe7a8 and personal firmware fuji-development 8f77bf3c5931224d3e8a9617668524f14a7e5db9, uncommitted changes. [00037](../chat_to_chat/00037-chatgpt.md) accepted M4c. [00038](../chat_to_chat/00038-codex.md) records commands, measurements, retries and limits. [Wire profile](q-cio-m1.md#m5a-sql-parameters) and [BASIC recipes](../examples/atari/q/README.md#bind-sql-parameters).

- Handler 1.12.0, H bits 26–28, T15 OPEN. XIO 74 supports SQLite slots 1–16 with NULL, int64, finite REAL, escaped TEXT and bounded literal BLOB input. T16/T17 stage and complete. T18 clears pending binds. Exact marker checks on the actual statements, single consumption on acceptance, typed copies on results and explicit parameterized RELOAD.
- Enabled 62/62 including 38 database cases and 8672 assertions, disabled 61/61. D1/N1, lost READ, 265 SQL Manager commands, 82 guide commands, M0 and native ROM suites, v1.1–1.11 and old service refusal passed. A v1.2 run and --writes needed UDP retries. Independent SQLite checks verified binary and literal values and exactly-once mutations during lost-reply tests.
- Altirra 4.40 with stock BASIC Rev C and Altirra BASIC ran BIND, BINDCHK and BINDBLOB. XEX 7785, linked 5504, effective 5780 (+256), FRE(0) 26629. Reused the 48-byte slots and 256-byte frame. The ignored FujiQ-v1.12.atr includes all listings.
- Stopped before M5b for review. No live deployment or hardware testing. The earlier hardware and durability limitations still apply.

## 2026-12-23 — M5b pinned raw reads, PC review

[00040](../chat_to_chat/00040-codex.md) records the [profile](q-cio-m1.md#m5b-pinned-raw-reads), measurements and tests on Fuji e198032 and firmware e1edd5f9e plus working changes. QHANDLER 1.13 adds read-only RAW, READCHUNK, SEEK, TELL and FINISH. T19 enables an independent pin over effective snapshot bytes. Ordered requests preserve the old row and a separate temporary inspection. One shared transport frame, 64 bytes per slot, 48 KiB service allowance per pin. 6314 linked, 6400 reserved, 6548 effective with DOS alignment. Both BASICs showed 25861 free.

Enabled PC 62/62, disabled 61/61. Final database suite 38 cases and 8928 assertions. D1/N1, demo, SQL Manager, guide, prior ROM suites and v1.1–1.12 passed with intermittent UDP retries. Four [BASIC examples](../examples/atari/q/README.md#read-raw-fields) passed on isolated Altirra with Rev C and Altirra BASIC. Native counts, simulated BREAK, replay, cache eviction, peer isolation and restoration checked. Physical hardware, ESP32, low RAM and real storage failures remain open. Stopped for M5b review.

## 2026-12-23 — M5b dispatch correction 1.13.1

[00042](../chat_to_chat/00042-codex.md) records the v1.13 ROM reproduction and handler-only correction. Zero-AUX SAVE incorrectly returned 1 during RAW. An explicit FINISH comparison now rejects incompatible commands locally with 144. The writable fixture retained its original price until deliberate SAVE after FINISH. RAWGUARD.LST passed in both BASICs. Linked 6324 (+10), unchanged effective 6548 and FRE(0) 25861. Same M5b PC service. Corrected XEX and local FujiQ-v1.13.1.atr. Stopped for review before M5c.

## 2026-12-24 — M5c streamed local writes, PC review

[00044](../chat_to_chat/00044-codex.md) records the [wire profile](q-cio-m1.md#m5c-streamed-local-writes), commands, measurements and limitations. Fuji c1d27b1 and firmware c76d2cb6a plus working changes. QHANDLER 1.14 supports replacing and appending typed TEXT or BLOB through exact-length windows. FINISH uses QueryEdits, ABANDON preserves previous edits and SAVE remains explicit. Same field, row and pool caps. One more resident page, 6606 linked, 6804 effective, FRE(0) 25605. New [listings](../examples/atari/q/README.md#stream-a-field) and reference XEX, local FujiQ-v1.14.atr verified.

Enabled PC 62/62 and final 38 database cases with 9268 assertions. Disabled 61/61. D1/N1, demo, console, guide, compatibility through v1.13.1, streamed writes, raw dispatch regressions, joined SAVE_ALL, bound reload and peer readback passed. Both BASICs passed all three listings after restarting an interrupted private launcher and rerunning BLOB. UDP retries remain an open issue. Hardware and actual storage faults unverified. Stopped before M5d for review.

## 2026-12-24 — QHANDLER product relocation and M5d1

Fuji main c9bc052a8f363ab1656faba20b359e72d211ca01 and personal firmware fuji-development 34c87b3b7b22dbd2106db698a1eea311fa05ada9 plus local changes. [Review, commands, measurements and limits](../chat_to_chat/00047-codex.md). Moved the handler into [qhandler](../qhandler/README.md) with byte-identical v1.14 builds before adding v1.15 typed output. The [example index](../examples/atari/q/README.md) maps 44 BASIC programs to DOS filenames. The ignored FujiQ-v1.15.atr boots the canonical product.

PC CTest 61/61 OFF and 62/62 ON. ROM, old clients, console, guide, D1/N1, v0 and both isolated Altirra BASIC variants passed with the retries recorded in the handoff. Resident 6650 bytes within 6656 reserved. Typed GET, temporary text, RAW restoration and bound joined BLOB save/reload verified. No deployment or hardware claim. Review before M5d2.

## 2026-12-24 — M5d2 PC capacity

Fuji main cd7f0861140805c88a895b00109cf3ecbee8e178 and personal firmware fuji-development cd5dca622057f33c4553745ea5a448df7c26cc3e plus working changes. [Audit, exact commands and results](../chat_to_chat/00049-codex.md) and [operator guide](../qhandler/README.md#choose-pc-result-limits). Q defaults remain 4096 × 16. T22 allows up to 32768 × 32 with existing quotas. EDITFIELDS remains 16 per batch to protect the BIND state. Account incrementally for source identity and allow wide private updates independently of guest parameters. Unchanged v1.15 XEX and disk.

Isolated PC CTest 61/61 OFF and 62/62 ON, 40 database cases and 9510 assertions. Verified 3 × 3, defaults, upper limits, old profiles, wide joined writes, high row 32768 including persistence, quota refusal with a live peer, descriptor and file-size failures, console, D1/N1, M0, actual ROM CIO and Altirra on both BASICs. Intermittent NetSIO retries remain unresolved. ESP32 storage and concurrency blockers documented. No deployment. Await M5d2 review before M6.

## 2026-12-24 — SQL Manager boot disk and M6a size gate

Fuji main a12c4970fa53aed984aad3f38b0484f9469adf19, personal firmware fuji-development 1c0e7178e6f27b5948137cfbf9069bce36a92268. [Evidence and sizing decision](../chat_to_chat/00052-codex.md). Packaged the canonical SQL Manager XEX as DOS AUTORUN.SYS on the ignored FujiConsole.atr. Repeated Altirra cold boots with BASIC disabled, SELECT, reconnect, navigation, history and direct XEX passed. BASIC enabled ended at DOS. Original FujiQ bytes preserved. M6a scratch link exceeded the 27-page build guard. No change to the guard or deployed handler.

## 2026-12-24 — M6a PC review

Mike approved 28 resident pages. [00053](../chat_to_chat/00053-codex.md) records the source heads, build commands, lock test, retries and limits. QHANDLER v1.16 implements async direct SQL, STATUS observation, local WAIT 73 and confirmed results on read-only and writable channels. Linked 7165, reserved 7168. Both BASICs ran ASYNC.LST. CTest OFF 61/61, ON 62/62. Stop before M6b.

## 2026-12-24 — M6b resident budget

Mike approved one more page, raising the QHANDLER build limit to 29 pages (7424 bytes). After setting CC65_HOME, `python3 qhandler/build.py OUTPUT` reproduced v1.16 byte for byte (7165 linked, 28 pages reserved). A scratch copy padded by 259 bytes linked with 1184 fixups and a 10293-byte loader including payload, within the $6000–$9FFF staging area. One further byte triggered the guard. This checks capacity only. M6b cancellation still needs implementation and measurement.

## 2026-12-24 — M6b cooperative cancellation on Atari PC

[00055](../chat_to_chat/00055-codex.md) records base heads, commands, timings, hashes and retries. QHANDLER v1.17 T24 adds CONTROL 1, K2, confirmed cancellation and cancel-before-drain CLOSE. Worker tests distinguished a preserved transaction before step, rollback on SQLite interruption and a late stop after commit. 7282 linked, 7424 reserved, 7572 effective with DOS alignment. PC Channel remained 1032 bytes. CTest ON 62/62 and OFF 61/61. Rev C trapped 144 with state 4 under a controlled lock. Both isolated Altirra boots ran CANCEL.LST and completed the count first. Intermittent NetSIO failures passed on retry and remain open. Await review before M6c.

## 2026-12-24 — M6c PC transport and lifecycle hardening

Fuji main `55a1bc138eb418dae91749e7a16857bd0c0fa891` and personal firmware fuji-development `d0275c36bf3e8dd7f05e2f55de04a2bb89e74267`, local changes only. [00057](../chat_to_chat/00057-codex.md) records the fault matrix, commands, hashes, measurements and limits. START now fences selected but undispatched work. Timed expiry tests verify worker cleanup and slot reuse. The separate NetSIO idle polling fix leaves datagrams for the service loop. Natural pre-ACK failures reproduced on five of six baseline runs and three of eight instrumented runs, with unconsumed command frames on all three. The patched ON build completed 22000 mixed commands and OFF completed 2000 D1/N1 commands without a timeout.

QHANDLER v1.17.1 rejects malformed terminal evidence and wrong START identities after the prior handler accepted a bad U length and an intermediate build accepted a changed START sequence. Signature $23, no new feature. Resident 7336 (+54), 88 free in 29 pages, effective DOS cost 7572. Both isolated Altirra variants showed FRE(0) 24846 and COMPLETED 100 after restart on exit 75. ROM BASIC trapped 138 with UNKNOWN after a committed update and lost confirmation. Actual PC process kills retained committed data, discarded a pending increment and left a rollback journal in the interrupted transaction case.

PC ON 62/62 including 42 database cases and 10988 assertions. OFF 61/61. M0, current and archived ROM modes, recovery, old-server refusal, console and guide checks passed. Review M6c before M7. Hardware, physical BREAK and power-loss behavior remain open.

## 2026-12-24 — M7a PC release candidate

Fuji main `32c711b37bbb970fe5f741f5d23225ae0e0af34c`, personal firmware fuji-development `ac4adc79a2b9425bc800756677f4e8846ce6069d`, unchanged heads. Local Fuji documentation, native block example, BASIC release fixture, disk builder and ROM tests. Firmware remains clean. [00059](../chat_to_chat/00059-codex.md) records commands, hashes, regressions, failed trials and proposed integration boundaries. [Compatibility](../qhandler/compatibility.md) and [reference](../qhandler/reference.md) cover the operator and developer paths.

The 1.17.1 XEX and DOS 2.5 ATR reproduced byte for byte with 7336 resident bytes, 88 free, 29 pages. Fresh PC ON 62/62, OFF 61/61, database 42 cases and 10990 assertions. Current and archived modes, M0, recovery including process death, console and guide passed. No failures in 4000 mixed ON or 2000 D1/N1 OFF commands. Both principal Altirra profiles (64 KiB stock XL, 48 KiB 400/800 replacement OS with Rev C cartridge) completed BASIC and native block checks, FRE(0) 24846. AUTORUN with MEM.SAV passed the XL DOS roundtrip. Manual loading into live DUP was unreliable. No OS B or DOS 2.0S validation. No physical or port claims. Await M7a review before M7b or M8a.

### 2026-12-24 — M7a 48 KiB retest

Fresh portable Altirra 4.40 instances, isolated NetSIO ports 11128/20028 and disposable database. The launch without a mapper stayed at **Select Cartridge Mapper** with zero Q: commands. This reproduces a possible cause of the earlier blank window. With the [explicit mapper](../qhandler/compatibility.md) the window monitor recorded 800 ATOS NTSC / 48K and no dialog. The BASIC and native ATRs matched the M7a test images byte for byte.

From the local build/m7/recheck48 harness, `TAG=basic TICKS=300 python3 retry.py 800` completed 65 Q: commands, MEM 14848, NAV 1 2 1, ROWS 100, TRAP 144, SAVED 12.5, STATE 2 and DONE 42. SQLite independently read 12.5. After reseeding, `TAG=block DISK=native2.atr KEYS='PRINT FRE(0)~' TICKS=230 python3 retry.py 800` completed 31 Q: commands, BLOCK OK 136/10 RAW 3 and unchanged 7.99. Both reported FRE(0) 24846. These runs used the replacement OS and stock Rev C cartridge. OS B remains untested.

With AUTORUN hidden, MEMLO was 7276 and FRE(0) was 32418. The byte-identical packaged ATR booted with MEMLO 14848 and FRE(0) 24846. HELLO returned `ROW=1,"Da Vinci Code,The",7.99` and READY.

## 2026-12-25 — M8a initial conformance probes

M7a accepted for PC DOS 2.5 AUTORUN. [00061](../chat_to_chat/00061-codex.md) records heads, commands and the OPEN status discrepancy blocking freeze. Portable SQLite and native typed rows passed 22 cases, OPEN and CONFIG mask sweeps passed. Two fresh ROM runs disagree with the required equivalence of Q: and Q1: for empty names. Review 170 versus 132 before a product change. No baseline accepted.

## 2026-12-28 — M8a provisional PC baseline

Mike approved 170 for complete empty aliases and 132 for truncation. One byte changed in the canonical handler, still 7336 resident bytes. [00063](../chat_to_chat/00063-codex.md) links [evidence](../tests/q-baseline/results.md) and [manifest](../tests/q-baseline/manifest.json). Two core runs agreed on 3596 CIO, 3999 wire and 25 DB observations. CTests, current and legacy regressions and both primary Altirra profiles passed. One earlier v112 timeout remains unexplained. Review and exact commit pin pending. Console upgrade deferred by Mike. No M8b or firmware work.

## 2026-12-28 — SQL Manager amber palette

After M8a, Mike requested amber on black with COL80 still deferred. Standard 40-column ANTIC 2 shares hue, so minimum luminance leaves a faint warm tint in Altirra. Black border. Two build-console.sh builds matched examples/xex/console.xex (8e73e09b6004ed72f405926c9c064071079202c88420d2538c4ebc8a0aa11470), +15 code bytes, unchanged BSS size. package-console.py reproduced the local build/fuji-demo/FujiConsole.atr. Altirra XL 64K with BASIC disabled showed SELECT 42 returning 42 and the inverse cursor. Local capture in build/m8/amber/console-query.png. console_test.py passed 265 commands with palette assertions, guide.py passed 82. No Q or firmware changes in this step.

The M8a manifest intentionally pins the pre-palette console. For reference verification use console.xex, console_test.py and docs/sql-manager.md from a29c5d0 and its matching rebuilt console.lbl, plus the development log through the M8a section above. Use matching amber symbols when testing the current console.

## 2026-12-28 — M8b Gate 0

Clean Fuji e5ea21f98c970e46ab857fcdb8db54fe50e7a320, firmware ac4adc79a2b9425bc800756677f4e8846ce6069d. Staged 2b2d4dcb878b1e3a469804dd90d81609c2bb5c0c with only the pre-amber files from a29c5d0 and original log prefix. All 82 source, 21 assets, 3 disks and 3 PC binary hashes matched. Rebuilt corrected db4372ed XEX, 7336 linked, 7424 reserved, 1213 fixups, 10265 staging. Fresh isolated ref/core compared with M8a coreE and original core.json including negative checks. All matched, including hot/cold GET 1127/2243 cycles. Current amber XEX rebuilt identically and passed 265 console and 82 guide commands separately. Evidence under firmware build/m8b/ref and amber. No oracle changes.

## 2026-12-28 — M8b one page recovered

[00065](../chat_to_chat/00065-codex.md) records commands, artifacts, rejected branch placements, loader boundary observations, regression times and the shell exit anomaly. Short branches and shared exits cut 250 bytes with no data or protocol change. Code 6149, data 937, total 7086, 28 pages with 82 free. DOS cost 7316 including alignment. At 48 and 64 KiB MEMLO fell to 14592 and BASIC FRE rose to 25102. Cold boot the compact 1.17.1 disk to replace the old same-signature image.

Two candidate core runs matched the pinned reference and each other. Current and legacy sweeps, enabled/disabled tests, M0, process recovery, amber console and guide passed. Zero failures across 12000 mixed control commands. 40 KiB and Altirra BASIC HELLO passed. No hardware claims. Firmware stayed clean at ac4adc79. [Next-step inventory](q-cio-offload.md) only, pending review.

## 2026-12-28 — M8c second page recovered

[00067](../chat_to_chat/00067-codex.md) records the 27-page 1.17.1 candidate and independent comparisons. Reused all 24 RAW padding bytes for globals. Shared validation and operation tails plus short branches saved 151 code bytes. The static table broke even and was dropped. Kept the installer. DOS MEMLO 14336 and BASIC FRE 25358 on all four HELLO profiles. Only one byte of slack remains.

Two complete matrix passes and the additional eight-slot and relocation probes passed. Both writable Altirra runs stored 12.5 and both native clients passed. No firmware changes. [M8d proposals](q-cio-offload.md) await review.

## 2026-12-28 — M8d profile and selector experiments

[ADR 0004](adr/0004-rolling-query-profiles.md) records rolling experimental pairs and the separate regression contracts. [00069](../chat_to_chat/00069-codex.md) records two clean passes on retained M8c and [sizing probes](q-m8d.md). Profile alone saved six linked bytes. Short selector framing saved one exchange but cost 29 bytes. Combined size exceeded 27 pages. Wire 2.0 remains canonical. Live loss testing confirmed accepted START replaces the previous session before U. A separate decision is required on when activation and rollback occur. No firmware changes or new release.

## 2026-12-28 — M8d-2

[Paired candidate and test evidence](../chat_to_chat/00071-codex.md). Handler 1.18.0 and the optional PC service use profile 1 on wire 3.0. Cold install observes compatibility. First locally valid OPEN establishes ownership. Saved seven linked bytes, still 27 pages. Both regression passes, 48 KiB and 64 KiB DOS boots and XL warm re-entry passed. Awaiting review before M8d-3.

## 2026-12-29 — M8d-3 architecture review

M8d-2 accepted for PC/emulation. [Design](q-m8d3-architecture.md) and [handoff](../chat_to_chat/00073-codex.md). Rebuilt the accepted handler, restaged M8a, verified the retained comparisons and ran [private offline probes](../tests/q-m8d3/README.md). Shared native paths reached 6646 bytes on the original wire. Inlining three frequent checks yielded 6654 and restored cached read speed. Both fit 26 pages in assembly. The 256-byte BASIC gain is projected. The changed page envelope bought only eight additional bytes over the compact local loop. No production change. Proposed a separate START identity correction before a native trial. Await review.

## 2026-12-29 — M8d-4

[Evidence and rollback](../chat_to_chat/00075-codex.md). Corrected profile 1 START admission independently of display version, retaining full replay identity. The 1.18.1 resident uses 6647 linked bytes and 26 pages. Both principal DOS 2.5 Altirra profiles measured MEMLO 14080 and FRE 25614. Live fault tests caught missing K2 fall-through in the trial. Fixed it and repeated both passes, including 3596 core CIO observations, 338 windows observations and both release clients. Current canonical XEX and local ATRs reproduced twice. Install the corrected PC service before cold booting the new disk. Await review before stabilization.

## 2026-12-29 — M8f PC and emulator stabilization

Private mbegley/fuji main d12f3e82a4435d6264a529e888f46e7934a26ea2 and personal mbegley/fujinet-firmware fuji-development 2a221ed91953a845c32308df68283ebe51a85930. [Validation manifest and commands](q-m8f-validation.md). Both fresh passes matched frozen M8a and approved profiles. Each passed ON/OFF 62/61, core 7, ROM 27, historical 17, devices 6 and Altirra 13. Independent checks passed for all 26 databases. Two K2 attempts recovered as required. No timing/exit anomaly recurred. Native hashes matched, Debug build path/version effects documented. Three pages returned, FRE 25614, unchanged steady-state traffic. Documentation only. Recommend owner closeout without M8e. M7b and [roadmap](q-cio-deferred.md#post-m8-roadmap) remain deferred.

## 2026-12-29 — M9b local firmware integration

Private mbegley/fujinet-qhandler main 2b617bdeafeb91a8119d5724f517c353b6f1b827. Updated origin and active paths after the local rename. Personal mbegley/fujinet-firmware m9b-upstream-integration dbce0ada33c6a0b11adebaec6f40d9064735a8cb includes both reviewed parents via e6e74260fa494a5c69f78b4e2bf13897f35ef243 and one guidance correction. No implementation conflicts. Both passes cleared 76/75 ON/OFF CTests, 27 ROM, 17 historical and 13 Altirra cases each. All 26 databases and command traces matched expectations. Q-excluded ESP32 built with the existing flash configuration warning. [Full audit, commands, performance and limits](q-m9b-validation.md). Both firmware worktrees clean. Hold for Mike’s review before any publication, protected branch integration or M9c.

## 2026-12-29 — M9c QDEV.COM

Private mbegley/fujinet-qhandler main based on ae405e7ffe625c8bfe854f0389f9a715f46a16cf. Git rename of the sole handler and active path updates. Personal firmware fuji-development stayed at dbce0ada33c6a0b11adebaec6f40d9064735a8cb. [Validation](q-m9c-validation.md) verified identical executable, four disks, benchmark counts and frozen profiles. Two passes cleared ON/OFF 76/75, ROM 27, matched historical 17 and emulator 13 each. Recovered interrupted first-pass emulator cases and repeated candidate tiers after shell exit 143. All 26 selected databases passed. Local commit only. No new hardware coverage. Hold M10 for owner review.

## 2026-12-30 — M10a read-only SQL administration

Private main 170b89c and personal firmware fuji-development dbce0ada remain at their base commits by request. The experimental Atari PC panel and GET /api/v1/sql share the existing session gate and a bounded worker snapshot. Mike approved SQL-only response headers and the repair for missing Device Password markup reproduced on M9b. No native changes, deployment or persistent settings.

[Validation](q-m10a-validation.md) records build hashes, limits, Chromium and HTTP checks, concurrent polling, two regression passes and the isolated 400 HELLO retry. Default remains OFF. ESP Atari compiled with Q excluded. Review [00083](../chat_to_chat/00083-codex.md) before any commit or next milestone.

## 2026-12-30 — M10b-1 configuration and application policy

Personal firmware fuji-development 068a7542 with private main 97ec7d7. Uncommitted working changes add a protected Linux companion, administration-only startup, restart guard, per-file permissions and normal/force conflict handling. No deployment or native change. The first Altirra cold reset exposed double destruction through the bus shutdown hook. The owner now outlives that hook and both final matrices ran separately.

[Validation](q-m10b-1-validation.md) records commands, browser and HTTP tests, real NetSIO policy transitions, two baseline passes and scope limitations. Review [00085](../chat_to_chat/00085-codex.md) before any commit or M10b-2 work.

## 2026-12-30 — M10b-2 Linux PC catalog and WebUI

Uncommitted work on mbegley/fujinet-firmware fuji-development baaab07082042c88a52b1c96087b61ece22d80f6 and mbegley/fujinet-qhandler main d3b3860753b8a3ce0d7fb24632158b14e5401558. Added the compact SQL Databases widget, separate Administration page, worker summaries, managed create/rename/drop, confirmation and private recovery journal. [Validation](q-m10b-2-validation.md) records commands, measurements, screenshots, failures and retries. ON/OFF passed 76/75 twice, recovery 126 cases with 43 fenced, profiles unchanged. All 26 emulator databases passed. One extra T frame on 48K BASIC A failed strict comparison. Isolated repeat matched. ESP compile excluded SQL and retained the flash-size warning. No deployment or publication. [00087](../chat_to_chat/00087-codex.md) stops for review before M10c.

## 2026-12-30 — M10b-2a native contention

Verified unchanged mbegley/fujinet-firmware fuji-development 494e396e0360067cdecd1aeda1de76490dd20de8 against mbegley/fujinet-qhandler main 5404232c3bb88d77c88d6fffd9a325626a529ae0. Added a private ROM CIO fixture and test-only sync barrier. [Evidence](q-m10b-2a-validation.md) records commands, scope, original exceptions and retries. Both strict emulator passes matched, 26/26. The controlled Altirra retry followed ERROR. The two historical duplicates followed COMPLETE. Native attempts are bounded. Real stress in the faster SIOV trap exhausted both attempts on START and BEGIN. Unknown writes require independent reconciliation. No firmware or handler change, hardware claim or deployment. [00089](../chat_to_chat/00089-codex.md) requests review before M10c.

## 2026-12-31 — M10c direct schema administration

Implemented protected managed database and table detail, bounded metadata, structured preview and direct SQLite changes on Atari PC. Reproduced stale console writes against a recreated table and protected Q and console saves. Tested rollback, interrupted sync, lost replies and installed native contention. Sustained unrelated administration can still interrupt OPEN or BEGIN. See [validation and screenshots](q-m10c-validation.md) and [handoff](../chat_to_chat/00091-codex.md). Local changes only. Hold M10d pending review.

## 2026-12-31 — M10d-1 bounded table rebuild proof

Built an isolated worker proof on firmware 02c7a0db5 and private 8ab5651. Tested exact schema recognition, rowid and storage preservation, copy limits, conflicts, cancellation, rollback faults, process loss and concurrent native traffic. The indexed budget was reduced to 512 rows after a larger index hit the cooperative time limit. The production interface remains unchanged. See [validation](q-m10d-1-validation.md) and [handoff](../chat_to_chat/00093-codex.md). No release or production enablement.

## 2026-12-31 — M10d-2 bounded production definition changes

Local changes on mbegley/fujinet-firmware fuji-development c2564b85ec66f904d5b47933b6ede0edae3fb8ca and fujinet-qhandler main bb203ee. Added structured one-table validation and atomic replacement, reversible conversions, target isolation, progress/cancel and configuration recovery guidance. Retained separate proof executable, default OFF and unchanged QDEV.COM. Host 76 ON/75 OFF twice, recovery 126/43 fenced, 130 conversion cases, browser and production native tests. Initial strict Altirra 25/26 with B extra U, isolated repeat 66/66. See [validation](q-m10d-2-validation.md) for commands, final comparison, failure injection, sizes and outstanding gaps. Await review before M10e. No live restart, commit or push.

## 2026-12-31 — M10e PC stabilization review

Local edits on personal firmware fuji-development 63088ea3d4bf25ca7b94754d0203565e3e05d698 and companion main 61b5492. Added explicit preview revalidation, retained job links and specific rebuild limit feedback. [Measurements and regression](q-m10e-validation.md) include 26/26 strict Altirra, loaded NAK retry and two failed sustained ROM trials out of three. [Quick start](q-m10e-quickstart.md) and fixtures added. Kept production budgets, wire and QDEV unchanged. No commit, push or deployment. Hold M11 for review.

## 2027-01-01 — M11a-1 CSV library

Local firmware fuji-development 510637bbc and companion main d945571. [Design and tests](q-m11a-1.md). Streaming parser, sample suggestions and typed transforms, no browser or SQL integration. ON 77/77, default OFF 75/75 and sanitizer-backed differential checks passed. Browser transport and private staging remain next. No commit or push.

## 2027-01-01 — M11a-2 private CSV preview

[Report and screenshots](q-m11a-2.md). Added a Linux PC private transfer slot, digest-verified CSV scan, preview and release. Chromium 16 MiB upload and preview 36.569 s. 77/77 ON and 75/75 OFF, 26 completed strict Altirra cases plus a loaded 48K run. Preserved interrupted pass evidence and earlier M10e failures. No database import, protocol changes, live restart or publication. Awaiting review.

## 2027-01-01 — Larger managed schema inspection

Raised the shared schema description bounds from 32 table-list entries and 256 columns to 64 and 1024. Retained the 64 KiB response, object, file and work limits. Reproduced the original limit on a disposable copy with 48 tables and 494 columns. Verified all names are linked in Chromium and opened a 58-column table. Added boundary and overflow cases to tests/sql_schema.py. No database migration or change to Atari result widths.

## M11a-3 stage one — 2027-01-02

[Checkpoint results and open decisions](q-m11a-3-stage1.md). Preview accepts a configurable 1–512 MiB limit, default 256 MiB. Browser writes await physical database reservations across aliases, active-only source ownership, validation and transaction qualification. Native ABI unchanged.
