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
