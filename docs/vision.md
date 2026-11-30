# Vision

## Agreed direction
Fuji is a C-like language for retrocomputers that compiles to native machine code. Atari 8-bit is the initial target; other 6502 machines, Z80 systems and other CPUs may follow. Portable libraries should abstract graphics, sound, input, storage and interrupts while allowing machine-specific extensions.

FujiNet is an optional intelligent peripheral, providing access to data sets much larger than host RAM. SQLite-backed relational queries and Redis-like key/value operations are the intended starting points. The first substantial application is an Atari email client.

## Goals
- Write portable applications without sacrificing native execution.
- Keep memory usage predictable and transfer data in bounded chunks.
- Support modern editor-driven build and deployment workflows, initially VS Code and Altirra or physical Atari hardware.
- Keep platform and transport details out of ordinary application code.

## Non-goals for the first release
A host bytecode interpreter, a full PostgreSQL/MariaDB server on FujiNet, complete Redis compatibility, universal hardware support, and a production-grade email client before the basic toolchain works.

## Success
A native Atari program built from Fuji source retrieves persistent data from FujiNet, displays it with bounded memory use, and can be rebuilt and run reproducibly. A later second platform validates portability.
