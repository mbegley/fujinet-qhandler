# Read SQLite from Atari BASIC with Q:

QHANDLER v1.2 runs on Atari FujiNet-PC. Each free IOCB can open its own read-only SQLite connection. A SELECT exposes the first row as one CSV record. To get another row, issue a different SELECT. Navigation, writes, field mode and catalog access are later work. SQL Manager and the original demo still use direct SIO.

## Set up FujiNet-PC

Use a private NetSIO setup and a disposable copy of the sample. The service has no authentication. Anyone on that bus can read the configured database. Back up your local configuration before rebuilding. Use sibling checkouts and run from the firmware directory in a fresh build workspace.

```sh
./build.sh -p ATARI -g -- -DFN_ENABLE_DATABASE=ON
mkdir -p build/q-test
sqlite3 -bail build/q-test/books-demo.db < ../fuji/examples/atari/books.sql
export FUJINET_CONSOLE_DB="$(realpath build/q-test/books-demo.db)"
unset FUJINET_CONSOLE_WRITES FUJINET_CONSOLE_ROOT FUJINET_QUERY_ARCHIVE_DB
cd build/dist
./run-fujinet -c /absolute/path/to/your-test.ini
```

Substitute your working NetSIO test configuration. Use a single FujiNet-PC on that hub. If the configured books file already exists, skip seeding it. Restart FujiNet-PC with that environment before booting the Atari. Enabling disposable SQL Manager writes will not give Q write access. No ESP32 image is provided.

To expose a second file, set `export FUJINET_QUERY_ARCHIVE_DB="/absolute/path/ArchiveMixed.DB"` before starting FujiNet-PC. Keep FUJINET_CONSOLE_DB set. Use an existing file that everyone on this bus may read. Open it as Q:ARCHIVE. Neither name accepts paths or creates files. A conflicting managed name blocks OPEN with error 170.

## Boot the handler

1. Use an expendable, writable Atari DOS 2.5 disk image with DOS.SYS and DUP.SYS. Keep the original disk intact. In DOS, use [option N to create MEM.SAV](https://www.atarimania.com/8bit/files/Atari_DOS_2.5%20_1050_Disk_Drive_Owners_Manual.pdf#page=65) on D1 before installing. Leave space for DOS to save memory. Without MEM.SAV, entering DOS can overwrite Q and leave an invalid handler registered.
2. On this test disk, copy [QHANDLER.XEX](../../xex/QHANDLER.XEX) as AUTORUN.SYS. Use a disk without another AUTORUN. Boot it as D1 with BASIC enabled and the NetSIO device connected. We used Altirra 4.40, 64 KiB XL, Atari XL OS Rev 2 and BASIC Rev C, local D1 and a separate NetSIO hub. Avoid competing D1 boot devices.
3. Look for `FUJI Q: HANDLER V1.2` and `Q: INSTALLED` before READY. It expects DOS 2.5 startup before BASIC with the staging area at $6000 free. Do not load it over a live program or another resident utility using that area. A cold boot reloads it. After a warm reset reopen Q to establish a fresh session.

If you already have the prepared FujiQ disk, mount **FujiQ-v1.2.atr** as writable D1 and cold-start with Shift+F5. Remount after updating the file to avoid a cached disk. Upgrade and restart the PC service first. The older v1.1 disk still works on the new service. The new disk requires multi-channel support.

|Startup message|Meaning|
|---|---|
|Q: INSTALLED|The server handshake passed and the handler registered.|
|Q: ALREADY INSTALLED|A compatible registration already exists.|
|ERROR: NO DATABASE SERVICE ON $79|The handshake failed. Check the PC service, console DB setting and NetSIO link.|
|ERROR: INCOMPATIBLE SERVICE ON $79|Check the PC build and support for eight slots on wire 2.0.|
|ERROR: CHECK DOS, MEMORY OR Q: SLOT|Check DOS startup, available memory, a full handler table or a conflicting Q registration.|

The text runs only during installation. If the prepared disk includes DEMO.LST, type the following at a fresh READY prompt.

```basic
ENTER "D:DEMO.LST"
RUN
```

No POKEs to 856 or 857 are required. If you added the workaround to a saved program, delete line 15 if it contains only those POKEs.

![Altirra BASIC running the demo with both length bytes zero](../../../docs/images/q-m2a-altirra.png)

## Try it

The v1.2 disk’s DEMO.LST is [channels.bas](channels.bas). It opens Q twice, requests two different books, then reads each answer independently. Expect `"Da Vinci Code,The"` followed by `Harry Potter and the Philosopher's Stone`. Q:BOOKS, Q:Books and Q:books all work. Case in SQL strings is preserved.

Use separate free IOCBs such as #1 and #2. Keep #0 for the editor and leave channels in use by DOS or other devices alone. Each channel retains its own result, even after another one closes. Switching can upload an unfinished line without executing it. Finish that line with EOL on the original IOCB or abandon it there. Switching during GET can require a new page transfer when you resume. Read in blocks to reduce SIO traffic.

For the original one-channel example, enter [demo.bas](demo.bas) and type RUN.

```basic
10 DIM R$(255)
20 OPEN #1,12,0,"Q:books"
30 PRINT #1;"SELECT ID,TITLE,PRICE ";
40 PRINT #1;"FROM BOOKS WHERE ID=1"
50 STATUS #1,S
60 INPUT #1;R$
70 PRINT "ROW=";R$
80 CLOSE #1
RUN
```

Expected output is `ROW=1,"Da Vinci Code,The",7.99`. The quotes protect a comma in the title. INPUT reads the whole CSV row into one string.

![Two channels on stock BASIC after DOS and warm reset](../../../docs/images/q-m2a-stock.png)

Q1:books is equivalent. Use OPEN mode 12 so BASIC can send SQL and receive data. Flags 0 and 2 select the same read-only behavior. Device units 0 and 2–9 are unavailable.

* The trailing BASIC semicolon on line 30 suppresses EOL. A SQL semicolon inside the string never submits on its own. PUT #1,155 explicitly submits buffered printable ASCII. Send one statement at a time, at most 4096 bytes. A statement rejected by SQLite leaves the old row and delivered byte position intact.
* GET reads bytes from the same position as INPUT. A row ends in ATASCII 155. Use GET for long rows beyond BASIC's input limit. A second read past the explicit row raises 144. A SELECT matching no rows returns 136 on every read until a successful replacement.
* STATUS #1,S fills DVSTAT. PEEK(746) is the last operation state, 2 success or 3 failed. PEEK(747) includes 2 for empty EOF, 4 for result present, 16 for safe close, 64 and 128 for consumed field and row at row end. Locations 748–749 give immediately buffered bytes, possibly zero before GET. STATUS does not fetch the next page.
* Error 130 can mean the handler was not installed. Check the build, server environment, device conflict and boot sequence. Error 132 means invalid mode or argument, 135 denied operation, 144 includes SQL failure, busy or row boundary, 146 unsupported feature, 170 missing or conflicting name. Use TRAP and PEEK(195) to handle failures. Rearm TRAP after each jump.
* To discard an unfinished or poisoned SQL line use `XIO 72,#1,2,0,"Q:"`. After idle expiry, trap a possible CLOSE error and reopen just that IOCB. If a transfer fails while switching, check the original IOCB before continuing. After a server restart or unresolved transport failure, reset the Atari with the server online. A new session discards all Q channels. CLOSE never saves. Server inactivity defaults to 60 minutes, or five minutes for a partly uploaded statement. Short unsent input is local.

## Build and reproduce

With Python 3, ca65 and ld65 on PATH, from the firmware directory after the enabled build, use a fresh build directory. The generator creates the XEX, map labels and matching assembly and C constants. Reserved names in the constants are not a feature list.

```sh
python3 ../fuji/examples/atari/q/build.py build/q-check
cd build/q-check
cmp QHANDLER.XEX ../../../fuji/examples/xex/QHANDLER.XEX
ex=../../../fuji/examples/atari
ca65 "$ex/demo.s" -o demo.o
ld65 -C "$CC65_HOME/cfg/atari-asm-xex.cfg" demo.o -o demo.xex
sqlite3 -bail demo.db < "$ex/demo.sql"
python3 ../../../fuji/tests/q-cio-m1/rom_test.py /path/to/ATARIBAS.ROM /path/to/ATARIXL.ROM
```

Set CC65_HOME to the cc65 share directory. The test requires py65 1.2.0 and your own Rev C and XL OS Rev 2 images. It starts a temporary loopback server and checks actual OS CIO and the assembled installer. ROMs and DOS disks are not distributed. [Wire contract and measurements](../../../docs/q-cio-m1.md).

The [FujiNet N handler](https://github.com/FujiNetWIFI/fujinet-nhandler) was reviewed for DOSINI chaining, registration and memory relocation. This is independently written ca65 code with page relocations derived from two linker outputs. It does not replace N or hook PROCEED.
