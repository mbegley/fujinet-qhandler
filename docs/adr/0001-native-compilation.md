# ADR 0001: Native compilation

Status: Accepted design direction

## Context
Retro hosts have limited CPU cycles and RAM. Fuji is intended to support multiple CPU families.

## Decision
Compile Fuji programs to native target machine code (6502 initially, potentially Z80 and others). Do not require a host bytecode interpreter.

## Consequences
A backend/toolchain is needed per CPU family; platform ABI and executable formats differ. A shared IR is proposed, not mandated. Evaluate existing compiler toolchains before building a custom backend. Native execution preserves scarce host resources but does not guarantee optimal code.
