# QHANDLER 1.18.1 compatibility and measurement notes

[Quick start](README.md) · [CIO reference](reference.md) · [Native source](../tests/q-cio-m1/block.s)

Use wire 3.0 profile 1 on both ends. Install the corrected PC service before cold booting the 1.18.1 disk. The original 1.18.0 service checks H successfully but rejects the new START. The two installers share signature $24 and preserve a registered copy. A cold boot sends H only. The first locally valid OPEN repeats H, establishes the session with T/U, then submits OPEN. Ordinary subsequent OPEN calls have no added exchange.

This candidate targets the optional Atari **FujiNet-PC** database service. Use a private NetSIO hub and licensed local DOS and ROM images. Boot the packaged disk on D1 with BASIC enabled. Keep MEM.SAV. Cold restart both sides after changing the service. On host cold reset the PC process may exit with code 75. Restart that instance with its original test settings before the handler handshake.

## Full emulator matrix

Altirra x64 4.40, NTSC, portable profiles, separate localhost hub, DOS 2.5 single density. Numbers are bytes. MEMLO is PEEK(743)+256*PEEK(744). For the baseline we hid AUTORUN by changing only its directory name on a copy. FRE was measured at a fresh prompt. Each profile used the same 26-page allocation. The BASIC and native test disks below use the same resident binary as the user disk.

|Profile and ROMs|KiB|MEMLO before → after|FRE(0) before → after|Result and extent|
|---|---:|---|---|---|
|800XL, XL OS Rev 2, BASIC Rev C|64|7276 → 14080|32418 → 25614|Passed. AUTORUN, HELLO, two-channel writable BASIC fixture and native test.|
|800, Altirra 400/800 OS (lle), Rev C cartridge|48|7276 → 14080|32418 → 25614|Passed. AUTORUN, HELLO, writable BASIC fixture and native test.|
|Expanded 400 representative, shared 400/800 hardware mode, lle, Rev C cartridge|40|7276 → 14080|32418 → 25614|Passed HELLO on the standard disk. Altirra labels this mode 800. No distinct 400 keyboard test.|
|XL, Altirra OS and Altirra BASIC 1.59|64|7276 → 14080|32418 → 25614|Passed HELLO on the standard disk. Earlier SYSTEM test reported handler 1.17.1, LIST support 1 and default 4096 rows.|
|400 or 600XL unexpanded|16|—|—|Unsupported by this image. RAM ends at $3FFF. Do not try to load the $6000 staging segment.|
|Stock 400/800 OS B, other stock BASIC revisions, separate XE, DOS 2.0S, SpartaDOS X, Turbo-BASIC XL|—|—|—|Untested. No additional licensed images identified in the test assets. A distinct XE profile was outside this representative matrix.|

For the 48 KiB profile with a raw 8 KiB Rev C cartridge image, use `/hardware 800 /kernel lle /memsize 48k /nobasic /cartmapper 1 /cart ATARIBAS.ROM`. Put the mapper option before the cartridge. Without it, Altirra 4.40 opened **Select Cartridge Mapper** and kept the initial XL/64K title while waiting. Check for this dialog before diagnosing a blank screen as a boot failure.

The table uses standalone PRINT FRE(0) measurements. Combining the MEMLO calculation and FRE in one immediate command can reduce the reported free memory. Use the same command on both sides of a comparison.

On the earlier 29-page build, the XL roundtrip was DOS then B, back to BASIC with MEMLO 14848, then HELLO. E: displayed the editor, GRAPHICS 0 exercised the screen, D: loaded listings and P: wrote Q TEST plus EOL to the isolated printer file. Raw N1 TCP and D1 sector traffic passed separately. Real CIO N: coexistence remains untested. Only NDEV source was identified, without a ready handler or MADS toolchain.

**Install during DOS startup.** Loading QHANDLER.XEX with L from a running DUP menu is outside the supported path. Historical trials reached START but did not establish a durable BASIC installation. Do not run it over an application or assume that a generic XEX launcher has initialized DOS. With the PC database disabled, AUTORUN reported Q SERVICE UNAVAILABLE and returned to READY with MEMLO 7276. The ROM harness checked a full handler table, occupied Q, low memory, incompatible service, repeat load, signature mismatch, editor preservation and simulated DOSINI chaining. XL OS WARMSV followed by HELLO produced a fresh H/T/U and the expected row. After reset reopen your files, never reuse an old transaction or cursor.

For SQL Manager use the separate [console disk or direct client](../examples/atari/console.md#boot-sql-manager-from-disk) with BASIC disabled. The tested disk opened the read-only books prompt and SELECT 42 returned 42. Its interactive loop has no shell exit command. End the test session by closing the isolated emulator. The paging q command only stops output.

## Reproduce the client checks

Use Python 3, py65 1.2.0, ca65 and ld65 from Ubuntu cc65 2.19-1. Set CC65_HOME to the cc65 share directory. From the fujinet-qhandler checkout set OUT to a fresh directory, DOS to your single-density DOS 2.5 template, BASIC to Rev C and OS to XL OS Rev 2. Use [the build steps](README.md#build-and-reproduce) to put demo.db and demo.xex beside the test handler in a directory with ../dist/fujinet available. Keep ATRs, ROMs and DOS files outside source control.

```sh
python3 qhandler/build.py "$OUT"
cmp "$OUT/QHANDLER.XEX" qhandler/QHANDLER.XEX
python3 qhandler/package.py "$DOS" "$OUT/q.atr"
ca65 tests/q-cio-m1/block.s -o "$OUT/block.o"
ld65 -S 0x4000 -C "$CC65_HOME/cfg/atari-asm-xex.cfg" "$OUT/block.o" -o "$OUT/block.xex"
cmp "$OUT/block.xex" examples/xex/block.xex
python3 tests/q-cio-m1/release_disk.py "$DOS" "$OUT/release.atr"
python3 tests/q-cio-m1/release_disk.py "$DOS" "$OUT/block.atr" --native
TEST="$PWD/tests/q-cio-m1/rom_test.py"
(cd "$OUT" && python3 "$TEST" "$BASIC" "$OS" --release)
```

* **q.atr** is the regular disk. Use NEW, ENTER "D:HELLO.LST", RUN. The expected result is in the [guide](README.md#first-query).
* **release.atr** is a separate test disk with [RELEASE.LST](../tests/q-cio-m1/release.bas). Use only the [disposable writer setup](README.md#try-direct-sql-writes-on-disposable-data) with fresh books for each run. Type NEW, ENTER "D:RELEASE.LST", RUN. Expect NAV 1 2 1, ROWS 100, TRAP 144, SAVED 12.5, STATE 2 or 4, DONE 42. The program intentionally queries a missing column, saves 12.50, rolls back a further increment and checks another IOCB. After shutdown verify `SELECT price FROM books WHERE id=1` independently. Recreate the fixture before repeating.
* **block.atr** invokes the installer via INITAD, then loads [block.xex](../examples/xex/block.xex) at $4000. Keep IOCB 1 free. The standalone client requires Q already resident below $4000. It requests 11 bytes from a ten-byte typed row, verifies status 136, count 10 and every byte, then streams FF 9B 00 into a local BLOB, finishes and checks RAW bytes. No SAVE. Both primary profiles printed BLOCK OK 136/10 RAW 3.

## Resource envelope

The compact 1.18.1 XEX (SHA-256 `4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98`) is 9282 bytes including segment headers and RUNAD. The one-time 9270-byte segment uses $6000–$8435 inclusive. Keep it clear of applications, cartridges and display memory. The loader relocates 1009 high bytes, checks DOSINI, memory and HATABS, and preserves IOCB 0. Reserve a free HATABS slot and a page-aligned destination whose exclusive end is below $6000. DOS 2.5 MEMLO $1C6C rounds to $1D00 (+148). Code and vectors 5734 plus data 913 use 6647 bytes, leaving 9 bytes free out of 6656. The resident range ends at $36FF, costing 6804 including alignment. Eight slots with [61 dedicated bytes each](../docs/q-cio-state.md) share one 256-byte frame. No extra private zero-page allocation. The handler uses the OS CIO working area $20–$2F, BREAK, RTCLOK and PAL status, and saves the SIO DCB. Keep OS vectors and the DOSINI chain intact.

The build guard allows up to 29 pages. The actual reservation rounds the linked length up to a whole page. At 26 pages the last accepted aligned base is $4500. The loader checks space before checking for a duplicate. At the upper limit a repeat can therefore report a memory error while leaving the installed handler intact.

The Rev C/XL OS probe executes CIOV on py65 and intercepts SIOV. Below are sample SIO data bytes in both directions, excluding command framing and checksums. Times sum intercepted calls including the test bridge's 2 ms gap, excluding most interpreter work. T submits, U polls, K confirms or requests cancellation and Y fetches a page. Poll counts vary.

|Action|Calls|Bytes|ms|
|---|---|---:|---:|
|Install|H|32|3.06|
|Two read-only opens including first login|HTUTUTU|342|23.29|
|PUT for a 301-byte rendered result|TUTU|501|13.26|
|GET first 17|Y|256|2.78|
|Peer SELECT and INPUT|TUY|360|9.43|
|GET remaining 284 after eviction|YY|512|5.79|
|Two closes|TUTU|192|13.28|
|Native client, excluding install|31|1962|118.13|
|HELLO on writable fixture|12|826|40.54|
|Release program, excluding install|70|4853|241.56|

The block client reached its report in 22960 emulated steps, 77053 simulated cycles, stack delta 20 excluding SIOV. Installer delta 10. Full Altirra runs logged 32 commands including installation for BLOCK and 66 for writable BASIC on each principal profile. An earlier async lock test submitted in 6.19 ms and observed both busy by 19.71 ms. These are PC observations, not physical timing.

PC Debug builds used FUJINET_TARGET=ATARI with FN_ENABLE_DATABASE ON or OFF. Executables measured 38217008 and 31295416 bytes respectively, including debug data. SQLite 3.55.0 uses thread safety, column metadata, no load extensions, DQS off, memory temporary store and a default 128 KiB cache setting. The serialized worker checks query progress every 100 VM operations with a 20000-check or two-second budget and a 100 ms SQLite busy timeout. These checks are cooperative. The separate snapshot spool uses files.

A 32768-row materialization took about 55 ms. Two snapshots charged 1626578 bytes. The four observed anonymous files were 196608, 262144, 262144 and 557056 bytes and disappeared on close. In the three-row test, 18- and 24-byte files each allocated 4096 on disk. Process VmHWM was 12172 KiB for the wide run and 11976 KiB for the cancel run. Admission charge excludes SQLite heap, journals and transient buffers.

The configured ESP32 build excludes the Q service. No ESP32 runtime or physical SIO claim. Hardware validation still needs a port, flash partition and stack measurements, internal RAM versus PSRAM, SD/VFS locking and temp files, startup and shutdown, real BREAK and reset timing, recovery and power-loss trials on disposable media.
