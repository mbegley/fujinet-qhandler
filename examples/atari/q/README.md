# Read SQLite from Atari BASIC with Q:

QHANDLER v1.4.1 runs on Atari FujiNet-PC. Each free IOCB can open its own read-only SQLite connection. A single SELECT creates an immutable snapshot. Read whole CSV rows or individual fields and choose a record by position. Writes and catalog access are later work. SQL Manager and the original demo still use direct SIO.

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
3. Look for `FUJI Q: HANDLER V1.4.1` and `Q: INSTALLED` before READY. It expects DOS 2.5 startup before BASIC with the staging area at $6000 free. Do not load it over a live program or another resident utility using that area. A cold boot reloads it. After a warm reset reopen Q to establish a fresh session.

If you already have the prepared FujiQ disk, mount **FujiQ-v1.4.1.atr** as writable D1 and cold-start with Shift+F5. Remount after updating the file to avoid a cached disk. Upgrade and restart the PC service first. Older v1.1–v1.3 disks still work on the new service with their original features. The new disk requires field and selector support.

|Startup message|Meaning|
|---|---|
|Q: INSTALLED|The server handshake passed and the handler registered.|
|Q: ALREADY INSTALLED|A compatible registration already exists.|
|ERROR: NO DATABASE SERVICE ON $79|The handshake failed. Check the PC service, console DB setting and NetSIO link.|
|ERROR: INCOMPATIBLE SERVICE ON $79|Check the PC build and capabilities $7F and eight slots on wire 2.0.|
|ERROR: CHECK DOS, MEMORY OR Q: SLOT|Check DOS startup, available memory, a full handler table or a conflicting Q registration.|

The text runs only during installation. If the prepared disk includes DEMO.LST, type the following at a fresh READY prompt.

```basic
ENTER "D:DEMO.LST"
RUN
```

No POKEs to 856 or 857 are required. If you added the workaround to a saved program, delete line 15 if it contains only those POKEs.

![Stock Rev C after one five-field SELECT and six reads](../../../docs/images/q-m2c-stock.png)

## Read fields into BASIC variables

The v1.4.1 disk’s DEMO.LST is [fields.bas](fields.bas). With the sample data the join prints six rows, including both copies of Lost Symbol. SQL runs once. Use **33** for sequential field reads. Each INPUT on line 110 asks for five values. Commas and quotes in titles stay in the string.

```basic
10 DIM T$(150),F$(40),L$(40)
20 OPEN #1,12,33,"Q:BOOKS"
30 PRINT #1;"SELECT B.ID,TITLE,PRICE,FIRST_NAME,LAST_NAME ";
40 PRINT #1;"FROM BOOKS B ";
50 PRINT #1;"INNER JOIN AUTHORS A ";
60 PRINT #1;"ON B.AUTHOR = A.ID ";
70 PRINT #1;"WHERE A.LAST_NAME = 'BROWN' COLLATE NOCASE ";
80 PRINT #1;"ORDER BY B.TITLE,B.ID"
90 STATUS #1,S
100 IF INT(PEEK(747)/2)-2*INT(PEEK(747)/4)=1 THEN 140
110 INPUT #1;I,T$,P,F$,L$
120 PRINT I;" ";T$;" ";P;" ";F$;" ";L$
130 GOTO 90
140 NOTE #1,R,B
150 PRINT R+B*32768;" RECORDS"
160 CLOSE #1
```

|OPEN flags|Read an entire CSV row into one string|Read one value per destination|
|---|---|---|
|Explicit navigation|0 or 2|32 or 34|
|Sequential navigation|1 or 3|33 or 35|

All modes use OPEN mode 12 and read-only connections. Add 32 for fields, 1 for sequential advance and 2 to explicitly request read-only access. Change formats by closing and reopening. STATUS puts flags in PEEK(747). Line 100 tests bit 1 for EOF. At EOF the last record remains selected, so NOTE gives the total here. Empty results start at EOF with index zero.

Each field ends with ATASCII 155. GET and INPUT share the position. After GET takes the last payload byte, INPUT can still consume the EOL and return an empty string. A short variable list leaves the remaining fields for the next INPUT. Extra destinations in explicit mode encounter 144 after the last field. Earlier assignments remain. In sequential mode they can consume fields from another row. BASIC supplies the destination types. Q cannot see how many variables you requested.

- Read SQL NULL as the two characters `\N` in a string. A literal backslash followed by N arrives as `\\N`. Empty text gives just EOL, empty BLOB gives `\B`, and other BLOBs add uppercase hex. A numeric INPUT of NULL raised BASIC error 8. Use COALESCE only if the replacement makes sense for that data.
- Text preserves printable ASCII, including literal quotes and commas. Backslash doubles. LF, CR and TAB become `\n`, `\r` and `\t`. Other bytes including UTF-8 high bytes become `\xHH`. Numeric-looking text has no type marker. For exact integers or decimal representations use strings. BASIC numeric conversion has limited precision and range.
- Rev C stored abc from abcdef with DIM 3. It printed 9007199254740993 as 9.00719925E+15 after numeric INPUT and kept every digit after string INPUT. Overlong CIO records can give 137 even with DIM 255. On Rev C a 300-character field raised 137 and drained just that field. NOTE still returned 1 and the next INPUT returned TAIL. Use GET for long values.
- A successful SELECT resets the visible columns to the full result. A failed SELECT leaves the previous selection and read position intact.

## Choose columns

```basic
10 DIM T$(100),R$(255)
20 OPEN #1,12,0,"Q:BOOKS"
30 PRINT #1;"SELECT TITLE,PRICE FROM BOOKS ORDER BY ID"
40 XIO 67,#1,0,0,"Q:title,Price"
50 INPUT #1;T$,P
60 PRINT T$;" ";P
70 INPUT #1;R$:PRINT R$
80 CLOSE #1
```

Line 50 reads two temporary fields. Line 70 reads the original CSV row from the beginning. If you had already taken ten bytes with GET, line 70 would start at byte eleven. Match the number of INPUT destinations to the temporary list. An additional BASIC destination may issue a separate read of the restored ordinary stream.

|Command|Effect|
|---|---|
|`XIO 65,#1,2,0,"Q:"`|Read visible field 2 temporarily|
|`XIO 66,#1,0,0,"Q:title"`|Read Title temporarily by label|
|`XIO 66,#1,1,0,"Q:price"`|Keep only Price|
|`XIO 67,#1,0,0,"Q:price,#1"`|Read Price then original column 1 temporarily|
|`XIO 67,#1,1,0,"Q:price,title"`|Keep that order across rows|
|`XIO 67,#1,2,0,"Q:"`|Restore the full column order|
|`XIO 68,#1,1,0,"Q:"`|Send the temporary list by PRINT or PUT|
|`XIO 68,#1,2,0,"Q:"`|Send the persistent list by PRINT or PUT|
|`XIO 72,#1,2,0,"Q:"`|Abandon unfinished input or a temporary response|

Temporary output always contains individual fields. It can inspect the last selected row at EOF. On the final EOL or ABANDON, the ordinary position and flags return, including EOF. NOTE and STATUS are available while reading. Finish or abandon before navigation, new SQL or another selection. A persistent change restarts the current row using its new order and the OPEN format. It stays in effect across POINT and XIO navigation. If the previous row has already advanced, the new selection applies to the next row.

Names refer to SELECT labels, including AS aliases. SQLite ignores ASCII case in both bare and quoted selectors. It preserves non-ASCII letter case. If Title and TITLE both appear, either spelling is ambiguous. Use distinct aliases or #1 and #2. A # number in a list always uses original SELECT order. FIELD uses the current visible order. A list cannot select the same column twice. Use commas without spaces outside quotes. Double-quote unusual names, double embedded quotes and escape backslashes and high bytes as above. Embedded NUL is invalid.

Inline names and lists allow at most 252 bytes after Q: or 251 after Q1:. BASIC may impose a smaller limit. For long lists use the following pattern. A trailing BASIC semicolon keeps the list open. Send at most 4096 printable bytes before EOL. Use ABANDON after overflow or invalid input bytes. A completed list rejected for syntax or lookup leaves the previous result in place. The next new statement is SQL.

```basic
80 XIO 68,#1,2,0,"Q:"
90 PRINT #1;"price,";
100 PRINT #1;"title"
```

**Altirra BASIC 1.59** can reuse the previous INPUT count as a filename length. Starting with v1.4.1, CLOSE clears the count so the next RUN can reopen the same channel. For a longer XIO argument after a short read on an open channel, issue `STATUS #1,S` immediately before XIO. STATUS clears the count without moving the cursor. No POKEs are needed. A positive length still limits the filename scan. Native callers should save any transfer count they need before STATUS or CLOSE.

```basic
100 STATUS #1,S
110 XIO 66,#1,0,0,"Q:title"
120 INPUT #1;T$
```

![Two consecutive runs in Altirra BASIC](../../../docs/images/q-reopen.png)

![Temporary read followed by parked data and a persistent list](../../../docs/images/q-m2c-project.png)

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
|DEMO.LST|[Five-variable Brown join](fields.bas)|
|CSV.LST|[Same join as CSV](brown.bas)|
|SELECT.LST|[Temporary fields over CSV](select.bas)|
|PROJECT.LST|[Partial GET, temporary list and persistent projection](project.bas)|
|TEST.LST|[BASIC assignments, NULL, errors and row boundaries](fieldtest.bas)|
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

Q1:books is equivalent. Use OPEN mode 12 so BASIC can send SQL and receive data. Device units 0 and 2–9 are unavailable.

* The trailing BASIC semicolon on line 30 suppresses EOL. A SQL semicolon inside the string never submits on its own. PUT #1,155 explicitly submits buffered printable ASCII. Send one statement at a time, at most 4096 bytes. A statement rejected by SQLite leaves the old row and delivered byte position intact.
* GET reads bytes from the same position as INPUT. Each CSV row or individual field ends in ATASCII 155. Use GET for long rows beyond BASIC's input limit. In explicit mode a second read past the row raises 144. In sequential mode consuming the final field EOL selects the next record or latches EOF on the last. Further reads at EOF give 136. On Rev C an overlong INPUT can raise 137 after CIO has drained the row. Use CURRENT in explicit mode or reposition to the saved index in sequential mode. A SELECT matching no rows returns 136 on every read until a successful replacement.
* STATUS #1,S fills DVSTAT. PEEK(746) is the last operation state, 2 success or 3 failed. PEEK(747) includes 2 for empty EOF, 4 for result present, 16 for safe close, 64 after a field EOL and 128 after the final field EOL. Locations 748–749 give immediately buffered bytes, possibly zero before GET. STATUS does not fetch the next page.
* Error 130 can mean the handler was not installed. Check the build, server environment, device conflict and boot sequence. Error 132 means invalid mode or argument, 135 denied operation, 144 includes SQL failure, busy or row boundary, 146 unsupported feature, 170 missing or ambiguous name, 171 invalid ordinal or position. Use TRAP and PEEK(195) to handle failures. Rearm TRAP after each jump.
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
