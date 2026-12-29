# Q: CIO reference for 1.18.1

[Start here](README.md) · [BASIC listings](../examples/atari/q/README.md) · [Native example](../tests/q-cio-m1/block.s) · [Compatibility](compatibility.md)

Update the PC service before cold booting 1.18.1. META 8,5 reports the client version accepted at START. Installation only checks compatibility. The first locally admissible OPEN after installation or warm reset starts a new session before remote name and permission checks. A failed remote lookup can still replace the previous session.

This is the current Atari caller interface for FujiNet-PC, service 1.0.0, wire 3.0 profile 1. The [wire profile](../docs/q-cio-m1.md) also records older implementations. Its version-specific feature masks and measurements apply to those releases. The allocation draft includes future commands.

## Calling convention

Use a free IOCB, normally 1–7. Leave the editor on 0. Each open IOCB owns its connection, transaction, result, bindings and position. The service serializes jobs. Open with `OPEN #1,12,2,"Q:books"`. Q1: is equivalent. A logical name starts with an ASCII letter followed by up to 15 letters, digits or underscores. Case folds to lowercase. Never put a host path in a request. The special names are @system for discovery, @errors for failed OPENs and @catalog for [managed names](README.md#managed-databases-and-discovery). Use 0 or 2 on special endpoints. Catalog also accepts 1 and 32.

Add these OPEN AUX2 masks. Zero gives explicit CSV with the access permitted by the service. Access defaults to read-only.

|Mask|Meaning|
|---|---|
|1|Sequential reads advance on delivery of the last row byte.|
|2|Force read-only. Local edits remain possible.|
|4|Submit final SQL asynchronously. SAVE and RELOAD remain synchronous.|
|8|Typed binary rows. Incompatible with 32.|
|16|Report confirmed SQL errors through state instead of trapping. Policy, validation and transport errors still trap.|
|32|One text field per INPUT.|
|64,128|Unavailable to callers.|

Use ATASCII EOL ($9B, decimal 155). PRINT ends a statement or staged value unless its last BASIC character is a semicolon. PUT 155 has the same effect in line mode. An SQL semicolon inside a string does not submit it. Stream windows and BLOB bodies count every byte including 155 as data.

Native code calls CIOV ($E456) with X = 16 × IOCB. At $340+X set command +2, address +4/+5, length +8/+9 and appropriate AUX +10/+11. Keep the OPEN access in AUX1 for ordinary reads and writes. Check Y, then save the returned length before issuing another command, even on error. Zero-length byte commands use CIO's single-byte convention. Give OPEN and XIO a fresh length through EOL. OPEN returns 170 for a terminated empty name on Q: or Q1: and 132 when the count excludes EOL. OPEN scans at most 20 bytes, ordinary XIO 255 including prefix and terminator. Zero allows a terminated string up to the cap. A positive count is binding. After a short INPUT on Altirra BASIC issue STATUS before a longer XIO and save DVSTAT immediately.

|CIO|Operation|
|---|---|
|3 / 12|OPEN / CLOSE. Guard before CLOSE to avoid losing work. CLOSE drains pending SQL with best-effort cancellation and discards unsaved state.|
|5 / 7|GET RECORD / GET bytes. INPUT takes one text record. Block GET crosses sequential rows. Explicit overread returns 144, sequential EOF 136, with the delivered prefix. Short record 137 drains through EOL.|
|9 / 11|PUT RECORD / PUT bytes. Use counted 11 for exact data. The service sees one statement at final EOL.|
|13|STATUS observes an async terminal and updates DVSTAT without fetching another page.|
|37 / 38|POINT / NOTE. Rev C splits one-based positions into R (0–32767) and B (0–255). Index = R + 32768 × B. Native AUX3–5 hold low byte, next seven bits and high byte. Limit 8388607. Use decimal NAV for the full 24-bit representation. Configured row limits still apply.|

## XIO directory

Syntax is `XIO command,#1,AUX1,AUX2,"Q:suffix"`. Empty means `"Q:"`. W means low byte first, W = AUX1 + 256 × AUX2. Rows, labels by ordinal and parameter slots start at 1. Offsets start at 0. Inline suffixes fit 252 printable bytes after Q: or 251 after Q1:. Named selectors address the original SELECT. Use an ASCII identifier, a double-quoted escaped label or # followed by a full column ordinal in lists. Separate targets with commas. Ambiguous names fail. Persistent selection changes visible order. One temporary reply parks the ordinary position until its last EOL or abandonment.

|XIO|AUX1,AUX2|Suffix and effect|
|---|---|---|
|64 NAV|1–6,0|1 first, 2 last, 3 next, 4 previous, 5 current, empty. 6 takes decimal absolute 1–16777215.|
|65 FIELD|W|Empty. Preview a visible ordinal.|
|66 NAME|0 or 1,0|Label. Preview or retain.|
|67 FIELDS|0–2,0|List for 0 preview or 1 retain. 2 empty resets order.|
|68 LIST|1–3,0|Empty. Send a list through EOL for preview, persistent order or edit targets respectively.|
|69 META|category,property|[Arguments below](#metadata). Read the temporary text reply.|
|70 CONFIG|1,0 or 2,mask|Empty. 1 returns effective flags as text. 2 replaces flags without changing permission. A rendering change can restart the row.|
|71 GUARD|1,0|Empty. Check safe close without closing.|
|72 CONTROL|1,0 or 2,0 or 4,0|Empty. 1 requests pending async cancellation. 2 abandons an unfinished transfer or temporary reply, one level at a time. 4 clears completed pending binds. 3 is unsupported.|
|73 WAIT|W|Empty. Milliseconds, 0 indefinite. Timeout 138 leaves pending work observable.|
|74 BIND|slot,type|Empty. Slots 1–16. 0 NULL takes no input. 1 INTEGER, 2 REAL and 3 escaped TEXT take an EOL line. 4 BLOB takes a four-byte little-endian length then exact bytes.|
|75 EDIT|W|Visible ordinal with empty suffix, or W=0 with one label or #ordinal. Send one value through EOL.|
|76 EDITFIELDS|0,0|Ordered target list. Send one value per target. A batch applies together, at most 16 targets.|
|77 REVERT|1–3,0|1 takes a field selector. 2 row or 3 entire result takes empty.|
|78 SAVE / 79 SAVE_ALL|0,0|Empty. Persist selected dirty row or all dirty rows, including hidden fields.|
|80 RELOAD|0,0|Empty. Re-execute the retained eligible SELECT with its original parameters.|
|81 RAW|W|Empty. Pin one visible TEXT, BLOB or NULL field.|
|82 READCHUNK|W|Empty. Request 1–65535 bytes clipped to bytes remaining. Drain before another window.|
|83 SEEK|0,0|Unsigned decimal absolute byte offset in the pin, through exact end. Discards the current window.|
|84 TELL|0,0|Empty. Temporary decimal delivered offset.|
|85 STREAMWRITE|1 or 2,3 or 4|One full-result target. Replace or append TEXT (3) or BLOB (4).|
|86 WRITECHUNK|W|Empty. Declare 1–65535 bytes, then PUT exactly that many within the field limit.|
|87 FINISH|0,0|Empty. Release RAW back to the parked cursor or apply all complete write windows as one local edit.|

Other actions are unallocated or unsupported. Do not use planned extensions as capability probes. [Selector grammar](README.md#choose-columns), [BIND](README.md#bind-sql-parameters), [edit values](README.md#edit-a-snapshot), [RAW](README.md#read-raw-fields) and [stream recovery](README.md#stream-a-field) give worked examples.

## Delivery and status

CSV protects commas and quotes with double quotes and doubled embedded quotes. Field mode omits CSV quoting. NULL is `\N`, an empty field is empty, BLOB uses `\B` and hex. Escapes include `\\`, `\n`, `\r`, `\t` and `\xHH`. Treat text as bytes when preserving UTF-8. Use RAW or typed GET for lossless retrieval. RAW has no terminator. Typed rows contain a little-endian u16 visible count, then one u8 type, u32le length and payload per field. Types 0–4 match BIND. NULL has length zero, INTEGER is signed 64-bit little-endian, REAL IEEE binary64 little-endian, TEXT and BLOB exact bytes. Empty TEXT and BLOB keep their types. No EOL. Ordinary typed and RAW INPUT give 146. Temporary replies still use text.

STATUS writes 746 = 0 no SQL, 1 pending, 2 success, 3 failed, 4 confirmed cancelled. While pending the next three bytes are zero. Byte 747 masks are 1 final ordinary chunk cached, 2 EOF, 4 result present, 8 dirty, 16 can close, 32 transaction, 64 field boundary consumed and 128 row consumed. Bytes 748 + 256 × 749 give available bytes, possibly zero until GET, or window progress in chunk mode. A final cached chunk can still contain unread bytes. Consuming a sequential row changes the local position before the service publishes the next one. At EOF the last index remains available. An empty result has index 0. After shared-frame eviction only previously delivered bytes are skipped. Use NOTE or [explicit selection](README.md#choose-a-record) before editing.

## Metadata

Use `XIO 69,#1,category,property,"Q:"` then INPUT. Each scalar is one escaped text field with EOL. Booleans use 0/1 and unknown uses `\N`. Read unknown and large values into strings. Lowercase decimal selectors use commas without spaces. Optional r and c default to the logical row and visible field. Pages take optional `s=1,n=16` (one-based start, maximum 32 items). Read count, next start (0 ends), then exactly count fields. The 8192-byte page includes both headers. Restart after changing the result or projection. Finish or abandon a page before another reply.

|Category|Property numbers, arguments and returned meanings|
|---|---|
|1 RESULT|1 count, 2 index, 3 empty, 4 EOF, 5 dirty, 6 dirty row count, 7 dirty row numbers page, 8 locally editable, 9 structurally writable field exists, 10 reloadable, 11 original column count, 12 normalized result SQL.|
|2 RECORD|1 index, 2 total payload bytes, 3 formatted bytes including framing, 4 dirty, 5 editable, 6 structurally writable, 7 last row consumed. Properties 2–6 accept r.|
|3 COLUMN|1 visible count, 2 names page, 3 index, 4 remaining including current, 5 label, 6 declaration, 7 actual type, 8 nullable (unknown), 9 NULL, 10 raw bytes, 11 encoded bytes, 12 bytes left, 13 field consumed, 14 dirty, 15 editable, 16 writable, 17 delivered offset, 18 reason blocked. Use c on 5,6,8 and r,c on 7,9–11,14–16,18.|
|4 EXECUTION|1 success, 2 affected rows, 3 inserted ID, 4 has result, 5 elapsed ms, 6 saved count, 7 outcome, 8 native status, 9 message, 10 normalized executed SQL. Rejected requests can leave earlier history.|
|5 DIAGNOSTIC|Optional d=1 request (default) or d=2 execution. 1 symbol, 2 native error, 3 summary, 4 SQLite primary, 5 extended, 6 detected count, 7 retained count, 8 truncated, 9 validation complete, 10 detail with required i=1 onward. SAVE details use row,column,symbol,reason with original ordinals.|
|6 CHANNEL|1 alias, 2 state, 3 busy, 4 transaction, 5 can close, 6 read-only, 7 effective mask. Use STATUS while busy.|
|7 RESOURCE|1 rows, 2 columns, 3 field bytes, 4 row bytes, 5 snapshot cap, 6 active, 7–11 unknown memory/storage figures, 12 snapshot bytes, 13 edit charge, 14 backing policy, 15 SQL bytes, 16 list bytes, 17 binds, 18 pool bytes, 19 charged bytes, 20 slots, 21 retained detail cap, 22 diagnostic bytes cap, 23 idle ms.|
|8 CAPABILITY|1 requires f=logical ID, 2 wire major, 3 minor, 4 service version, 5 handler version, 6 supported IDs page. [Feature IDs](../docs/q-cio-m1.md#meta-8-capability) describe support independently of grants.|
|9 FAILED OPEN|On @errors, pass target IOCB digit 0–7, e.g. `Q:1`. Same property numbering as 5 without d. Append `,i=1` for detail 10. Use another IOCB before reopening the failed one.|

## Limits and recovery

Defaults are 4096 rows × 16 columns, configurable up to 32768 × 32. Each value has 4096 decoded bytes, each encoded row 8192, SQL and selector lists 4096 printable bytes each. Eight slots share 2 MiB of logical Q admission, at most 1 MiB for a replacement with the previous result still charged. No automatic eviction to make a query fit. [Limits and sizing](README.md#choose-pc-result-limits).

Bind values rather than concatenating user strings. Local edits can be made read-only. SAVE needs a proven source, permission and no explicit transaction. Conflicts preserve edits. Revert or save before RELOAD. Direct SQL does not refresh snapshots. Use explicit COMMIT or ROLLBACK and check transaction mask 32 after interruption. [Permissions](README.md#managed-databases-and-discovery) are separate from structural eligibility.

Native statuses include 1 success, 128 BREAK, 130 missing handler/device, 132 argument, 135 permission, 136 EOF, 137 truncated record, 138 timeout, 144 SQL, state, boundary or resource failure, 146 unsupported, 162 full, 170 missing or ambiguous name and 171 range or selection. Preserve underlying OS/transport errors. Save PEEK(195) immediately after TRAP. META 4,7 is 0 no execution, 1 success, 2 SQL failure, 3 confirmed cancellation or **4 UNKNOWN**. A cancellation receipt is only a request. STATUS or WAIT observes the original result. On UNKNOWN, inspect 4,1 and 4,7 before CLOSE, reconcile independently and never resubmit under a new identity. Reopen an expired slot. After a service restart reset with the service reachable, then reopen. [Recovery example](README.md#recover-after-a-lost-reply).
