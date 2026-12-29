# QHANDLER for Atari

[QDEV.COM](QDEV.COM) · [BASIC examples](../examples/atari/q/README.md) · [Build](#build-and-reproduce) · [PC protocol](../docs/q-cio-m1.md)

**QHANDLER 1.18.1 for Atari FujiNet-PC** gives BASIC and native programs a CIO device for SQLite. Start with a read-only sample on a private bus. The Atari holds the cursor and a page of data. The PC executes SQL and stores the result.

[Current CIO and XIO reference](reference.md) · [Compatibility and memory](compatibility.md) · [Native block client](compatibility.md#reproduce-the-client-checks) · [Recovery](#recover-after-a-lost-reply)

`QDEV.COM` is an Atari segmented load file. The .COM suffix follows Atari handler naming conventions. The boot disk stores it once as `AUTORUN.SYS`.

## First query

1. [Build the PC service and seed a disposable file](#set-up-fujinet-pc). Keep the server running and use a private NetSIO link. Restart it if a cold reset exits with code 75.
2. [Package your DOS 2.5 template](#build-and-reproduce) or copy QDEV.COM as AUTORUN.SYS on a prepared copy. [Cold boot D1 with BASIC](#boot-the-handler). Look for Q: INSTALLED. The standalone loader expects DOS initialization and free staging RAM. Do not run it over BASIC, a resident application or a live DOS menu.
3. At READY type `NEW`, then `ENTER "D:HELLO.LST"` and `RUN`. Expect `ROW=1,"Da Vinci Code,The",7.99`. The title contains a comma. The CSV record is one string. For separate INPUT variables use [field mode](#read-fields-into-basic-variables).
4. For a short program you can type, use NEW again. M is META and C is the result category. This reads the row count of a two-row result and then resumes at its first row.

```basic
10 DIM A$(80):M=69:C=1:TRAP 100
20 OPEN #1,12,2,"Q:BOOKS"
30 PRINT #1;"SELECT ID FROM BOOKS ORDER BY ID LIMIT 2"
40 XIO M,#1,C,1,"Q:":INPUT #1;N
50 INPUT #1;A$:PRINT "ROWS ";N;" FIRST ";A$
60 CLOSE #1:END
100 E=PEEK(195):TRAP 40000:PRINT "CIO ";E
110 CLOSE #1:END
```

Expect `ROWS 2 FIRST 1`. Run [SYSTEM.LST](../examples/atari/q/system.bas) for the handler version. On Q:@SYSTEM use META 8,4 for service 1.0.0, 8,5 for handler 1.18.1 and 8,2 and 8,3 for wire 3.0. If startup fails, check the [boot messages](#boot-the-handler) and PC log first. After a timeout, [observe the original operation](#recover-after-a-lost-reply) before doing anything that might repeat a write.

|Task|Guide|
|---|---|
|Read|[Navigation](#choose-a-record) · [Columns](#choose-columns) · [Metadata](#inspect-a-result) · [Modes](#change-modes-without-another-select)|
|Keep control|[Async and WAIT](#run-sql-asynchronously) · [Cancel](#cancel-pending-sql) · [Errors](#handle-sql-errors)|
|Change data|[BIND](#bind-sql-parameters) · [Local edits](#edit-a-snapshot) · [SAVE](#save-edits) · [RELOAD](#reload-a-query) · [Direct SQL](#try-direct-sql-writes-on-disposable-data)|
|Transfer bytes|[Typed rows](#read-typed-rows) · [RAW](#read-raw-fields) · [Stream writes](#stream-a-field)|
|Configure|[Result limits](#choose-pc-result-limits) · [Managed names and grants](#managed-databases-and-discovery)|

## Set up FujiNet-PC

Use a private NetSIO setup and a disposable copy of the sample. The service has no authentication. Anyone on that bus can read the configured database. Back up your local configuration before rebuilding. Use sibling checkouts and run from the firmware directory in a fresh build workspace.

```sh
./build.sh -p ATARI -g -- -DFN_ENABLE_DATABASE=ON
sample=$(mktemp -d) || exit 1
export FUJINET_CONSOLE_DB="$sample/books-demo.db"
sqlite3 -bail "$FUJINET_CONSOLE_DB" < ../fujinet-qhandler/examples/atari/books.sql || exit 1
unset FUJINET_DEMO_DB FUJINET_QUERY_MAX_ROWS FUJINET_QUERY_MAX_COLUMNS
unset FUJINET_QUERY_MANAGED FUJINET_QUERY_CATALOG FUJINET_QUERY_MANAGED_WRITES FUJINET_QUERY_ERRORS
unset FUJINET_QUERY_WRITES FUJINET_CONSOLE_WRITES FUJINET_CONSOLE_ROOT FUJINET_QUERY_ARCHIVE_DB
cd build/dist
./run-fujinet -c /absolute/path/to/your-test.ini
```

Substitute your working NetSIO test configuration. Use a single FujiNet-PC on that hub. Restart FujiNet-PC with that environment before booting the Atari. Enabling disposable SQL Manager writes will not give Q write access. No ESP32 image is provided.

To expose a second file, set `export FUJINET_QUERY_ARCHIVE_DB="/absolute/path/ArchiveMixed.DB"` before starting FujiNet-PC. Keep FUJINET_CONSOLE_DB set. Use an existing file that everyone on this bus may read. Open it as Q:ARCHIVE. Neither name accepts paths or creates files. A conflicting managed name blocks OPEN with error 170.

## Choose PC result limits

The normal limits are 4096 rows and 16 result columns. For a wider query service set either or both variables in the shell that starts the updated FujiNet-PC, before running it.

```sh
export FUJINET_QUERY_MAX_ROWS=32768
export FUJINET_QUERY_MAX_COLUMNS=32
```

Use decimal digits only, from 1 to the values above. An invalid or empty setting disables Q at startup. To restore defaults, run `unset FUJINET_QUERY_MAX_ROWS FUJINET_QUERY_MAX_COLUMNS` and restart. This does not enable writes. Use v1.15 or later for wide results. Earlier disks are capped at their original limits even on a larger server.

Run [SYSTEM.LST](../examples/atari/q/system.bas) to check MAX ROWS. To see both settings on your own channel, try this with an open books database.

```basic
10 OPEN #1,12,2,"Q:BOOKS"
20 XIO 69,#1,7,1,"Q:":INPUT #1,R
30 STATUS #1,S:XIO 69,#1,7,2,"Q:":INPUT #1,C
40 PRINT "ROWS ";R;" COLUMNS ";C
50 CLOSE #1
```

Use [NAMES.LST](../examples/atari/q/names.bas) to page through wide results. EDITFIELDS accepts up to 16 fields at once, including fields 17–32. For more, make separate local edits and issue SAVE after checking the entire row. Each batch changes the local row independently. The SQL parameter limit stays 16.

A limit is a ceiling. A wide or long query can still give 144 before reaching it. Each value can hold 4096 bytes, the encoded row 8192 bytes and a new snapshot at most 1 MiB. The previous result counts toward the shared 2 MiB while its replacement is prepared. Narrow the SELECT, add LIMIT or close an unused channel after saving or reverting edits. Check [resource accounting](../docs/q-cio-m1.md#m5d2-pc-capacity) for details.

## Boot the handler

The compact 1.18.1 build reserves **26 pages**. On the tested DOS 2.5 disk, `PRINT FRE(0)` at a fresh BASIC prompt reports 25614. Cold boot the new disk to replace an older copy. Update the PC service first. The original wire 3.0 profile 1 service accepts the boot check but refuses 1.18.1 on first OPEN. Both handlers use signature $24. Repeating the installer preserves the old copy.

**Q: INSTALLED means the adapter is available.** Boot checks compatibility without logging in or rolling back existing work. The first locally valid OPEN checks again and starts a session. This can roll back an earlier session even if the requested database turns out to be missing or access is denied. Subsequent channels share that session. Warm reset requires a fresh OPEN. Finish transactions explicitly before resetting. An unused installation does not release another session's locks.

1. Use an expendable, writable Atari DOS 2.5 disk image with DOS.SYS and DUP.SYS. Keep the original disk intact. In DOS, use [option N to create MEM.SAV](https://www.atarimania.com/8bit/files/Atari_DOS_2.5%20_1050_Disk_Drive_Owners_Manual.pdf#page=65) on D1 before installing. Leave space for DOS to save memory. Without MEM.SAV, entering DOS can overwrite Q and leave an invalid handler registered.
2. On this test disk, copy [QDEV.COM](QDEV.COM) as AUTORUN.SYS. Use a disk without another AUTORUN. Boot it as D1 with BASIC enabled and the NetSIO device connected. We used Altirra 4.40, 64 KiB XL, Atari XL OS Rev 2 and BASIC Rev C, local D1 and a separate NetSIO hub. Avoid competing D1 boot devices.
3. Look for `FUJI Q: HANDLER V1.18.1` and `Q: INSTALLED` before READY. It expects DOS 2.5 startup before BASIC with the staging area at $6000 free. Do not load it over a live program or another resident utility using that area. A cold boot reloads it. After a warm reset reopen Q to establish a fresh session.

If you already have the prepared FujiQ disk, mount **FujiQ-v1.18.1-p1.atr** as writable D1 and cold-start with Shift+F5. Remount after updating the file to avoid a cached disk. Upgrade and restart the PC service first. Older Q releases require their matching archived PC service. SQL Manager uses a separate interface.

|Startup message|Meaning|
|---|---|
|Q: INSTALLED|The server handshake passed and the handler registered.|
|Q: ALREADY INSTALLED|A compatible registration already exists.|
|ERROR: Q SERVICE UNAVAILABLE|The handshake failed. Check the PC service, console DB setting and NetSIO link.|
|ERROR: INCOMPATIBLE SERVICE ON $79|Check the service version and profile. A compatible responder can also display a short reason such as MISSING FEATURES.|
|ERROR: CHECK DOS, MEMORY OR Q: SLOT|Check DOS startup, available memory, a full handler table or a conflicting Q registration.|

The text runs only during installation. If the prepared disk includes DEMO.LST, type the following at a fresh READY prompt.

```basic
ENTER "D:DEMO.LST"
RUN
```

No POKEs to 856 or 857 are required. If you added the workaround to a saved program, delete line 15 if it contains only those POKEs.

![Stock Rev C after one five-field SELECT and six reads](../docs/images/q-m2c-stock.png)

## Read fields into BASIC variables

The v1.18.1 disk’s DEMO.LST is [fields.bas](../examples/atari/q/fields.bas). With the sample data the join prints six rows, including both copies of Lost Symbol. SQL runs once. Use **33** for sequential field reads. Each INPUT on line 110 asks for five values. Commas and quotes in titles stay in the string.

```basic
10 DIM TITLE$(150),FIRSTNAME$(40),LASTNAME$(40)
20 OPEN #1,12,33,"Q:BOOKS"
30 PRINT #1;"SELECT B.ID,TITLE,PRICE,FIRST_NAME,LAST_NAME ";
40 PRINT #1;"FROM BOOKS B ";
50 PRINT #1;"INNER JOIN AUTHORS A ";
60 PRINT #1;"ON B.AUTHOR = A.ID ";
70 PRINT #1;"WHERE A.LAST_NAME = 'BROWN' COLLATE NOCASE ";
80 PRINT #1;"ORDER BY B.TITLE,B.ID"
90 STATUS #1,S
100 IF INT(PEEK(747)/2)-2*INT(PEEK(747)/4)=1 THEN 140
110 INPUT #1;ID,TITLE$,PRICE,FIRSTNAME$,LASTNAME$
120 PRINT ID;" ";TITLE$;" ";PRICE;" ";FIRSTNAME$;" ";LASTNAME$
130 GOTO 90
140 NOTE #1,R,B
150 PRINT R+B*32768;" RECORDS"
160 CLOSE #1
```

|OPEN flags|Read an entire CSV row into one string|Read one value per destination|
|---|---|---|
|Explicit navigation|0 or 2|32 or 34|
|Sequential navigation|1 or 3|33 or 35|

All modes use OPEN mode 12. Add 32 for fields, 1 for sequential advance and 2 to explicitly request read-only access. Change format with XIO 70. STATUS puts flags in PEEK(747). Line 100 tests bit 1 for EOF. At EOF the last record remains selected, so NOTE gives the total here. Empty results start at EOF with index zero.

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

![Two consecutive runs in Altirra BASIC](../docs/images/q-reopen.png)

![Temporary read followed by parked data and a persistent list](../docs/images/q-m2c-project.png)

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

Rev C rejects negative R and can truncate B=256 to zero. Decimal XIO accepts digits 1 through 16777215. Both methods require an existing record. The default snapshot limit is 4096 rows, sometimes fewer due to size limits. Invalid positions raise 171 and preserve the previous byte position. No wraparound.

At a fresh READY prompt, use ENTER and RUN as above with any of these files. Use NEW before loading a different listing.

|Disk file|Source and purpose|
|---|---|
|CANCEL.LST|[Request cancellation and observe the outcome](../examples/atari/q/cancel.bas)|
|ASYNC.LST|[STATUS, WAIT and SQL failure](../examples/atari/q/async.bas)|
|BINARY.LST|[Read a counted BLOB with GET](../examples/atari/q/binary.bas)|
|DEMO.LST|[Five-variable Brown join](../examples/atari/q/fields.bas)|
|WRITE.LST|[Disposable two-channel transaction](../examples/atari/q/write.bas)|
|ROLLBACK.LST|[DDL, rollback and read-only trap](../examples/atari/q/rollback.bas)|
|META.LST|[Sequential SELECT * with metadata](../examples/atari/q/metadata.bas)|
|EXPLICIT.LST|[Stop at each row and navigate](../examples/atari/q/explicit.bas)|
|NAMES.LST|[Read names in pages](../examples/atari/q/names.bas)|
|CONFIG.LST|[Change modes while reading](../examples/atari/q/config.bas)|
|CSV.LST|[Same join as CSV](../examples/atari/q/brown.bas)|
|SELECT.LST|[Temporary fields over CSV](../examples/atari/q/select.bas)|
|PROJECT.LST|[Partial GET, temporary list and persistent projection](../examples/atari/q/project.bas)|
|TEST.LST|[BASIC assignments, NULL, errors and row boundaries](../examples/atari/q/fieldtest.bas)|
|NAV.LST|[Explicit navigation](../examples/atari/q/navigation.bas) including POINT, NOTE and absolute XIO|
|SEQ.LST|[Sequential INPUT](../examples/atari/q/sequential.bas) over three titles|
|RECOVER.LST|[TRAP and recovery](../examples/atari/q/recovery.bas) after a bad POINT, repeated EOF and CURRENT|
|CHANNELS.LST|[Independent channels](../examples/atari/q/channels.bas) showing Q:BOOKS and Q:books|

![Altirra BASIC reading and repositioning](../docs/images/q-m2b-altirra.png)

## Run SQL asynchronously

Cold boot **FujiQ-v1.18.1-p1.atr** with BASIC enabled after restarting the profile 1 PC service. Type `NEW`, `ENTER "D:ASYNC.LST"`, then `RUN`. The [example](../examples/atari/q/async.bas) counts 100 books and 60 authors, then deliberately selects a missing column to show SQL state 3.

```basic
10 DIM T$(80)
20 OPEN #1,12,4,"Q:BOOKS"
30 PRINT #1;"SELECT COUNT(*) FROM BOOKS"
40 N=N+1:STATUS #1,S
50 IF PEEK(746)=1 THEN 40
60 IF PEEK(746)=2 THEN INPUT #1;T$:PRINT T$
70 CLOSE #1
```

Add 4 to ordinary OPEN or CONFIG flags. It works with sequential, forced read-only, typed, nontrapping and field modes. Typed and field modes remain mutually exclusive. Changing only 4 or 16 preserves your position. Administrative and diagnostic endpoints reject 4. Permissions are unchanged.

The final EOL returns once the service accepts the request. SQL may still fail or be refused. Earlier fragments, BIND, edits, SAVE and RELOAD remain synchronous. Do local work between polls. Each IOCB can have one outstanding query. All channels share one SQLite worker.

* Read PEEK(746) immediately after STATUS. S reports the CIO call. State 0 means no accepted SQL, 1 pending, 2 success, 3 accepted SQL failure and 4 cancelled. While busy, 747–749 are zero. STATUS returns normally for states 3 and 4. A refused request traps, restores prior SQL history and leaves a request diagnostic in META 5. Inspect execution META 4 for an accepted failure.
* To wait instead of polling use `XIO 73,#1,232,3,"Q:"` for 1000 ms. The timeout is AUX1 + 256 × AUX2 milliseconds. Zero waits indefinitely. WAIT traps accepted SQL errors unless flag 16 is set. A healthy idle WAIT succeeds. Finish partial input, temporary reads or pinned transfers first.
* A local timeout (138) or BREAK between polls (128) leaves the request pending. Observe it again with STATUS or WAIT. A single SIO transfer and its retry may overrun the deadline. A transport timeout can also report 138. If the final submission or acknowledgement is uncertain, inspect META 4,7 for outcome 4. Check durable effects before retrying any write.
* A valid read can observe a completed SELECT directly. Busy, failed, cancelled, refused and non-row jobs return 144 without delivering old bytes. Use STATUS or WAIT to finish observation. Empty SELECT gives EOF 136. A failed or non-row query preserves the previous cursor.
* Until observation, a second PRINT fails at its first byte. META, NOTE, navigation, edits and CHECKCLOSE also return 144. CANCEL remains available. CLOSE requests cancellation and drains pending SQL, which may commit, then discards unsaved edits and rolls back an open transaction. If communication fails the remote slot may persist until expiry or reset. Observe before closing when the outcome matters.

## Cancel pending SQL

On the v1.18.1 disk type `NEW`, `ENTER "D:CANCEL.LST"`, then `RUN`. [CANCEL.LST](../examples/atari/q/cancel.bas) uses the sample books database. It asks to cancel a count, waits up to one second at a time and checks STATUS. With 100 books you can see either **COMPLETED 100** or **CANCELLED**. A fast query often finishes first.

```basic
10 TRAP 300
20 OPEN #1,12,20,"Q:BOOKS"
30 PRINT #1;"SELECT COUNT(*) FROM BOOKS"
40 XIO 72,#1,1,0,"Q:"
50 TRAP 200
60 XIO 73,#1,232,3,"Q:"
70 TRAP 300
80 STATUS #1,S:A=PEEK(746)
90 IF A=1 THEN 50
100 IF A=4 THEN PRINT "CANCELLED"
110 IF A=3 THEN PRINT "SQL FAILED"
120 IF A=2 THEN INPUT #1,N:PRINT "COMPLETED ";N
130 CLOSE #1:END
200 E=PEEK(195)
210 IF E=138 THEN PRINT "TIMEOUT":GOTO 70
220 PRINT "WAIT ERROR ";E:GOTO 320
300 PRINT "CIO ERROR ";PEEK(195)
320 TRAP 40000:CLOSE #1:END
```

* CANCEL requests a stop on that IOCB. You can repeat it. It returns without waiting. The request may still be busy, complete normally, fail or be refused. Poll STATUS or use WAIT before issuing more SQL. An idle async channel accepts CANCEL locally. Use action 2 for incomplete input and 4 for clearing binds. Finish temporary reads, RAW or edits before requesting cancellation.
* OPEN flag 20 combines async 4 with nontrapping 16. With just 4, WAIT traps confirmed cancellation as 144. STATUS succeeds for cancellation in either mode. Copy DVSTAT immediately. State 4 means confirmed cancellation, META 4,7 returns **3**, and META 5,1 with suffix `d=2` reads CANCELLED. Previous rows and their cursor survive. The submitted parameters are consumed.
* Timeout 138 and BREAK 128 can leave the job pending. If a CANCEL reply is lost, retry CANCEL on the same channel or observe the original operation. **META 4,7 value 4 means UNKNOWN.** Verify a write independently before considering another submission. Closing without observing can lose the outcome.
* A committed change stays committed. An interrupted SQLite write can roll back earlier changes in the same transaction. After observation check bit 32 of PEEK(747) or use `XIO 69,#1,6,4,"Q:":INPUT #1,T`. A value of 1 means the transaction is still active. Cancellation before execution leaves it open. CLOSE rolls back an active transaction and discards unsaved edits.

## Channel and input details

Use separate free IOCBs such as #1 and #2. Keep #0 for the editor and leave channels in use by DOS or other devices alone. Each channel retains its own result, even after another one closes. Switching can upload an unfinished line without executing it. Finish that line with EOL on the original IOCB or abandon it there. Switching during GET can require a new page transfer when you resume. Read in blocks to reduce SIO traffic.

For the original one-channel example, enter [demo.bas](../examples/atari/q/demo.bas) and type RUN.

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
* STATUS #1,S fills DVSTAT. PEEK(746) reports execution state in v1.18.1, 0 before SQL, 1 pending, 2 success, 3 failed or 4 cancelled. PEEK(747) includes 1 for the final ordinary chunk cached, 2 for result EOF, 4 for result present, 8 for dirty rows, 16 for safe close, 32 for an active transaction, 64 after field framing and 128 after the final row byte. Locations 748–749 give immediately buffered bytes, possibly zero before GET. STATUS does not fetch the next page.
* Error 130 can mean the handler was not installed. Check the build, server environment, device conflict and boot sequence. Error 132 means invalid mode or argument, 135 denied operation, 144 includes SQL failure, busy or row boundary, 146 unsupported feature, 170 missing or ambiguous name, 171 invalid ordinal or position. Use TRAP and PEEK(195) to handle failures. Rearm TRAP after each jump.
* To discard an unfinished or poisoned SQL line use `XIO 72,#1,2,0,"Q:"`. After idle expiry, trap a possible CLOSE error and reopen just that IOCB. If a transfer fails while switching, check the original IOCB before continuing. After a server restart or unresolved transport failure, reset the Atari with the server online. A new session discards all Q channels. CLOSE never saves. Server inactivity defaults to 60 minutes, or five minutes for a partly uploaded statement. Short unsent input is local.

## Inspect a result

After installing v1.18.1, use `NEW`, then `ENTER "D:META.LST"` and `RUN`. [metadata.bas](../examples/atari/q/metadata.bas) prints two authors from one SELECT without knowing how many fields each row has. It asks for row count (1,1), visible column count (3,1), then remaining fields (3,4). Each XIO starts a temporary reply. The matching INPUT reads that reply and returns to the same place in the data.

```basic
10 DIM V$(255)
20 OPEN #1,12,33,"Q:BOOKS"
30 PRINT #1;"SELECT * FROM AUTHORS ORDER BY ID LIMIT 2"
40 STATUS #1,S:XIO 69,#1,1,1,"Q:"
50 INPUT #1;N:PRINT N;" RECORDS"
60 STATUS #1,S:XIO 69,#1,3,1,"Q:"
70 INPUT #1;C:PRINT C;" COLUMNS"
80 STATUS #1,S:XIO 69,#1,3,4,"Q:"
90 INPUT #1;R:PRINT "LEFT ";R;
100 IF R=0 THEN PRINT :GOTO 140
110 INPUT #1;V$:PRINT " ";V$
120 GOTO 80
140 CLOSE #1
```

For the sample data, expect 2 records and 3 columns. LEFT counts 3, 2, 1 for Dan Brown, then 3, 2, 1 for J. K. Rowling and 0 at EOF. With sequential fields, **0 means stop**. In explicit mode it means this row is finished. [EXPLICIT.LST](../examples/atari/q/explicit.bas) uses NOTE and NEXT to move only when another row exists. With known columns, one INPUT with several destinations is much faster. Use strings for unknown types including NULL, and GET for values too long for INPUT. After error 137 the oversized field has already been drained.

Use `XIO 69,#1,A,B,"Q:"` with the numeric category A and property B. Read one number or string with INPUT. The [full table](../docs/q-cio-m1.md#m2d-metadata-and-configuration) lists legal arguments and sizes. These are common requests.

|A,B|Suffix after Q:|Reply|
|---|---|---|
|1,2|empty|Current row as seen by NOTE|
|1,4|empty|1 at ordinary EOF|
|2,3|optional r=2|Bytes in the formatted row, including framing|
|3,2|s=1,n=2|Number of names sent, next start, then the names|
|3,3|empty|Current column, 0 if exhausted|
|3,5|c=2|Second visible column label with original spelling|
|3,7|r=2,c=1|SQLite value type of the first field on row two|
|3,12|empty|Unread payload bytes in the current field|
|3,17|empty|Payload bytes already read in this field|
|6,7|empty|Effective configuration|

Use lowercase selector keys, one-based decimal indices and no spaces. Omit r or c to inspect the current item. `\N` indicates unknown, so read uncertain values into strings. Before the first SELECT the count is unknown. A successful SELECT with no matches has count 0 and still has column labels. Use c to address them. At EOF, explicit r and c can inspect retained values. A zero payload count can still leave a separator or EOL pending. STATUS bit 64 means the last byte ended a field, including a CSV separator outside quotes. It can be set while the next field is current.

[NAMES.LST](../examples/atari/q/names.bas) reads pages of two labels. Each page starts with two numbers, then one string per name. Read exactly the number sent. Continue at the returned start until it is zero. Discard that number if the SELECT or projection changes. It is an ordinal, so the same number could identify a different label later. Default 16, maximum 32 per request, subject to the configured visible column limit and 8192 encoded bytes per page. Use GET for long labels. Finish the page or use `XIO 72,#1,2,0,"Q:"` before another special response. STATUS and NOTE are safe during a reply.

## Change modes without another SELECT

[CONFIG.LST](../examples/atari/q/config.bas) reads the current flags, switches to sequential fields and reads the first book. NOTE now reports 2. Switching to explicit CSV starts on book two.

```basic
10 DIM V$(255)
20 OPEN #1,12,0,"Q:BOOKS"
30 PRINT #1;"SELECT TITLE,PRICE FROM BOOKS ORDER BY ID"
40 STATUS #1,S:XIO 70,#1,1,0,"Q:"
50 INPUT #1;F:PRINT "FLAGS ";F
60 STATUS #1,S:XIO 70,#1,2,33,"Q:"
70 INPUT #1;V$,P:PRINT V$;" ";P
80 NOTE #1,R,B:PRINT "INDEX ";R+B*32768
90 STATUS #1,S:XIO 70,#1,2,0,"Q:"
100 INPUT #1;V$:PRINT V$
110 CLOSE #1
```

GET returns the effective mask, including bit 2 when read-only. SET has no reply to read. Read-only stays forced on a read-only channel. Adding bit 2 on a writable channel gives 135. Reopen to change access. Changing the binary, field or sequential setting restarts the selected row from its first visible field and preserves projection. Setting the same effective value leaves a partial read alone. Sticky EOF stays set until navigation or a new result. Before a query the mode applies to the next SELECT. Unsupported bits give 146. Finish or abandon pending input and temporary replies first.

On Altirra BASIC issue STATUS immediately before META or CONFIG after a short INPUT. It clears the stale positive length that can cause error 132. Save earlier DVSTAT values first. Native callers should also save transfer counts before STATUS or CLOSE.

## Try direct SQL writes on disposable data

**Use a fresh test directory on a private bus.** The device has no user authentication. Enabling writes lets a capable client change or drop tables in the selected file. Keep this separate from your everyday database and use a private NetSIO configuration. Leave the owner-controlled directory and database paths unchanged while running.

From the firmware checkout, after the enabled build, create a new sample and launch a separate test instance. Replace the configuration path with your isolated test configuration.

```sh
(
  set -e
  sample=$(mktemp -d)
  export FUJINET_CONSOLE_DB="$(realpath "$sample")/books-demo.db"
  sqlite3 -bail "$FUJINET_CONSOLE_DB" < ../fujinet-qhandler/examples/atari/books.sql
  sqlite3 -bail "$FUJINET_CONSOLE_DB" 'CREATE TABLE write_test(id INTEGER PRIMARY KEY,price INTEGER); INSERT INTO write_test VALUES(1,5);'
  echo "$FUJINET_CONSOLE_DB"
  unset FUJINET_CONSOLE_WRITES FUJINET_CONSOLE_ROOT FUJINET_QUERY_ARCHIVE_DB
  export FUJINET_QUERY_WRITES=disposable
  cd build/dist
  ./run-fujinet -c /absolute/path/to/your-isolated-test.ini
)
```

The settings apply only inside the subshell. Stop the test instance before returning to your normal setup. To turn off Q writes in a shell where you set them manually, `unset FUJINET_QUERY_WRITES` and restart FujiNet-PC. SQL Manager uses a separate switch. Neither enables the other.

Only Q:BOOKS can use this disposable alias grant. Its file must already exist at a canonical absolute path ending in books-demo.db, with no symlink components and only one hard link. The server opens it without CREATE and checks SQLite access. Missing, unsafe or conflicting names can fail OPEN or give read-only access. Archive and legacy OPEN stay read-only. OPEN flag 2 forces read-only, so use 34 for read-only fields or 32 for policy-selected fields. Check actual access after opening.

```basic
10 OPEN #1,12,32,"Q:BOOKS"
20 STATUS #1,S:XIO 69,#1,6,6,"Q:"
30 INPUT #1;R:PRINT "READ ONLY ";R
40 CLOSE #1
```

On the v1.18.1 disk enter `NEW`, `ENTER "D:WRITE.LST"` and `RUN`. [WRITE.LST](../examples/atari/q/write.bas) opens a writer and a read-only peer. It changes only WRITE_TEST. Expect this on the first run.

```text
TX 1 CLOSE 0
SNAPSHOT 5
OWN 10
PEER BEFORE 5
OUTCOME 1
PEER AFTER 10
```

The first SELECT captured 5. UPDATE leaves that snapshot and its current byte alone. Another SELECT on the writer sees 10 inside the transaction. The peer sees 5 until COMMIT and a fresh SELECT. Repeating the example starts at 10. Use a new fixture to repeat the 5-to-10 transition.

[ROLLBACK.LST](../examples/atari/q/rollback.bas) creates and alters Q_SCRATCH, inserts 7, rolls back an update, then closes with a pending delete. Both reads return 7. It deletes and drops the scratch table, then traps error 135 on a read-only channel. The denied request leaves outcome 0 on that fresh channel. Start with a fresh fixture if a previous run left the scratch table behind.

### SQL and transactions

Send one statement per ATASCII EOL. Use INSERT with VALUES, UPDATE, DELETE, ordinary CREATE/ALTER/DROP TABLE, CREATE/DROP INDEX, BEGIN, COMMIT and ROLLBACK. Transactions belong to one IOCB. Outside BEGIN, SQLite autocommits. Successful SQL inside BEGIN still needs COMMIT to persist. CLOSE rolls back an open transaction. ABANDON only discards pending input or temporary output. A lock can give error 144 after the short busy wait. A peer can also block COMMIT. Check the actual transaction flag after any failure.

Keep SQL simple. No batches, RETURNING (even zero rows), WITH writes, REPLACE, INSERT SELECT, explicit OR FAIL or OR REPLACE, PRAGMA, ATTACH, VACUUM, file functions, virtual tables, savepoints, triggers or views. Foreign keys are enforced. SQLite constraints and existing schema conflict policies still apply. A failed statement can leave its transaction active or roll it back. Never assume every error undoes prior effects. Use an explicit transaction and check its state. The main database limit is 2048 pages, typically 8 MiB at 4096 bytes per page. Leave space for SQLite journals and temporary storage.

After `STATUS #1,S`, save `F=PEEK(747)`. Transaction is `INT(F/32)-2*INT(F/64)`. Safe close is `INT(F/16)-2*INT(F/32)`. It is zero during a transaction, while dirty, during partial input or special response. CHANNEL properties 4, 5 and 6 report transaction, safe close and read only. The default inactivity limit is five minutes during a transaction or upload and sixty minutes otherwise. Expiry releases uncommitted work. A fresh session releases all prior channels.

### Recover an uncertain execution

Trap errors before sending SQL. The following pattern assumes an open channel. On a healthy channel use STATUS before XIO after short reads. After a transport failure, request the outcome directly, before CLOSE or reset. Normal STATUS can fail on an invalidated channel. Do not resend the SQL.

```basic
100 STATUS #1,S
110 TRAP 150
120 PRINT #1;"UPDATE WRITE_TEST SET PRICE=PRICE+1 WHERE ID=1"
130 GOTO 160
150 PRINT "NATIVE ERROR ";PEEK(195)
160 TRAP 210
170 XIO 69,#1,4,7,"Q:"
180 INPUT #1;O:PRINT "OUTCOME ";O
190 END
210 PRINT "OUTCOME UNAVAILABLE"
```

Outcome 0 means no execution, 1 success, 2 SQL failure, 3 confirmed cancellation, 4 UNKNOWN. XIO 69 category 4 property 1 returns 1 or 0 for known success or failure, otherwise `\N` into a string. An error while staging a line can precede execution and leave the previous SQL outcome in place. Keep the native error. PEEK(746) on a healthy channel still describes the last SQL, independently of metadata.

**UNKNOWN means the change might already be committed.** The invalid channel can return the two local diagnostics even with the server offline. It cannot safely continue ordinary I/O. Record the outcome, reconcile using the database or a fresh read-only connection and reset the session when safe for all channels. A failed CLOSE after transport loss cannot guarantee remote rollback. Wait for expiry or establish a fresh session. Reboot can erase all replay evidence. Never use an automatic retry under a new identity.

## Recover after a lost reply

Use v1.18.1 for the extra START and terminal status checks. Restart the updated service before booting this disk. A reply can pass the SIO checksum and still describe the wrong operation.

1. Save the native error immediately in the TRAP routine with `E=PEEK(195)`. A timeout or BREAK during WAIT can leave SQL pending. Try STATUS on that IOCB. If PEEK(746) is 1, wait again on the same channel. Never submit the SQL again to find out what happened.
2. If confirmation failed, read the local diagnostics below before closing. The test that hid both confirmation replies printed `TRAP 138 OUTCOME 4` and `KNOWN \N` even though the price increased once. This is different from STATUS state 4, which means confirmed cancellation.
3. Verify uncertain changes independently. Check the target row, schema or managed file. Do not assume that CLOSE, reset or cancellation undoes a commit. A failed read can leave part of a row in your program. Discard that partial row.
4. For an expired slot, trap errors from CLOSE and reopen that slot. The default idle limit is 60 minutes, reduced to 5 minutes for transactions and unfinished uploads. Dirty edits alone use the ordinary timeout. A restart loses every receipt. Once the service is reachable, reset the Atari and reopen the channels. Reset discards all unsaved edits, bindings and results. Keep the other channels in mind before doing this.

Use the [disposable writable WRITE_TEST fixture](#try-direct-sql-writes-on-disposable-data) with exactly one row. The test harness injects the loss. An ordinary run updates one row and prints NO TRAP.

```basic
10 DIM A$(8)
20 OPEN #1,12,4,"Q:BOOKS"
30 PRINT #1;"UPDATE WRITE_TEST SET PRICE=PRICE+1"
40 TRAP 100
50 XIO 73,#1,0,0,"Q:"
60 PRINT "NO TRAP":END
100 E=PEEK(195):TRAP 40000
110 XIO 69,#1,4,7,"Q:":INPUT #1;A$
120 PRINT "TRAP ";E;" OUTCOME ";A$
130 XIO 69,#1,4,1,"Q:":INPUT #1;A$
140 PRINT "KNOWN ";A$:END
```

## Handle SQL errors

Use NEW, ENTER "D:NONTRAP.LST" and RUN on the v1.18.1 disk. [NONTRAP](../examples/atari/q/nontrap.bas) adds 16 to OPEN flags. A missing table lets PRINT finish. STATUS succeeds and PEEK(746) is 3. Read the message with XIO 69,#1,4,9,"Q:" followed by INPUT #1;M$. Use DIM M$(255) first. A healthy channel reports 0 before SQL and 2 for success. Save DVSTAT before further I/O. A failed SELECT leaves the earlier data in place, so check state before reading rows.

[TRAP](../examples/atari/q/trap.bas) runs the same SQL with the default policy. On error save E=PEEK(195) immediately, rearm TRAP for recovery itself and use GOTO or END to continue. RETURN would require GOSUB. Expect 144 and one detail beginning \N,\N,SQL. Keep TRAP even with flag 16. Policy violations, unsupported modes, invalid arguments, BREAK, transport errors and UNKNOWN can still trap. A denied write gives 135 and leaves the last accepted SQL state intact.

Use XIO 70,#1,2,16,"Q:" to enable this policy on an explicit CSV channel. Add your existing field and sequential flags to retain their modes. Toggling only 16 preserves partial input position in a result. It grants no access. Finish uploads and temporary replies before inspection. After a short INPUT use STATUS immediately before longer XIO paths on Altirra BASIC.

|XIO 69 category|Property numbers in AUX2|Suffix after Q:|
|---|---|---|
|4 execution|1 success, 2 direct changes, 3 insert ID, 4 published result, 5 elapsed ms, 6 saved count, 7 outcome, 8 native failure code, 9 message|empty|
|5 diagnostics|1 symbol, 2 native code, 3 message, 4 SQLite primary, 5 extended, 6 count, 7 available, 8 truncated, 9 validation complete, 10 detail|d=1 request (default) or d=2 execution. Add ,i=N for detail|
|9 failed OPEN|same as 5|IOCB number 0 through 7, e.g. 1 or 1,i=1 on Q:@errors|

Read one escaped record per XIO. Use strings for \N (unknown), messages, CSV detail and exact large integers. A literal backslash doubles. Detail has row,column,symbol,reason. SQLite stops at the first error, so a single retained detail has validation complete 0. When clear, count, available and truncated are 0. Other fields are unknown and requesting a detail gives 171. Bad selectors give 132. STATUS and META preserve errors, even on failed inspection. A successful ordinary operation clears its request error. Accepted SQL replaces the SQL summary. CLOSE releases both. CONTROL 72,2,0 abandons pending input or a temporary reply. Clear 72,3,0 remains reserved (146). See [save diagnostics](#save-edits) for multi-error replies.

[FAILED](../examples/atari/q/failed.bas) catches 170 on #1 then opens #2,12,0,"Q:@ERRORS". XIO 69,#2,9,3,"Q:1" retrieves the message. Target a different IOCB since another OPEN on #1 replaces its record. Reset clears all records. The diagnostic channel cannot run SQL. To test without any database on a private hub unset all demo, console and query database settings and set FUJINET_QUERY_ERRORS=1 before starting the enabled service.

[CHANGES](../examples/atari/q/changes.bas) requires the disposable write setup above and an unused Q_IDS name. It rolls back its scratch table. Expect ROWS 1 ID 9223372036854775807 then ROWS 0 ID \N. The direct count excludes cascades. An ignored INSERT has no ID. Statement success inside a transaction leaves COMMIT pending. See the [profile](../docs/q-cio-m1.md#m3b-diagnostics) for applicability and symbols.

## Managed databases and discovery

Use a private, isolated hub and disposable files only. Every client on the bus can exercise enabled permissions. For a fresh test with no books or demo, run the enabled build above and start in the firmware checkout. Use an owner-controlled local POSIX filesystem outside the web and SD trees.

~~~sh
unset FUJINET_CONSOLE_DB FUJINET_DEMO_DB FUJINET_QUERY_ARCHIVE_DB
unset FUJINET_CONSOLE_WRITES FUJINET_QUERY_WRITES FUJINET_QUERY_ERRORS
unset FUJINET_QUERY_MANAGED FUJINET_QUERY_CATALOG FUJINET_QUERY_MANAGED_WRITES
root=$(mktemp -d) || exit 1
export FUJINET_CONSOLE_ROOT="$(realpath "$root")"
export FUJINET_QUERY_CATALOG=1
export FUJINET_QUERY_MANAGED_WRITES=1
cd build/dist
./run-fujinet -c /absolute/path/to/your-private-test.ini
~~~

Keep the root path for subsequent restarts. Creating another temporary root gives a different empty catalog. Restart the service after changing settings. The root must exist, be absolute and canonical, owned by the service user, with mode 0700. Keep all other tools and users out of it. No hostile local rename or filesystem-race protection is promised.

|Setting|Grant when enabled alone|
|---|---|
|FUJINET_CONSOLE_ROOT|Shared directory. No Q grant by itself.|
|FUJINET_QUERY_MANAGED=1|Read eligible files and list names.|
|FUJINET_QUERY_CATALOG=1|Managed reads plus CREATE and DROP DATABASE. An empty database can be created without permission to populate it.|
|FUJINET_QUERY_MANAGED_WRITES=1|Managed reads plus restricted SQL writes to existing managed files. No file creation or deletion.|
|FUJINET_QUERY_ERRORS=1|Discovery and failed OPEN diagnostics without a database.|
|FUJINET_QUERY_WRITES=disposable|Existing books-demo.db permission only.|
|FUJINET_CONSOLE_WRITES=disposable|SQL Manager permission only.|

Boot FujiQ-v1.18.1-p1.atr with BASIC. Start each example with NEW, ENTER "D:CATALOG.LST" (substitute the filename), then RUN.

1. [SYSTEM.LST](../examples/atari/q/system.bas) reports handler 1.18.1, LIST support 1 and max rows 4096 by default. Support is independent of authorization.
2. [CATALOG.LST](../examples/atari/q/catalog.bas) prints DATABASES 0 on the fresh root.
3. [CREATE.LST](../examples/atari/q/create.bas) requires both grants and an unused name email. It explicitly creates the database, opens it by name, creates messages and reads back Hello from Atari. Repeat CATALOG.LST to see email.
4. [DROP.LST](../examples/atari/q/drop.bas) **permanently deletes email**. Run only on the scratch database just created. A second IOCB holds it open during the first attempt. Expect BLOCKED 144 and BUSY. The listing closes that IOCB and sends a separate confirmed DROP. It proceeds only for BUSY. Check with CATALOG.LST.

|OPEN mode 12 endpoint|AUX2 masks|Operations|
|---|---|---|
|Q:email or another managed name|1,2,16,32 combined|SQL and snapshot operations as for books, under managed permissions|
|Q:@catalog|1,2,32 combined|LIST and authorized lifecycle commands, normal result reads and navigation, META and CONFIG|
|Q:@system|0 or 2|Read-only META 5,6,7,8 and temporary reads|
|Q:@errors|0 or 2|Read-only failed OPEN inspection via META 9|

All accept STATUS, ABANDON and CLOSE. Mask 2 forces read-only. CHANNEL 6,6 reports effective read-only and 6,7 the effective flags. For the catalog, writable means authority to administer files. No ordinary SQL on service endpoints. No capability or CONFIG change can elevate permissions.

Send exactly one PRINT line, using LIST DATABASES, CREATE DATABASE email or DROP DATABASE email CONFIRM email. ASCII spaces and case variants are accepted. No semicolon, quoting, paths, extra commands or omitted confirmation. Both DROP names must match after folding. Names start with a letter, then letters, digits or underscores, at most 16 characters. Books, archive and demo are protected. OPEN never creates files. LIST returns a sorted immutable name column with up to 16 eligible managed names plus currently openable aliases. No paths, special endpoints or legacy demo. Rerun LIST to refresh after changes. A list alone holds no database open.

Invalid catalog syntax gives 144 CATALOG. Duplicate or unsafe creation gives 144 CONFLICT. A full catalog gives 144 QUOTA. Denied access gives 135, missing or unsafe targets can give 170. Read request diagnostics with XIO 69,#1,5,1,"Q:" followed by INPUT. For BUSY close all Q users, switch SQL Manager away and release dependent results. A disconnect alone does not release server references. **After transport loss inspect local outcome before CLOSE.** Outcome 4 means the change may already be complete. Reconcile with a fresh LIST and independent file checks. Never automatically resend under a new identity. START and CLOSE cannot undo a completed CREATE or DROP.

### Inspect resources and features

Use XIO 69,#1,7,6,"Q:" and INPUT #1;N for the current Q snapshot count. Run STATUS before longer XIO paths after short reads. Read unknown values into strings as \N. The [implemented tables](../docs/q-cio-m1.md#m3c-managed-databases) give all property numbers, units and feature IDs. XIO 69,#1,8,1,"Q:f=20" checks LIST support. XIO 69,#1,8,6,"Q:s=1,n=4" produces six INPUT records, the number returned (4), next one-based start (5), then feature IDs 0 through 3. Consume the full reply or ABANDON it before another operation.

## Build and reproduce

The handler moved here from the example tree after v1.14. Earlier handoffs refer to [the old sources](https://github.com/mbegley/fujinet-qhandler/tree/ebdf1739a5bd29113dd06691c7ac18304f76b156/examples/atari/q).

From the fujinet-qhandler root run `python3 qhandler/build.py /tmp/q-build` with ca65 and ld65 on PATH. Compare `/tmp/q-build/QDEV.COM` with `qhandler/QDEV.COM`. Refresh the canonical QDEV.COM after testing. To create a boot disk from your own single-density DOS 2.5 system disk, run the following from the same root with a new output name.

```sh
mkdir -p ../fujinet-firmware/build/fuji-demo
python3 qhandler/package.py /path/to/dos.atr ../fujinet-firmware/build/fuji-demo/FujiQ-v1.18.1-p1.atr
```

The input must start with DOS.SYS and DUP.SYS. Packaging keeps the boot sectors and these files only, installs the canonical QDEV.COM as AUTORUN.SYS and adds MEM.SAV and all indexed listings. The program checks file chains, contents and allocation before writing. The source disk is unchanged. Keep licensed disks and generated ATRs out of Git.

With Python 3, ca65 and ld65 on PATH, from the firmware directory after the enabled build, use a fresh build directory. The generator creates QDEV.COM, map labels and matching assembly and C constants. Reserved names in the constants are not a feature list.

```sh
python3 ../fujinet-qhandler/qhandler/build.py build/q-check
cd build/q-check
cmp QDEV.COM ../../../fujinet-qhandler/qhandler/QDEV.COM
ex=../../../fujinet-qhandler/examples/atari
ca65 "$ex/demo.s" -o demo.o
ld65 -C "$CC65_HOME/cfg/atari-asm-xex.cfg" demo.o -o demo.xex
sqlite3 -bail demo.db < "$ex/demo.sql"
python3 ../../../fujinet-qhandler/tests/q-cio-m1/rom_test.py /path/to/ATARIBAS.ROM /path/to/ATARIXL.ROM
```

From the same isolated directory, repeat the ROM command with `--recovery` for deterministic faults. Run `python3 ../../../fujinet-qhandler/tests/q-cio-m1/recovery.py --process` for replay and process death on disposable files. It kills only its own test children. Use `python3 ../../../fujinet-qhandler/tests/q-cio-m1/recovery.py 8 2500` separately for eight mixed NetSIO runs with no injection. For a database-disabled build, use `python3 ../../../fujinet-qhandler/tests/q-cio-m1/recovery.py --devices 4 500` for D1 and N1 only. Save the local control-*.json and log files before repeating. The scripts use localhost and overwrite their own logs.

Run the ROM command separately with `--default-capacity`, `--low` and `--capacity` for default, 3 × 3 and 32768 × 32 tests. Repeat with `--cancel` for M6b including `--async` for M6a, `--binary` for M5d1, `--stream` for M5c, `--raw` for M5b, `--raw-save` for the disposable dirty-save regression, `--bind` for M5a, `--reload` for M4c, `--edits` for local editing and `--saves` for the BASIC listings, native saves, fault injection and independent SQLite verification. The save tests use temporary writable databases. Repeat the ROM command with `--writes` to test a newly created temporary fixture, and with `--console-only` to verify separate permissions. Use `--noalias` for a diagnostics-only service. Run --managed for the empty catalog workflow and lost CREATE/DROP receipts. Run --gate=0, --gate=1, --gate=2 and --gate=3 separately for paired console/Q checks with read, admin, managed writes and both respectively. Add --bootstrap=read, --bootstrap=missing or --bootstrap=unsafe to separate runs for root handling without aliases. The harness strips inherited FujiNet settings.

Set CC65_HOME to the cc65 share directory. The test requires py65 1.2.0 and your own Rev C and XL OS Rev 2 images. It starts a temporary loopback server and checks actual OS CIO and the assembled installer. ROMs and DOS disks are not distributed. [Wire contract and measurements](../docs/q-cio-m1.md).

The [FujiNet N handler](https://github.com/FujiNetWIFI/fujinet-nhandler) was reviewed for DOSINI chaining, registration and memory relocation. This is independently written ca65 code with page relocations derived from two linker outputs. It does not replace N or hook PROCEED.

## Edit a snapshot

Use the disposable books fixture with normal read-only access. Boot v1.18.1 and enter NEW, ENTER "D:EDIT.LST", then RUN. Try the other listings the same way. None of these examples writes SQLite.

|Listing|What to look for|
|---|---|
|[EDIT.LST](../examples/atari/q/edit.bas)|A new title 12.5, then Da Vinci Code,The 7.99 after REVERT|
|[TYPED.LST](../examples/atari/q/typed.bas)|1984,\B009B,\N from a streamed target list and explicit types|
|[GUARD.LST](../examples/atari/q/guard.bas)|DIRTY, GUARD 144, SAFE CLOSE. The SQL-looking title is just text.|

For example, after a successful SELECT of TITLE and PRICE, change both fields as one operation.

~~~basic
40 XIO 76,#1,0,0,"Q:TITLE,PRICE"
50 PRINT #1;"A new title"
60 PRINT #1;12.5
~~~

Finish each value with EOL. A trailing semicolon continues that value. There is no CSV quoting on input. Supply exactly one value per target. **The first PRINT after the last value is SQL again.** Check for errors and use XIO 72,#1,2,0,"Q:" to abandon an incomplete or failed transfer before sending anything else. ABANDON keeps completed edits. CLOSE discards everything still local and rolls back an open transaction. Use SAVE only on an explicitly authorized connection. RELOAD remains unavailable.

|XIO on #1|What follows|
|---|---|
|75,1,0,"Q:"|One PRINT for visible column 1. AUX1 and AUX2 form a little-endian ordinal.|
|75,0,0,"Q:TITLE"|One PRINT for the named full-result column|
|76,0,0,"Q:TITLE,#3"|Two PRINTs in order. #3 means the third original SELECT column.|
|68,3,0,"Q:"|PRINT one target list ending in EOL, then the values|
|77,1,0,"Q:TITLE"|Restore this field from the original snapshot. Q:#3 works too.|
|77,2,0,"Q:"|Restore this row|
|77,3,0,"Q:"|Restore the entire snapshot, including at EOF|
|71,1,0,"Q:"|Check whether closing is safe. Leaves the channel open.|

Use the actual current type by default. TEXT keeps spaces, commas and quotes. INTEGER accepts signed decimal digits. REAL also accepts decimal fractions and exponents. Use decimal strings for exact large integers. For a type change use a leading \T for text, \I for integer, \R for real, \B followed by even hexadecimal digits for binary or \N alone for NULL. Use an explicit tag on NULL and BLOB. \T alone makes empty text and \B alone makes an empty blob. In text use \\ for one backslash, \n, \r, \t or \xHH for an exact byte. For instance PRINT #1;"\\N" stores a literal backslash and N in a TEXT field. Input is printable ASCII. Escape each non-ASCII byte, including each UTF-8 byte.

**Choose the record deliberately.** In explicit mode even a fully read row stays selected. Sequential INPUT advances on the last EOL. Use XIO 64,#1,5,0,"Q:" to select the current logical row or 64,4,0 for the previous one. At EOF CURRENT selects the last row. POINT works too. Reading a preview or changing modes does not authorize editing again. A changed row restarts at its first byte with the same projection. A no-op preserves the offset. Previously copied BASIC variables stay unchanged.

After STATUS #1,S immediately copy F=PEEK(747). INT(F/8)-2*INT(F/16) is 1 if **any** row is dirty. INT(F/16)-2*INT(F/32) is 1 if safe to close. The check is advisory. An authorized SQL UPDATE can still change the database while the local result is dirty. REVERT restores the captured value even then. A replacement SELECT requires a clean result. After a successful SAVE the new baseline includes the stored values.

Use XIO 69,#1,A,B,"Q:" then INPUT #1;N for a numeric scalar. Use a string for an unknown value (\N).

|A,B|Meaning|
|---|---|
|1,5 / 1,6 / 1,8|Any dirty row / dirty row count / locally editable result|
|1,7|Dirty positions in ascending order. Q:s=1,n=16 returns count, next start (0 at end), then that many positions. Read each separately. Restart after any change.|
|2,4 / 2,5|Dirty / locally editable row, optional Q:r=2|
|3,14 / 3,15|Dirty / locally editable field, optional Q:r=2,c=1 using visible columns|
|6,5 / 7,13|Safe to close before the reply / retained edit charge in bytes|

132 means malformed arguments, 170 missing or ambiguous label, 171 invalid position or reselection required. 144 covers dirty replacement, guard refusal, busy, duplicate targets, conversion and quota failures. Nontrapping SQL mode cannot suppress those errors. After a failed guard on an idle channel use META 5,1 for DIRTY or BUSY. During a transfer only STATUS, ABANDON and CLOSE are useful. 146 covers unavailable commands. On lost contact stop using that IOCB and close it. Unsaved work can be lost. See [the implemented profile](../docs/q-cio-m1.md#m4a-local-edits) for limits and native block rules.

## Save edits

**These programs change the database.** Use the [disposable books setup](#try-direct-sql-writes-on-disposable-data) with FUJINET_QUERY_WRITES=disposable and a fresh books-demo.db. The default connection is read-only. Do not use a real library or an exposed NetSIO hub. For managed files the separate managed writes grant applies. Do not add 2 to OPEN flags when saving.

Cold boot FujiQ-v1.18.1-p1.atr. Use NEW, ENTER "D:SAVE.LST" and RUN. Use the same sequence with each other filename. Start from the original sample data to reproduce the counts. Repeating an identical edit on a saved field correctly saves zero rows.

|Listing|Expected result on a fresh fixture|
|---|---|
|[SAVE.LST](../examples/atari/q/save.bas)|SAVED 1. Edit price again, revert to 12.5 and independently read 12.5 through another connection.|
|[JOINSAVE.LST](../examples/atari/q/joinsave.bas)|SAVED 2. Two selected book rows change the same author to Daniel. LAST Daniel,85 shows reconciliation on a third occurrence.|
|[SAVEERR.LST](../examples/atari/q/saveerr.bas)|TRAPPED 144. The two details identify PRIMARY_KEY and COMPUTED. Revert all local changes.|
|[SAVECHK.LST](../examples/atari/q/savechk.bas)|STATE 3 and CONSTRAINT under flag 16, then RESELECT 171 at EOF. NAV CURRENT selects the last row and a clean SAVE reports zero.|

A minimal example for book 1 follows.

~~~basic
10 OPEN #1,12,0,"Q:BOOKS"
20 PRINT #1;"SELECT TITLE,PRICE FROM BOOKS WHERE ID=1"
30 XIO 75,#1,2,0,"Q:"
40 PRINT #1;"12.50"
50 XIO 78,#1,0,0,"Q:"
60 XIO 69,#1,4,6,"Q:"
70 INPUT #1;N
80 PRINT "SAVED ";N
90 CLOSE #1
~~~

* XIO 78,#1,0,0,"Q:" saves all dirty fields of the explicitly selected row, including fields hidden by a later projection. In sequential mode use POINT or NAV deliberately after consuming a row. CURRENT selects the new logical position. At EOF CURRENT selects the last row.
* XIO 79,#1,0,0,"Q:" saves all dirty rows together, including at EOF. Finish BEGIN with COMMIT or ROLLBACK first, even for a clean save. Finish pending input and temporary responses. After a short INPUT issue STATUS #1,S before the next XIO on Altirra BASIC.
* A save counts selected dirty result rows. One joined source row can account for several results. Conflicting edits to the same source cell block the save even if one is on another row. Equal edits merge. A successful save updates the baseline of every matching occurrence in this result. Other pending fields stay dirty. REVERT now restores that saved baseline. A changed current representation restarts at byte zero. Otherwise the offset stays put.
* Computed values, filters, membership and sorting stay as captured. Requery a clean result to refresh. Another IOCB keeps its own snapshot until requery. Closing discards unsaved changes. No automatic save or reload.

### Check before saving

Use XIO 69 with the following AUX1,AUX2 pairs and read the scalar with INPUT. Use a string for unknown values (\N).

|Pair|Meaning|
|---|---|
|1,9 / 2,6|Any structurally writable field in the full result / row. Row accepts Q:r=2.|
|3,16 / 3,18|Writable / reason if blocked. Q:c=2 uses the visible field. 3,17 still reports byte offset.|
|4,6|Last accepted save's selected dirty count, zero on successful clean save, unknown on failure or another execution|
|5,6 / 5,7 / 5,8 / 5,9|Detected / retained / truncated / static validation complete. Use Q:d=2 for the execution.|
|5,10|One detail per XIO, e.g. Q:d=2,i=1. Returned column numbers are full SELECT ordinals. Read through the retained count.|

Prefer a simple SELECT from one ordinary table with a single INTEGER PRIMARY KEY, or an inner join on two integer columns of distinct keyed tables. You can omit the key and use aliases, WHERE, ORDER BY and LIMIT. A direct field alongside PRICE*2 can be saved independently. The authorizer and conservative identity checks can leave other queries read-only. Structural reasons include READONLY, IDENTITY, PRIMARY_KEY, JOIN_KEY, COMPUTED and DUPLICATE. These checks do not predict constraints or concurrent changes. [Exact supported shapes and limitations](../docs/q-cio-m1.md#m4b-confirmed-saves).

Use TRAP for 135 (write permission), 171 (missing position or reselection), 132 (arguments), 144 (busy, conflict, static validation, quota or database failure) and native transport failures. A request rejection leaves the previous accepted execution intact. Inspect 5,1 with Q:d=1 for the request. An accepted failed save reports state 3 in PEEK(746) after STATUS. Read execution diagnostics before another execution. OPEN flag 16 can suppress a confirmed SQLite constraint failure, so check STATUS even if XIO returned normally.

**If the reply is lost, do not send another SAVE.** Before CLOSE read local META 4,7 (outcome 4) and 4,1 (unknown). Check committed data independently. The invalid channel may retain a remote owner until expiry or fresh START. A transport failure cannot tell you whether COMMIT happened.

## Reload a query

On the v1.18.1 disk type `NEW`, `ENTER "D:RELOAD.LST"`, then `RUN`. [reload.bas](../examples/atari/q/reload.bas) uses read-only sequential mode. It reads a price, reaches EOF and restarts the same SELECT. With a fresh fixture the last line reads `BEFORE 7.99 AFTER 7.99`. Add `145 STOP` and use CONT after another connection commits a different price to see the new value. A$ keeps its old copy.

|BASIC command|What to read next|
|---|---|
|`XIO 69,#1,1,10,"Q:"`|INPUT #1;R returns 1 for a reloadable result, including an empty or dirty one. Check dirty separately with 1,5.|
|`XIO 69,#1,1,12,"Q:"`|INPUT #1;Q$ reads the statement that produced the result.|
|`XIO 69,#1,4,10,"Q:"`|INPUT #1;Q$ reads the latest accepted SQL. An UPDATE or failed SELECT can appear here while 1,12 still holds your original SELECT.|
|`XIO 80,#1,0,0,"Q:"`|Read the new first row with all columns. Check STATUS before INPUT for an empty result or a nontrapping SQL failure.|

For short statements DIM Q$(255) first. Unknown SQL is `\N`. Comments disappear, spaces between tokens collapse and quoted text keeps its spelling. Each literal backslash arrives twice. For longer SQL, GET bytes through 155, up to 8193 bytes total. Finish the reply or abandon it with XIO 72,#1,2,0,"Q:". Use STATUS before another XIO after short INPUTs if BASIC retains the old length.

RELOAD keeps the OPEN and CONFIG settings. In a transaction it sees that transaction's view. Row numbers, order, values and even the number of columns can change. Keep a key if you need to find a specific row again. REVERT restores your local baseline. SAVE updates that baseline. RELOAD reruns the read and can change which rows qualify.

Error 171 means you need an ordinary result first. A dirty record anywhere blocks reload with 144. Save or deliberately revert the edits first. A missing table or column can also cause 144. With flag 16 inspect STATUS and PEEK(746) for state 3 before reading. After a definite failure you can continue the old result at its previous byte. On lost confirmation stop using the channel, close and reopen, then issue a fresh SELECT. Never repeat a write on the assumption it failed.

## Bind SQL parameters

Boot the v1.18.1 disk with the profile 1 PC service. At READY type `NEW`, `ENTER "D:BIND.LST"` and `RUN`. All three listings use read-only access. [BIND.LST](../examples/atari/q/bind.bas) returns `O'Connor text` and, with the sample books, `BOOK Da Vinci Code,The`. [BINDCHK.LST](../examples/atari/q/bindchk.bas) shows `null AND text`, a deliberately trapped `REJECT 144`, then `1984 text`.

Use a placeholder wherever the SQL expression needs a value. Leave the marker unquoted. The next PRINT after XIO 74 supplies the value, so apostrophes, SQL keywords and semicolons in that data cannot change the statement.

```basic
10 DIM A$(100),B$(40)
20 OPEN #1,12,34,"Q:BOOKS"
30 XIO 74,#1,1,3,"Q:"
40 PRINT #1;"O'Connor"
50 PRINT #1;"SELECT ?1,TYPEOF(?1)"
60 INPUT #1;A$,B$
70 PRINT A$;" ";B$
80 CLOSE #1
```

In the XIO, 1 is the parameter slot and 3 selects TEXT. The same slot appears twice in the SELECT. Anonymous `?` takes the next slot after the highest one seen. `?2` explicitly selects slot 2. Names like `:AUTHOR` and `:MAXPRICE` use slots in order of first appearance. Repeated names reuse a slot and case matters. XIO always takes the slot number. You can fill slot 2 before slot 1. Supply exactly the slots used, starting at 1 with no gaps, up to 16. Use META 7,17 for the limit.

|Type|What to send after XIO 74|
|---|---|
|0 NULL|Nothing. The next PRINT is SQL.|
|1 INTEGER|Decimal integer as a string, for example `PRINT #1;"9223372036854775807"`. This preserves all digits outside BASIC numeric precision.|
|2 REAL|Finite decimal such as `PRINT #1;"19.95"`.|
|3 TEXT|Escaped text. Use `PRINT #1;""` for empty text. Numeric-looking text stays text.|
|4 BLOB|Four little-endian length bytes, then exactly that many literal bytes via PUT. No EOL.|

Numbers and TEXT end at EOL. A trailing semicolon continues data on the next PRINT. TEXT accepts `\\`, `\t`, `\n`, `\r` and `\xHH`. Use `\\N` to send the two literal characters backslash and N. EDIT tags have no special meaning. Use at most 4096 decoded bytes, up to 16384 printable bytes with escapes. For a BLOB containing 0, 155 and 255, see [BINDBLOB.LST](../examples/atari/q/bindblob.bas). Use these lines after opening #1 and dimensioning A$. All three bytes are data, including 155.

```basic
30 XIO 74,#1,1,4,"Q:"
40 PUT #1,3:PUT #1,0:PUT #1,0:PUT #1,0
50 PUT #1,0:PUT #1,155:PUT #1,255
60 PRINT #1;"SELECT HEX(?)"
70 INPUT #1;A$:PRINT A$
```

Expect `009BFF`. A zero length finishes at the fourth header byte. Maximum BLOB length is 4096. Native programs can use counted PUT blocks. Never include bytes from the next statement in the same block.

### Recover or reuse a binding

- An accepted statement consumes all its parameters, including on a SQL error. Bind again for a new execution. META 1,12 and 4,10 show the SQL with its placeholders.
- Error 144 PARAM means the set does not match the SQL or a pending value blocks RELOAD. Correct the SQL or rebind a slot. Use `XIO 72,#1,4,0,"Q:"` to clear all completed values for the next statement. A rejected request leaves them available.
- On an invalid value, overrun or unfinished upload, use `XIO 72,#1,2,0,"Q:"` to abandon the partial value first. The previous complete value in that slot survives. Check slot 1–16 for error 171 and type 0–4 or suffix for 132. Use STATUS before the next XIO after short INPUTs.
- An ordinary result remembers its own values. After CLEAR or another accepted statement, `XIO 80,#1,0,0,"Q:"` reruns the original query with those values. Save or revert dirty edits first. CLOSE discards pending values. If a write loses confirmation, verify its effect independently before any retry.

## Read typed rows

Boot v1.18.1 with the matching PC service. Enter `NEW`, `ENTER "D:BINARY.LST"` and `RUN`. [binary.bas](../examples/atari/q/binary.bas) should print COUNT 1, TYPE 4, LENGTH 3 and the bytes 0, 155 and 255. This is a small example for a known BLOB. BASIC numbers cannot represent every INTEGER or REAL exactly.

Add 8 to AUX2 for ordinary binary output. Use 8 for explicit, 9 for sequential, 10 for forced read-only or 24 for nontrapping explicit. Keep OPEN mode 12. Mask 32 conflicts with 8. The special @ endpoints stay textual. Use `XIO 70,#1,2,8,"Q:"` to switch a writable channel and `XIO 70,#1,2,0,"Q:"` to return to CSV. Include any other flags you want to retain. A change restarts the selected row. Read-only access stays fixed.

Keep using PRINT for SQL. Use GET for data. INPUT on an ordinary binary row gives 146 without taking a byte. A row starts with a two-byte column count in projection order. For each value read a type byte, four length bytes and exactly that many data bytes. All multibyte fields are little-endian. There is no EOL.

|Type|Payload|
|---|---|
|0 NULL|Zero bytes|
|1 INTEGER|Eight signed two’s-complement bytes|
|2 REAL|Eight IEEE 754 binary64 bytes|
|3 TEXT|Exact stored bytes, including any zero or 155|
|4 BLOB|Uninterpreted bytes|

Empty TEXT and BLOB have distinct tags. Persistent selectors change the count and order. Temporary previews, META and CONFIG GET still use INPUT. RAW gives just a field’s bytes. Complete or abandon these operations to resume the row. EDIT, BIND, streamed input and SAVE keep their own rules.

The entire row including headers must fit 8192 bytes. A 4096-byte BLOB fits here but can exceed the text limit. If a text preview or mode change fails, the old row remains available. Explicit reads past the end give 144. Sequential reads can cross rows and give 136 at final EOF. Native programs should save ICBLL/H immediately even after a short transfer. See the [wire profile](../docs/q-cio-m1.md#m5d1-typed-rows) and the counted CIO decoder in [the ROM suite](../tests/q-cio-m1/rom_test.py).

## Read raw fields

**Upgrade from v1.13 before using RAW.** That release could report a successful SAVE, SAVE_ALL or RELOAD while reading raw data. It released the field without performing the requested operation. Use the v1.18.1 disk and cold-start. The v1.13.1 disk also contains this correction for M5b users. Finish raw mode explicitly before saving and check the saved result.

Use v1.18.1 with the profile 1 PC service. No write option is required. Boot the new disk, type `NEW`, then `ENTER "D:RAW.LST"` and `RUN`. Repeat with each listing.

|Listing|Expected result|
|---|---|
|[RAW.LST](../examples/atari/q/raw.bas)|513 zero bytes checked in chunks of 256, 256 and 1. Only the final chunk has LAST set.|
|[RAWGUARD.LST](../examples/atari/q/rawguard.bas)|TRAP catches SAVE error 144. GET continues at 155. After FINISH the ordinary BLOB spelling starts with backslash (92).|
|[RAWGET.LST](../examples/atari/q/rawget.bas)|Direct GET prints 0, 155 and 255. TRAP reports 136 at end.|
|[RAWSEEK.LST](../examples/atari/q/rawseek.bas)|Read ordinary A, seek to byte 4 of ABCDEF, read 69, tell 5 and resume ordinary BCDEF.|
|[RAWSIZE.LST](../examples/atari/q/rawsize.bas)|Compare requested remaining lengths with DVSTAT from zero through 4096. Expect SIZES OK.|

After SELECT, use `XIO 81,#1,2,0,"Q:"` to read the second **visible** field on the current record, including its unsaved edits. In sequential mode after a row terminator this means the next logical row. At result EOF explicitly navigate first. The handler parks the ordinary cursor, including partial CSV quotes, field mode and deferred movement. No new query runs. Use TEXT, BLOB or NULL. Numeric values require ordinary text access or an explicit SQL cast to TEXT. The decoded field limit is 4096 bytes and the ordinary encoded row must fit 8192 bytes.

* `GET #1,B` reads one unsigned byte. Stored bytes pass through unchanged, even NUL, 155 and malformed UTF-8. No terminator is added. Use GET for raw data. INPUT directly on raw data gives 146.
* `XIO 82,#1,0,1,"Q:"` prepares up to 256 bytes. Supply low then high byte for any size 1–65535. You can switch from direct GET at any offset. Read the entire window before the next request. Early replacement or reading across a nonfinal boundary gives 144. At field end GET gives 136 repeatedly and another READCHUNK succeeds with zero.
* `XIO 83,#1,0,0,"Q:225"` seeks to byte 225 and returns to direct mode, discarding any unread window. Offsets start at 0. Exact end is valid. Past end gives 171. Bad decimal syntax or unsigned 32-bit overflow gives 132. A failed seek preserves the window.
* `XIO 84,#1,0,0,"Q:"` followed by `INPUT #1;R$` returns the delivered offset in decimal. DIM R$(20) first. As elsewhere, STATUS after a short INPUT clears any leftover length before the next XIO.
* `XIO 87,#1,0,0,"Q:"` resumes ordinary reading at the original byte. CONTROL 72 with 2,0 abandons one level. If a META or TELL reply is still pending, read through its final EOL or abandon it first. A second ABANDON then releases the pin. Close also releases it and discards pending work. Until release, CHECKCLOSE fails even at raw EOF. NOTE still reports the ordinary logical row. Finish before changing selection, navigating, editing, binding, saving or running SQL.

After `STATUS #1,S`, copy 746–749 immediately. Byte 746 retains the SQL state. For READCHUNK, `PEEK(748)+256*PEEK(749)` counts all unread bytes in the window across transport pages. In direct mode it counts only unread cached bytes, possibly zero before GET or after inspection. In byte 747 mask 1 means the final window is prepared (in direct mode, final cached page or exhausted). Mask 64 means actual field end. NULL and empty values start with both set. Masks 2 and 128 stay clear in raw mode, 4/8/32 retain result, dirty and transaction state, and 16 stays clear. Text inspections temporarily show text status.

XIO 69 category 3 with no suffix reports pinned ordinal (3), type (7), NULL (9), decoded length (10), remaining bytes in the whole field (12), end (13) and delivered offset (17). Read one text response at a time. Length and offset are byte counts even inside a multibyte character.

Native callers use CIOV command 7 with a destination and nonzero ICBLL/H count. A 512-byte call can cross three 224-byte pages. Exact length succeeds. Overread returns the delivered count with 144 at a nonfinal window or 136 at field end. Always account for ICBLL/H before retrying. A stale identity fences that IOCB. Reopen and deliberately select the desired snapshot before continuing.

## Stream a field

Use QHANDLER v1.18.1 with the profile 1 PC service. **FINISH changes your local result. SAVE or SAVE_ALL writes it to the database.** You can try the first two programs on a read-only connection.

Mount FujiQ-v1.18.1-p1.atr, cold boot with BASIC enabled, then enter the following commands. Use NEW again before trying another listing.

```basic
NEW
ENTER "D:STREAM.LST"
RUN
```

|Listing|What to expect|
|---|---|
|[STREAM.LST](../examples/atari/q/stream.bas)|Replace BODY with Hello, append an exclamation mark and print LOCAL Hello! Then REVERT prints BASE old.|
|[STRBLOB.LST](../examples/atari/q/strblob.bas)|Replace NULL with a BLOB, PUT every byte from 0 through 255, then read it back with RAW. Expect LEFT 0 and 256 BYTES VERIFIED.|
|[STRSAVE.LST](../examples/atari/q/strsave.bas)|**Changes disposable data.** Use the [disposable write setup](#try-direct-sql-writes-on-disposable-data) and a fresh books sample. Append iel to author 1, SAVE and RELOAD. Expect SAVED Daniel. Running it again appends another iel.|

### Choose a target and supply bytes

1. Select a row. After a sequential row boundary, explicitly reselect the desired row with NAV or POINT before writing. An implicit next row or sticky EOF gives error 171.
2. Use `XIO 85,#1,1,3,"Q:BODY"`. AUX1 is 1 to replace or 2 to append. AUX2 is 3 for TEXT or 4 for BLOB. Use exactly one original label or a full-result ordinal such as `"Q:#2"`, even if projection hides or reorders that column. Label case, quoting and escapes follow the [selector example](../examples/atari/q/project.bas). The complete path must fit 255 bytes including Q: or Q1: and EOL.
3. Use `XIO 86,#1,0,1,"Q:"` to declare 256 bytes. AUX1 is the low byte and AUX2 the high byte. Supply exactly that many bytes with PUT. A byte of 155 is data. Use PUT for predictable counts because PRINT can add a terminator. A window may span many calls and transport pages. Declare another window only when the previous one is complete.
4. Use `XIO 87,#1,0,0,"Q:"` to apply all windows together. A changed row restarts at its first byte. Identical contents preserve the old cursor. Replacing with the saved baseline clears that field's pending change. Other edits remain.
5. Inspect with RAW or ordinary text, revert, or deliberately SAVE. Usual read-only, join, conflict, key, transaction and permission checks apply. Local changes to computed expressions cannot be saved.

Replacement can change storage class, including from NULL. With no windows it creates empty TEXT or BLOB. Append copies the current value including any unsaved edit. It requires matching TEXT or BLOB and rejects NULL and numbers. An append without windows changes nothing. There is no write seek. TEXT carries literal UTF-8 bytes, including split characters, embedded zero and any malformed sequences supplied by the caller. Nothing parses escapes in the PUT payload. Use BLOB for arbitrary binary data.

### Progress and recovery

After `STATUS #1,S`, immediately copy `PEEK(748)+256*PEEK(749)`. During a write this counts **bytes still owed** in the current window. Zero means you can declare another window or FINISH. It never means the field was saved. Byte 746 keeps the SQL outcome. Byte 747 keeps the result, dirty, transaction and result EOF facts. CAN_CLOSE and the read-boundary flags clear while staging. NOTE is available. CHECKCLOSE, GET, META and competing operations such as SAVE or RELOAD give 144.

The decoded total, including existing append bytes, is limited to 4096. Zero-length windows give 132. Oversized requests give 144 before input. Choose a smaller window. Both the full and projected encoded rows must fit 8192 bytes. A 4096-byte BLOB can fit staging yet fail FINISH because its hex text and framing exceed the row cap.

* If FINISH or another WRITECHUNK gives 144 while bytes are outstanding, supply the remainder or abandon. No padding is added.
* Native callers use CIO command 11 and ICBLL/H. Never offer more than the remaining length. XL OS Rev 2 reported two bytes for a three-byte PUT into a two-byte window, counting the rejected byte. Overrun, PUT outside a window or publication failure requires recovery. Do not retry from that count.
* `XIO 72,#1,2,0,"Q:"` discards **all** windows of the current stream. The preceding value, earlier unsaved edits, completed bindings and ordinary read cursor survive. CLOSE discards unsaved edits too. After unrecoverable transport loss, reopen the channel and reselect deliberately. Never assume a lost FINISH saved anything.
