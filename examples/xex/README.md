# Atari executables

| Executable | Purpose | Source and setup |
|---|---|---|
| [demo.xex](demo.xex) | Displays `Hello from FujiNet` after reading the SQLite fixture over SIO device $79. Requires the demo-enabled FujiNet-PC service. | [6502 source](../atari/demo.s) · [Setup and test instructions](../atari/README.md) |
| [console.xex](console.xex) | Interactive SQLite prompt with fixed records, keyboard history and 1-based result cursors. Requires a console-enabled FujiNet-PC. | [Console](../atari/console.c) · [Editor](../atari/editor.c) · [SIO client](../atari/client.c) · [User guide](../../docs/sql-manager.md) · [Build](../atari/console.md) |
| [QHANDLER.XEX](QHANDLER.XEX) | Resident Q: v1.14 for Altirra BASIC and Atari BASIC Rev C on DOS 2.5. Read-only by default, optional disposable SQL writes and transactions. Supports local edits, revert and guarded close. Includes SAVE, SAVE_ALL, parameterized RELOAD, SQL history and typed BIND. Includes [streamed edits](../atari/q/README.md#stream-a-field) and [raw field reads](../atari/q/README.md#read-raw-fields). Requires the M5c PC service. | [Source, installation and test](../atari/q/README.md) · [Bind](../atari/q/README.md#bind-sql-parameters) · [Reload](../atari/q/reload.bas) · [Save](../atari/q/README.md#save-edits) · [Joined save](../atari/q/joinsave.bas) · [Edit](../atari/q/edit.bas) · [Guard](../atari/q/guard.bas) · [Managed databases and discovery](../atari/q/README.md#managed-databases-and-discovery) · [Diagnostics](../atari/q/README.md#handle-sql-errors) · [Writes](../atari/q/write.bas) · [Rollback](../atari/q/rollback.bas) · [Metadata](../atari/q/metadata.bas) · [Configuration](../atari/q/config.bas) · [Field join](../atari/q/fields.bas) · [Selectors](../atari/q/project.bas) · [Navigation](../atari/q/navigation.bas) |

After rebuilding and testing the demo in the firmware checkout's `build/fuji-demo` directory, refresh the reference copy from that directory with the following commands.

```sh
cp demo.xex ../../../fuji/examples/xex/demo.xex
cmp demo.xex ../../../fuji/examples/xex/demo.xex
```
