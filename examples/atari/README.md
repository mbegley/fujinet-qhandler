# Atari database demonstration

For SQL Manager disable BASIC and boot [FujiConsole.atr](console.md#boot-sql-manager-from-disk) from D1, or boot console.xex directly. Generate the disk in `../fujinet-firmware/build/fuji-demo/` from the fujinet-qhandler root with a local licensed DOS 2.5 template. The image stays out of Git.

For BASIC with QHANDLER v1.16, see [all Q listings](q/README.md), [typed rows](q/binary.bas), the [Q build and test commands](../../qhandler/README.md#build-and-reproduce), [streamed edits](../../qhandler/README.md#stream-a-field), [raw reads](../../qhandler/README.md#read-raw-fields), [parameter binding](../../qhandler/README.md#bind-sql-parameters), [read-only reload](q/reload.bas) and [disposable save examples](../../qhandler/README.md#save-edits). These require the M5d1 PC service.

For the interactive console, see the [SQL Manager user guide](../../docs/sql-manager.md) and [setup instructions](console.md). This page covers the original Hello demo.

This 6502 XEX reads one known row through OS SIOV at $E459 and writes the returned text directly to a standard 40-column Atari screen. Use a trusted single-master session. On success it displays `Hello from FujiNet` and waits for reset. The example intentionally checks the exact fixture, including its 18-byte text length, before displaying the received bytes.

## Build and test

From the firmware checkout, preserve any custom build/dist/fnconfig.ini outside dist before running `./build.sh -p ATARI -g -- -DFN_ENABLE_DATABASE=ON`. The following assumes sibling checkouts, cc65, sqlite3 and Python with py65 1.2.0. Use a fresh demo directory. The SQL creates a new fixture and fails if the table already exists.

```sh
mkdir -p build/fuji-demo
cd build/fuji-demo
example=../../../fujinet-qhandler/examples/atari
ca65 "$example/demo.s" -o demo.o
ld65 -C atari-asm-xex.cfg demo.o -o demo.xex
sqlite3 -bail demo.db < "$example/demo.sql"
python3 "$example/loopback.py"
```

The harness launches two temporary PC processes in succession with a loopback hub. It checks a D1 boot-sector read, N1 TCP exchange, disabled device, damaged frames and retry of a lost READ reply. py65 executes the XEX. A DCB bridge replaces the OS at SIOV. This does not test actual OS timing, emulator configuration or physical SIO.

## Altirra

Keep the Windows NetSIO hub running with only one FujiNet-PC connected. In WSL use the current Windows gateway and hub UDP port in the private [BOIP] config. From build/dist run the following with the demo file and a private copy of your working configuration in build/fuji-demo.

```sh
FUJINET_DEMO_DB="$(realpath ../fuji-demo/demo.db)" ./run-fujinet -c "$(realpath ../fuji-demo/live.ini)"
```

Use `wslpath -w ../fuji-demo/demo.xex` to obtain the Windows filename. Boot that XEX in Altirra. Verify the display and the $79 frames in the launcher log. SIO ERROR means the DCB failed twice. DATABASE ERROR is an asynchronous service error. POLL TIMEOUT means the requested state never arrived. INVALID RESULT means the status or data did not match the fixture. Reset and relaunch to start a fresh session. Omit FUJINET_DEMO_DB when restarting for ordinary use.
