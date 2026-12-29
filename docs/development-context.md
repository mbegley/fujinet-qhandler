# Fuji — development context

This is the project handoff, not a frozen specification. Use the [language specification](language-specification.md), [architecture](architecture.md), [protocol draft](fujinet-protocol.md), [roadmap](roadmap.md), and [ADRs](adr/) for durable design decisions, and [development log](development-log.md) for implementation evidence. If code and documents disagree, identify the discrepancy rather than silently changing the design.

## QHANDLER

The [resident Atari handler](../qhandler/README.md) is a separate working deliverable. Its source, binary, build and packaging tools live together. [BASIC programs](../examples/atari/q/README.md) exercise the product. M5d2 adds [PC result limits](../qhandler/README.md#choose-pc-result-limits) to the service. Keep the canonical v1.15 binary. Check META 7,1–2 before assuming a limit.

## Purpose

Fuji is a proposed C/Pascal-like procedural language for retrocomputers. Develop and compile on a modern PC, but execute native code on the retrocomputer. Atari 8-bit/6502 first; other 6502 platforms and eventually Z80 and other CPUs are candidates. The goal is portable source through hardware libraries without sacrificing access to platform-specific capabilities. FujiNet acts as an optional intelligent data/processing coprocessor, not a prerequisite for ordinary local programs.

An email browser is the first substantial demonstration: Atari renders an index (to/from, subject, received timestamp) and show view (headers and streamed body); FujiNet keeps IMAP mail in a local SQLite database, ideally using IMAP IDLE plus periodic reconciliation. The host should be able to browse cached mail offline. Modern authentication/TLS, MIME, encoding, sending and attachment handling need separate work.

## Established direction

- Native machine code is non-negotiable; no host bytecode interpreter. Consider a standalone compiler CLI with VS Code integration, target-independent IR, and cc65/LLVM-MOS or direct native codegen. Backend choice is open.
- Use readable syntax, long identifiers, no required type sigils or trailing semicolons, and equivalent do/end and brace block forms. Static typing with inference, default int16, explicit fixed widths, Ruby-like enumerators, fixed-capacity strings and explicit recursion declarations are the current draft, not finalized grammar.
- Account for the 6502's 256-byte hardware stack including return addresses, interrupts and OS usage. Analyze call graph and stack budgets, avoid unbounded recursion, favor static frames or software stack as appropriate. Avoid mandatory heap or GC on the retro host.
- Abstract graphics, sound, keyboard, storage, timing, interrupts and services behind libraries. Platform escape hatches remain possible. Design transport independently of Atari SIO so other targets can adopt services.
- Local and remote values share logical types but not storage or performance costs. Prefer explicit remote reads/writes, typed query descriptors and bounded streaming. Avoid implicit materialization of large datasets or accidental SIO per field access.
- Support remote metadata separately from payloads: count, zero-based index, index(x), current, first/last, next/previous, version and metadata cache validity. A compact descriptor can keep known count/index locally. Counts for arbitrary filtered SQL may be slow/unknown; seek capability, ordering and consistency must be defined. Changes invalidate cached metadata; missed notifications require reconciliation.

## Peripheral services and transport

SQLite is the initial relational engine and can also back persistent key/value storage (Redis-inspired, not Redis compatibility). It is an in-process C library, not a standalone server. Database files should ultimately live on FujiNet-managed SD storage. A single worker owning SQLite connections with bounded request/result queues is a proposed design; distinguish a completed request from an unsolicited event.

Candidate Atari CIO devices:
- F: general programmable service, accepting Ruby-like expressions, executing on FujiNet and returning a result/remote object handle.
- Q: direct SQL/parameterized database service independent of Ruby.
- V:, X:, O: possible later value, extended processing, object interfaces; not commitments. The namespace is not guaranteed collision-free.
- N: scheme integration and direct SIO access remain alternatives. CIO letters do not travel over SIO: Atari handlers translate to numeric device IDs/commands. Investigate existing IDs, handler table capacity, command dispatch and existing services before assigning anything. Native Fuji runtime may use direct SIO; CIO handlers would also serve BASIC, Action! and assembly.

The initial idea of Rails on FujiNet is better treated as a desired programming experience than a literal framework requirement. Investigate mruby first, then mruby/c if needed; expose SQLite via native bindings and implement a small ActiveRecord-inspired query API, rather than pulling in Rails. A persistent console-like interpreter session and result handles are proposals. Bound object lifetimes, quotas, execution time, cancellation and cleanup; do not expose arbitrary evaluation as an unauthenticated network service. Full Ruby compatibility and ESP32 resource feasibility are unknown.

Atari FujiNet's existing network PROCEED signaling is a promising mechanism for both asynchronous request completion (host continues executing while the peripheral works) and notifications such as incoming mail. Reuse its design if applicable; verify against code/hardware. ISR sets a flag; normal host code retrieves status/events and data. Shared notification lines require service/request identification and polling fallback. Do not assume a database notification mechanism already exists.

## Current checkouts

The active private Q: project is mbegley/fujinet-qhandler on main. Use sibling checkouts ~/atari/fujinet-qhandler and ~/atari/fujinet-firmware. See the [current plan](q-cio-implementation-plan.md) and [accepted PC validation](q-m8f-validation.md). The original language design remains private here. No migration to the public language repository has been approved.

## Original environment and proof of concept

The following records the early project environment. Use the current handler and firmware guides for builds.

Two independent repositories:
- Private companion (now mbegley/fujinet-qhandler), main: language specifications and future compiler/runtime/editor tools.
- mbegley/fujinet-firmware, public fork, fuji-development: peripheral implementation. Upstream is FujiNetWIFI/fujinet-firmware; master tracks upstream. Never push or open PRs against the official project without express authorization.

Suggested sibling checkouts under ~/atari in Ubuntu/WSL2, with Windows Altirra and FujiNet-PC bundle/NetSIO hub. User has successfully tracked ISS in Altirra connected to stock FujiNet-PC and built PC and ESP32 firmware. WSL PC builds use CMake and require Mbed TLS 3.x; ESP builds use PlatformIO/ESP-IDF, not Arduino. Read upstream firmware AGENTS.md, CONTRIBUTING.md, docs/cpp-style.md and build-sh.md. Build commands verified in upstream guidance: ./build.sh -p ATARI -g (host debug build + tests), (cd build/dist && ./run-fujinet), ./build.sh -b (selected board firmware build). Do not upload firmware (-u) or filesystem (-f) without permission. The Windows bundle hub and WSL networking arrangement may require configuration; do not claim the modified WSL binary has been tested against Altirra yet.

Initial firmware baseline commit: [a26aa0975](https://github.com/mbegley/fujinet-firmware/commit/a26aa0975bee24ad250ec15722d05672609d0d36). Source inspection confirms vendored SQLite and CMake targets fuji_sqlite and fuji_database, a thin fnDatabase wrapper, and a PC-only startup smoke test. User confirmed the test populates a persistent DB. Exact baseline measurements and gaps are in the development log. No compiler implementation, ESP SQLite port, worker, Ruby interpreter, new SIO service or host handler has been demonstrated.

## Original work proposal

1. Review the current diff and upstream conventions; reproduce PC smoke test and regression-test normal Altirra disk/network use. Make the test explicit/opt-in with configurable database location and bounded output; no unconditional writes to a user database on startup. Address errors, cleanup, tests and directory documentation as needed.
2. Investigate ESP32 SQLite integration: pinned SQLite version; ESP-IDF/SD filesystem and compatible VFS, locking and fsync semantics; journaling/recovery; safe memory allocation and PSRAM usage. Build without flashing, compare to baseline, then get explicit permission to test on hardware. Keep experimental PC code from breaking normal firmware builds.
3. Implement the smallest transport-neutral worker and a minimal direct SIO query (Q candidate) with bounded result retrieval, before optimizing the interpreter. Validate real bus timing and SD contention; no query in timing-sensitive SIO or ISR paths. Use parameter binding, explicit limits, timeouts, error reporting and cleanup.
4. Investigate mruby memory/flash overhead on PC then ESP32, bind SQLite and build a minimal console-like F service only once the underlying data service is credible.
5. Implement optional CIO handlers/runtime, metadata/remote collections and the native compiler vertical slice; evolve the email demo and later second target.

Keep implementation steps small and testable. The milestone order is a proposal, not a mandate to build every service before starting the compiler. Jira tracks work; the two repositories hold source and versioned project knowledge.

## Working agreement

Use the language repo for shared design and development log, and firmware fork for implementation and upstream-compatible changes. Read relevant documents before changes. Keep speculation distinct from measured results. Do not publish private information, credentials, user data or private project documents in the public firmware fork. Do not commit, push, open PRs, change Jira or flash hardware without explicit authorization. Prefer reviewable diffs. At the end of a significant session record tested commands, target, commit, results, regressions, open questions and next step in the development log; keep architecture/specification changes separate and deliberate.
