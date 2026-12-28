# Architecture

## Proposed component boundaries

```text
VS Code extension -> standalone compiler CLI
                       |
                  parser / type checker
                       |
                  intermediate representation
                       |
                  native backend + linker
                       |
                  Atari XEX / other target format
                       |
                  target runtime and libraries
                       |
                  transport adapter -> FujiNet services -> SQLite / SD
```

Native compilation is a firm decision. A standalone compiler and target-independent IR are proposed. Evaluate C transpilation with cc65 or LLVM-MOS against direct assembly generation before selecting a backend. Z80 support requires a separate backend/toolchain.

## Host
Application logic, display, input and bounded buffers run natively. The runtime provides platform services, typed serialization and remote cursor management. Build outputs should include a memory map and optional debug symbols.

## Peripheral
FujiNet runs on ESP32 hardware; exact firmware headroom and SD filesystem compatibility require measurement. Proposed services include SQLite, persistent key/value storage, notifications and IMAP synchronization. A serialized database worker is a candidate to coordinate host reads and mail writes. Bound memory, time and cursor lifetimes; avoid holding transactions across idle host sessions where practical.

## Tooling
VS Code invokes the CLI for build and launch. Investigate Altirra automation and real-hardware deployment via FujiNet disk/network facilities. A future simulator or desktop service can support protocol tests without physical hardware.

## Risks and validation
Measure firmware RAM/PSRAM, flash, SD I/O, transaction durability and SIO latency. Verify SQLite port compatibility and concurrent workload behavior. Keep hardware-specific code isolated and validate abstractions on a second platform. No feasibility tests have yet been performed.

## Experimental database clients

[ADR 0004](adr/0004-rolling-query-profiles.md) governs Q profile matching, failure handling and matched rollback. The portable service owns logical operations. Each native adapter owns its local calling convention and accounts for delivered bytes independently from prefetched data.
