# ADR 0002: Platform abstraction

Status: Accepted design direction

## Context
Retrocomputers differ substantially in display, sound, input, storage and interrupt hardware.

## Decision
Aim for cross-platform source portability through libraries that abstract hardware details. Atari is the first target. Retain access to platform-specific features through dedicated libraries.

## Consequences
Define portable semantics and capabilities without assuming identical hardware. Isolate platform-specific runtime code. Validate with a second target. Exact API, capability model and fallback behavior remain proposals.
