# Runtime and platform libraries

## Direction
Expose portable APIs for text/display, graphics, sound, keyboard/controller input, storage, timing and interrupts. Provide target-specific modules for features such as Atari ANTIC and player/missile graphics. Avoid forcing every platform into the lowest common denominator.

## Proposed structure
- Core: fixed-width values, strings, memory and error handling.
- Platform: display, input, audio, timing, files and capabilities.
- Transport: Atari SIO/N: initially; future IEC, SmartPort or other adapters.
- Services: database, key/value, event and network APIs independent of transport.

FujiNet is optional unless the application declares a required service. Missing capabilities should produce clear build-time diagnostics where known, or explicit runtime errors otherwise.

## Resource model
Prefer static allocation and bounded buffers where practical. Streaming cursors and large-value readers must have explicit lifetime and cleanup rules. Do not silently materialize unbounded remote results. Report code/static data and estimated stack/heap budgets, distinguishing estimates from measured usage.

## Events
An interrupt handler should set a flag, not execute SQL or complex SIO calls. Dispatch application callbacks in normal program context. Investigate Atari PROCEED support; use lightweight status polling as fallback. Hardware support is unverified.

## Open questions
ABI, memory ownership, character conversion, bank switching, graphics coordinate model, capability discovery and portable error representation.
