# Read SQLite from Atari BASIC with Q:

QHANDLER v1.3 runs on Atari FujiNet-PC. Each free IOCB can open its own read-only SQLite connection. A single SELECT creates an immutable snapshot. Read whole CSV rows in sequence or choose a record by position. Writes, field mode and catalog access are later work. SQL Manager and the original demo still use direct SIO.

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
3. Look for `FUJI Q: HANDLER V1.3` and `Q: INSTALLED` before READY. It expects DOS 2.5 startup before BASIC with the staging area at $6000 free. Do not load it over a live program or another resident utility using that area. A cold boot reloads it. After a warm reset reopen Q to establish a fresh session.

If you already have the prepared FujiQ disk, mount **FujiQ-v1.3.atr** as writable D1 and cold-start with Shift+F5. Remount after updating the file to avoid a cached disk. Upgrade and restart the PC service first. Older v1.1 and v1.2 disks still work on the new service with their original features. The new disk requires navigation support.

|Startup message|Meaning|
|---|---|
|Q: INSTALLED|The server handshake passed and the handler registered.|
|Q: ALREADY INSTALLED|A compatible registration already exists.|
|ERROR: NO DATABASE SERVICE ON $79|The handshake failed. Check the PC service, console DB setting and NetSIO link.|
|ERROR: INCOMPATIBLE SERVICE ON $79|Check the PC build and navigation capability $08 and eight slots on wire 2.0.|
|ERROR: CHECK DOS, MEMORY OR Q: SLOT|Check DOS startup, available memory, a full handler table or a conflicting Q registration.|

The text runs only during installation. If the prepared disk includes DEMO.LST, type the following at a fresh READY prompt.

```basic
ENTER "D:DEMO.LST"
RUN
```

No POKEs to 856 or 857 are required. If you added the workaround to a saved program, delete line 15 if it contains only those POKEs.

![Stock Rev C after one SELECT and six reads](../../../docs/images/q-m2b-stock.png)

## Read a whole result with one SELECT

The v1.3 disk’s DEMO.LST is [brown.bas](brown.bas). With the supplied seed, the join returns six rows. Both copies of Lost Symbol are present. The final ORDER BY includes the book ID to break ties. OPEN flag 1 enables sequential reads. Only the final PRINT sends EOL and executes the SQL. Loop back to STATUS after each row.

```basic
10 DIM R$(255)
20 OPEN #1,12,1,"Q:BOOKS"
30 PRINT #1;"SELECT B.ID,TITLE,PRICE,FIRST_NAME,LAST_NAME ";
40 PRINT #1;"FROM BOOKS B ";
50 PRINT #1;"INNER JOIN AUTHORS A ";
60 PRINT #1;"ON B.AUTHOR = A.ID ";
70 PRINT #1;"WHERE A.LAST_NAME = 'BROWN' COLLATE NOCASE ";
80 PRINT #1;"ORDER BY B.TITLE,B.ID"
90 STATUS #1,S
100 IF INT(PEEK(747)/2)-2*INT(PEEK(747)/4)=1 THEN 140
110 INPUT #1;R$
120 PRINT "ROW=";R$
130 GOTO 90
140 NOTE #1,R,B
150 PRINT R+B*32768;" RECORDS"
160 CLOSE #1
```

STATUS puts flags in PEEK(747). Line 100 tests bit 1 for EOF. The final row is still selected at EOF, so NOTE gives the total here. An empty SELECT starts at EOF with index zero. NOTE reports a position in this particular result, independent of the book ID.

## Choose a record

Use OPEN flag 0 for explicit reads. After INPUT, make a selection before reading again. The same navigation commands also work in sequential mode. A successful selection restarts the row at byte zero, even after EOF. No command reruns SQL. Use another SELECT to see database changes.

|BASIC command|Effect|
|---|---|
| `XIO 64,#1,1,0,"Q:"` | First |
| `XIO 64,#1,2,0,"Q:"` | Last |
| `XIO 64,#1,3,0,"Q:"` | Next |
| `XIO 64,#1,4,0,"Q:"` | Previous |
| `XIO 64,#1,5,0,"Q:"` | Reread current |
| `XIO 64,#1,6,0,"Q:2"` | Select record 2 |
| `NOTE #1,R,B` | Inspect the index as R+32768*B |
| `POINT #1,R,B` | Select the index encoded by R and B |

Use variables for POINT. For example, given a requested record N, check the range before splitting it.

```basic
200 IF N<>INT(N) OR N<1 OR N>8388607 THEN GOTO 250
210 B=INT(N/32768)
220 R=N-B*32768
230 POINT #1,R,B
240 GOTO 260
250 PRINT "INVALID RECORD"
260 REM CONTINUE
```

Rev C rejects negative R and can truncate B=256 to zero. Decimal XIO accepts digits 1 through 16777215. Both methods require an existing record. The current snapshot limit is 4096 rows, sometimes fewer due to size limits. Invalid positions raise 171 and preserve the previous byte position. No wraparound.

At a fresh READY prompt, use ENTER and RUN as above with any of these files. Use NEW before loading a different listing.

|Disk file|Source and purpose|
|---|---|
|NAV.LST|[Explicit navigation](navigation.bas) including POINT, NOTE and absolute XIO|
|SEQ.LST|[Sequential INPUT](sequential.bas) over three titles|
|RECOVER.LST|[TRAP and recovery](recovery.bas) after a bad POINT, repeated EOF and CURRENT|
|CHANNELS.LST|[Independent channels](channels.bas) showing Q:BOOKS and Q:books|

![Altirra BASIC reading and repositioning](../../../docs/images/q-m2b-altirra.png)

## Channel and input details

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

Q1:books is equivalent. Use OPEN mode 12 so BASIC can send SQL and receive data. Flags 0 and 2 are explicit, 1 and 3 sequential. Bit 1 requests read-only access. All four are read-only here. Device units 0 and 2–9 are unavailable.

* The trailing BASIC semicolon on line 30 suppresses EOL. A SQL semicolon inside the string never submits on its own. PUT #1,155 explicitly submits buffered printable ASCII. Send one statement at a time, at most 4096 bytes. A statement rejected by SQLite leaves the old row and delivered byte position intact.
* GET reads bytes from the same position as INPUT. A row ends in ATASCII 155. Use GET for long rows beyond BASIC's input limit. In explicit mode a second read past the row raises 144. In sequential mode consuming EOL selects the next record or latches EOF on the last. Further reads at EOF give 136. On Rev C an overlong INPUT can raise 137 after CIO has drained the row. Use CURRENT in explicit mode or reposition to the saved index in sequential mode. A SELECT matching no rows returns 136 on every read until a successful replacement.
* STATUS #1,S fills DVSTAT. PEEK(746) is the last operation state, 2 success or 3 failed. PEEK(747) includes 2 for empty EOF, 4 for result present, 16 for safe close, 64 and 128 for consumed field and row at row end. Locations 748–749 give immediately buffered bytes, possibly zero before GET. STATUS does not fetch the next page.
* Error 130 can mean the handler was not installed. Check the build, server environment, device conflict and boot sequence. Error 132 means invalid mode or argument, 135 denied operation, 144 includes SQL failure, busy or row boundary, 146 unsupported feature, 170 missing or conflicting name, 171 invalid position. Use TRAP and PEEK(195) to handle failures. Rearm TRAP after each jump.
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
