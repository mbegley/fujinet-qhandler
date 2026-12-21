# Atari executables

| Executable | Purpose | Source and setup |
|---|---|---|
| [demo.xex](demo.xex) | Displays `Hello from FujiNet` after reading the SQLite fixture over SIO device $79. Requires the demo-enabled FujiNet-PC service. | [6502 source](../atari/demo.s) · [Setup and test instructions](../atari/README.md) |
| [console.xex](console.xex) | Interactive SQLite prompt with fixed records, keyboard history and 1-based result cursors. Requires a console-enabled FujiNet-PC. | [Console](../atari/console.c) · [Editor](../atari/editor.c) · [SIO client](../atari/client.c) · [User guide](../../docs/sql-manager.md) · [Build](../atari/console.md) |
| [QHANDLER.XEX](QHANDLER.XEX) | Resident Q: v1.3 for Altirra BASIC and Atari BASIC Rev C on DOS 2.5. Sequential and explicit read-only records. Requires navigation support. | [Source, installation and test](../atari/q/README.md) · [Sequential join](../atari/q/brown.bas) · [Navigation](../atari/q/navigation.bas) |

After rebuilding and testing the demo in the firmware checkout's `build/fuji-demo` directory, refresh the reference copy from that directory with the following commands.

```sh
cp demo.xex ../../../fuji/examples/xex/demo.xex
cmp demo.xex ../../../fuji/examples/xex/demo.xex
```
