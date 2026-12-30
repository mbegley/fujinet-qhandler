# Native administration contention

This opt-in Linux PC test exercises the installed QDEV.COM through ROM CIOV.
Run in a disposable directory beside the existing test environment. See
[validation](../../docs/q-m10b-2a-validation.md) for builds and commands.

The ROM harness intercepts SIOV. Its 2 ms inter-command gap is the existing
loopback convention. Timing differs from an Atari OS handling the serial bus.
The fixture returns each failure to the handler without a Python retry loop.

- `normal` discards a single successful response at selected transfer boundaries.
- `poll` issues metadata reads while CIO runs.
- `gate` holds the worker inside real administration changes. Additional T,
  U or K selects the two-refusal mutation test. Only these modes preload
  the test shim into the child. Never preload it into a live process.
- `stress` and `transactions` run the shipping executable without the shim.
  They assert successful completion to expose contention. They can fail
  at OPEN or BEGIN. Preserve the trace and inspect the post-stop value.

The release dispatch in rom_test supplies the existing ROM call helper.
No release test, canonical binary or frozen comparison is replaced.
