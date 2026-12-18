# Atari executables

| Executable | Purpose | Source and setup |
|---|---|---|
| [demo.xex](demo.xex) | Displays `Hello from FujiNet` after reading the SQLite fixture over SIO device $79. Requires the demo-enabled FujiNet-PC service. | [6502 source](../atari/demo.s) · [Setup and test instructions](../atari/README.md) |

After rebuilding and testing the demo in the firmware checkout's `build/fuji-demo` directory, refresh the reference copy from that directory with the following commands.

```sh
cp demo.xex ../../../fuji/examples/xex/demo.xex
cmp demo.xex ../../../fuji/examples/xex/demo.xex
```
