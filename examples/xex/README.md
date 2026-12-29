# Atari example executables

For SQL Manager disable BASIC and boot [FujiConsole.atr](../atari/console.md#boot-sql-manager-from-disk) from D1, or boot console.xex directly. Generate the disk in `../fujinet-firmware/build/fuji-demo/` from the fujinet-qhandler root with a local licensed DOS 2.5 template. The image stays out of Git.

[QHANDLER](../../qhandler/README.md) and its [handler executable](../../qhandler/QDEV.COM) live in the product directory.

| Executable | Purpose | Source and setup |
|---|---|---|
| [block.xex](block.xex) | Read a typed row through Q:, verify the EOF byte count, then stream and read back three bytes without SAVE. Requires installed Q and a fresh IOCB 1. | [6502 source](../../tests/q-cio-m1/block.s) · [Build and boot](../../qhandler/compatibility.md#reproduce-the-client-checks) |
| [demo.xex](demo.xex) | Displays `Hello from FujiNet` after reading the SQLite fixture over SIO device $79. Requires the demo-enabled FujiNet-PC service. | [6502 source](../atari/demo.s) · [Setup and test instructions](../atari/README.md) |
| [console.xex](console.xex) | Amber 40-column SQLite prompt with fixed records, keyboard history and 1-based result cursors. Requires a console-enabled FujiNet-PC. | [Console](../atari/console.c) · [Editor](../atari/editor.c) · [SIO client](../atari/client.c) · [User guide](../../docs/sql-manager.md) · [Build](../atari/console.md) |

After rebuilding and testing the demo in the firmware checkout's `build/fuji-demo` directory, refresh the reference copy from that directory with the following commands.

```sh
cp demo.xex ../../../fujinet-qhandler/examples/xex/demo.xex
cmp demo.xex ../../../fujinet-qhandler/examples/xex/demo.xex
```
