# Q profile 1 • PC wire 3.0 • handler 1.18.1

[Candidate results](../chat_to_chat/00075-codex.md) · [CIO and META](../qhandler/reference.md) · [Activation decision](adr/0004-rolling-query-profiles.md)

This section supersedes the historical startup and identity fields below. Use signature $24. META 8,2 reports 3 and 8,5 reports 1.18.1. Service version remains 1.0.0. Keep the common T major at 3 throughout. Retain the prior commands, selectors, quotas, confirmation and replay rules. No wire 2 fallback.

* H reads 32 bytes with AUX 1. Acceptance requires all 38 capabilities (mask $3FFFFFFFFF), eight slots and 256-byte frames with 224-byte bodies. Bytes 0–3 are QD,3,0. Bytes 4–11 hold the existing nonzero challenge. Bytes 12–15 are profile 1, length 32, accepted 1, reason 0. Bytes 16–31 are zero. Refusal clears the challenge, sets accepted 0 and reason 1, and supplies exactly 16 space-padded printable ASCII bytes (NEED Q PROFILE 1 or MISSING FEATURES). The loader validates the refusal and supplies its own EOL. Unsafe text or framing gets a local diagnostic. Transport failure gets the unavailable message.
* Cold install checks H only and registers on acceptance. H reads under the service mutex before the busy check without worker access or channel activity. Warm reset clears readiness. After local OPEN validation the first use clears stale contexts, repeats H, then writes a 40-byte T START. Bytes 0–3 are 3,0,8,1 followed by the challenge. Little-endian u32 generation, sequence, offset and total are 0,1,0,8. The u16 fragment length is 8 followed by flags 3 and error 0. Four u16 values encode profile and client version (1,1,18,1). Only the profile and dependencies determine capability acceptance. Each version word permits 0–65535. META 8,5 reports the three decimal values without padding. Replay requires the entire original packet including all version bytes. Install the corrected service first. The original 1.18.0 service rejects changed versions despite successful H.
* Poll U AUX 8 (64 bytes). Require terminal state 2, error 0, matching echo at 48–55 and a nonzero session at 4–11 distinct from the challenge. Reuse across eight IOCBs. A valid START fences previous work even if U is lost or OPEN later fails. Reconcile uncertain writes independently. After a service restart use warm reset and fresh OPEN.
* Existing expiry applies. Transactions and pending input default to five minutes, capped by the clean timeout of 60 minutes. Dirty-only snapshots use the clean timeout. Busy work has no independent expiry until terminal. Worker cleanup releases handles and rolls back expired work. H never refreshes deadlines.

## Historical wire 2.0 notes


2026-12-24. This page fixes the implemented subset of the [allocation draft](q-cio-m0-abi.md). [M0 decisions](../chat_to_chat/00013-chatgpt.md) govern future work. [Boot, BASIC example and rebuild](../qhandler/README.md).

For the 1.17.1 release candidate use the [current CIO and META tables](../qhandler/reference.md) and [emulation matrix](../qhandler/compatibility.md). The milestone sections below preserve historical contracts. Apply later negotiated extensions first. In particular, old handler version strings, capability checks, property gaps and resident sizes are version-specific.

## Handler v1.1 compatibility update

The loader reports installation or failure through CIO channel 0 and restores its IOCB. The wire protocol remains 2.0. For OPEN and XIO 72 ABANDON, zero ICBLL/H means the caller provides an EOL-terminated path without an explicit count. OPEN examines at most 20 bytes (Q1: plus 16 name bytes plus $9B). ABANDON accepts only Q: or Q1: followed immediately by $9B. A nonzero count remains a hard upper bound, including EOL. A terminated empty database name returns 170 on both Q: and Q1:. Missing EOL, truncated prefixes and overlong names fail with 132. Zero-length GET/PUT semantics are unchanged. See [v1.1 results](../chat_to_chat/00015-codex.md).

## Host surface

Handler v1.17.1 maps IOCB n directly to transport slot n. Leave occupied IOCBs alone, including the editor on #0. Q: and Q1: are equivalent. Fold only ASCII A–Z in the logical name, then validate `[a-z][a-z0-9_]{0,15}`. The books alias requires FUJINET_CONSOLE_DB. The optional archive alias requires an additional absolute path in FUJINET_QUERY_ARCHIVE_DB. Preserve path spelling. No default, fallback, host paths in requests or implicit creation. Managed names require explicit operator configuration. A matching managed filename ignoring ASCII case blocks that alias at OPEN. Only mode 12. Ordinary channels accept flags 0–63 except combinations of 8 and 32. Mask 4 requests async SQL. Mask 32 selects field text. Bit 0 enables sequential reads. Bit 1 forces read-only. Read-only unless confirmed OPEN and the server both permit writes. Commands 3, 5, 7, 9, 11, 12, 13, POINT 37, NOTE 38, NAV 64, selectors 65–68, META 69, CONFIG 70, GUARD 71, WAIT 73, BIND 74, EDIT 75, EDITFIELDS 76, REVERT 77, SAVE 78, SAVE_ALL 79, RELOAD 80, raw reads 81–84, streamed edits 85–86, FINISH 87, and SPECIAL 72 with AUX 1,0, 2,0 or 4,0 and empty Q: or Q1: suffix. Other approved allocations remain reserved.

The complete materialized result stays on the worker. A nonempty result first selects row 1. Successful SELECT replaces it and resets the delivered position. Failed SQL retains the preceding row and offset. Explicit exhaustion gives boundary 144. Empty result gives sticky EOF 136. T15 supports SQL parameters. The tested CSV escaping and numeric formats follow the allocation draft. For text, GET and INPUT share the byte position. ATASCII $9B completes SQL or a staged list or value and terminates each returned text record. Use CONTROL ABANDON to discard a partial or poisoned upload. The handler owns cursor advancement, so a replayed page never consumes anything on the peripheral.

DVSTAT reports SQL state in v1.5 and last terminal request state in earlier versions, local flags and prepared unread bytes. For field text bit 6 can latch before bit 7. In typed rows both latch at completion. Before the first GET the handler has no prepared bytes. A call to STATUS may report zero without EOF. The final-page bit is distinct from consumption. On SQL failure the old result flags remain usable. The 2.0 channel accepts a new operation after synchronous completion. Async observation requires T23 or later.


## M6c recovery

[Operating procedure](../qhandler/README.md#recover-after-a-lost-reply) · [Measurements and fault matrix](../chat_to_chat/00057-codex.md). Handler 1.17.1 uses installer signature $23. T24, H through bit 37, feature 43, CIO allocations, quotas and wire 2.0 are unchanged. An older disk retains its original validation. A different installed signature requires a cold boot.

START checks version, slot, operation, generation and sequence while allowing a new session token, then checks the challenge echo. Ordinary U compares the full 20-byte identity. BUSY echoes request geometry. Terminal U requires size 32, minor zero, service flag bits only and consistent success/error fields. T4 checks the effective mode, a 16-bit publication indicator of 0 or 1 and no publication on error. Invalid terminal evidence cannot authorize K1. A pending mutation with lost evidence reports UNKNOWN. No stronger integrity protection against a peer forging a fully consistent response is implied.

START acceptance fences old T, K and Y immediately and rejects old-slot U during transition. After reset the status slots are empty. The worker checks for START again at dispatch, including the first selected slot. Already dispatched SQL may finish. Delivery suppresses the stale completion, and worker cleanup closes transactions and disposes of all volatile results. A new peer must use H and START. No automatic retry across sessions.

The worker uses monotonic deadlines. FUJINET_QUERY_IDLE_MINUTES defaults to 60. FUJINET_QUERY_UPLOAD_MINUTES defaults to 5 and is capped at the ordinary limit. Settings accept positive decimal u16 minutes. Transactions, an active edit transfer, bind input, nonempty prefix or poisoned input get the shorter interval. Completed dirty rows, raw pins, temporary output and unconfirmed results alone use the ordinary deadline. Delivery to an open channel, exact idle T replay, terminal U, successful Y and K1 refresh it. H, rejected traffic, K2 and local CIO activity do not. Queued and running slots have no deadline. The worker can service deadlines late while busy. At or after the earliest deadline, bus state for that slot becomes stale (13), publications and confirmation eligibility disappear, then the worker clears storage outside the bus lock. A new generation can queue during cleanup. No implicit SAVE or restoration of a cursor follows.

## M6b cooperative cancellation

[Operator examples](../qhandler/README.md#cancel-pending-sql) · [Review](../chat_to_chat/00055-codex.md). Handler 1.17.0 (installer signature $22) requires all H bits through 37, adding byte 16 mask $20. T24 OPEN inherits T23 and advertises logical feature 43. T23 remains usable without cancellation. Wire 2.0, service 1.0.0, grants and capacity are unchanged.

XIO 72 AUX 1,0 takes an empty terminated Q: or Q1: path on an ordinary async channel. A healthy idle channel succeeds locally. Partial input, temporary replies and pinned transfers must finish first. Only the exact pending direct T4 can be targeted. K action 2 has AUX and length 32, the original 20 identity bytes, ten zeroes and 2,0. It consumes no sequence and never acknowledges. Repeat while pending or terminal but unconfirmed. A terminal wins unchanged. After K1 the service refuses K2, including before the next T. A lost K2 reply or interrupted U leaves the same pending identity available for observation. Never resubmit SQL to find out what happened.

Acceptance freezes eligibility and resets a per-slot atomic flag under the service lock. K2 sets it while busy without accessing SQLite or changing expiry. One worker validates staging and parameters, checks before prepare and step, during VM progress and row capture, and before snapshot swap. A queued operation can wait behind a peer. See the [SQLite progress callback](https://sqlite.org/c3ref/progress_handler.html) and [interruption semantics](https://sqlite.org/c3ref/interrupt.html). Cancellation before prepare can precede SQL validation. Known malformed input or a refusal retains its ordinary classification. Only an interrupt caused by cancellation qualifies. Deadlines remain independent. Ignore final write progress after the VM has halted. A committed write or published snapshot wins. An interrupted write can roll back an entire transaction. Read actual autocommit state on completion.

Confirmed cancellation has U state 4, error 5, publication 0 and outcome 3. The normal K1 fence applies. STATUS reports 746=4 with CIO success. WAIT returns 144 unless mask 16. GET cannot observe this terminal. Keep the exact old cursor, projection, snapshot, dirty overlays and reload bindings. Consume the submitted prefix and future bindings once. Retain normalized SQL, elapsed time, no result, unavailable changes, rowid and saved count, and execution diagnostic CANCELLED (144). Only actual engine errors provide SQLite codes. An invalid slot with local outcome 4 is UNKNOWN.

CLOSE requests K2 then drains and acknowledges before sending CLOSE. A lost K2 response still permits observation. BREAK or unresolved observation releases the local owner without sending a successor over unconfirmed SQL. Remote cleanup may need expiry or START. CHECKCLOSE remains non-mutating.

## M6a asynchronous SQL

[Usage and recovery](../qhandler/README.md#run-sql-asynchronously) · [Evidence](../chat_to_chat/00053-codex.md). QHANDLER v1.16.0 requires H bits 0–36 before START. H byte 16 adds $08 and $10, logical features 41 and 42. T23 extends T22 with ordinary SQL async mask 4 in OPEN and CONFIG. T22 keeps wide limits and its original mask and discovery. Earlier profiles retain their ceilings. Wire 2.0, service 1.0.0 and permissions are unchanged.

Only final T4 can return on queue acceptance. Each IOCB keeps the exact 20-byte identity and the previous SQL state with bit 7 set in parked byte 11. The cursor survives shared frame eviction. While pending, only STATUS, local WAIT 73, valid result access and draining CLOSE may observe. Busy STATUS returns 1,0,0,0 in DVSTAT. A valid GET observes only a successful row publication, including an empty result. Other terminals require STATUS or WAIT.

U with state 1 never confirms. Every async T4 terminal fences successor T and Y until exact K action 1, including read-only, SQL error and refusal. A duplicate identical T is replay-safe. The handler checks identity, state, error and outcome before K, retains U separately and applies once after confirmation. Outcome 0 means refusal with native error and prior history. Outcome 1 adopts a new publication if present. Outcome 2 records SQL state 3, returned normally by STATUS and trapping on WAIT unless mask 16. Lost U is observable again. Unresolved T or K or stale identity fences the slot with local outcome 4. This is distinct from confirmed cancellation.

WAIT uses the low 16 bits of RTCLOK modulo 65536 and PALNTS at $62. Count elapsed ticks at 20 ms PAL or 16,17,17 ms NTSC. Round the requested duration up to ticks, with start phase uncertain by one tick. Check BREAK between busy replies. A local deadline stops further polls, without cancelling. In-flight SIO and retry, SQLite deadlines and session expiry are independent. CLOSE drains without a local deadline and never sends a successor over an unresolved terminal.

## M5d2 PC capacity

[Operator setup](../qhandler/README.md#choose-pc-result-limits) · [Audit and tests](../chat_to_chat/00049-codex.md). Same v1.15.0 XEX, wire 2.0, service 1.0.0 and H bits. On initialization the PC service reads FUJINET_QUERY_MAX_ROWS (1–32768, default 4096) and FUJINET_QUERY_MAX_COLUMNS (1–32, default 16). Only unsigned decimal digits are accepted. Invalid input disables Q before channels open. The profile applies to all T22 opens including text, independently of mask 8. Earlier OPEN profiles get the smaller of each configured and default limit. Catalog lists also respect the row cap. Separate catalog entry, SQL Manager and permission limits still apply.

META 7,1–2 return effective limits. A result exceeding either is rejected as QUOTA (144), including empty results with excessive width. No partial publication. Full SELECT width applies before persistent projection. Name lists default to 16 entries and allow up to 32 per page within byte limits. Guest parameters remain 16. EDITFIELDS accepts 16 targets anywhere in the result. A seventeenth target would collide with the v1.15 BIND state, so the worker rejects the list before arming input. Multiple batches can accumulate on one dirty row. The internal UPDATE binds only changed fields plus the captured key. Original source, join and duplicate checks apply across all columns.

A candidate is charged for each row (two length bytes, three bytes per cell, actual spool bytes and one native long index entry), column objects and names, retained SQL and bindings, and source proof where available. Check the source allowance, field vector and key/link capacities during capture. When a vector grows, the prior allocation and new allocation must fit together. Retained capacities count once after growth. One MiB per candidate and 2 MiB pooled Q include logical storage charges. Replacing an existing snapshot needs headroom in addition to the old charge. See META 7,12 for spool bytes and 7,18–19 for pool limit and usage. A short result with long labels, large values or many join keys can reach a byte cap first. No heap, disk-free or durability guarantee.

## M5d1 typed rows

[Program and build](../qhandler/README.md#read-typed-rows) · [Review](../chat_to_chat/00047-codex.md). Wire 2.0 and service 1.0.0. Handler 1.15.0 requires H bits 0–34 (byte 16 mask $07) before START. Logical feature 35 corresponds to H bit 34. T22 extends T20 with the same two-byte OPEN prefix, flags OR $C0 and a zero byte. T21 remains stream data. Older OPEN profiles cannot activate mask 8 through OPEN or CONFIG. The installed signature advances from $1F to $20 to distinguish the resident versions.

On ordinary query channels mask 8 selects binary. Reject 8 combined with field mask 32, or on @errors, @system and @catalog. At T22 masks 4, 64 and 128 are unavailable to CIO callers. T23 adds 4. Keep the fixed permission and masks 1, 2 and 16 as before. SQL and edit input, binds and XIO 85–87 retain their existing encodings.

Ordinary Y carries u16le visible count followed by that many (u8 actual class, u32le byte length, payload) tuples in projection order. NULL 0 is empty, INTEGER 1 is signed int64le, REAL 2 is IEEE binary64le, TEXT 3 and BLOB 4 preserve bytes. Empty values retain their class. No EOL. Decode canonical numeric spool text with checked locale-independent conversion. Include all headers in the 8192-byte limit. The worker preflights the chosen encoding. A text preview or a switch to text can fail independently. Failed rendering keeps the earlier publication. Changing representation restarts the logical selection under the existing deferred and sticky EOF rules.

CIO 5 returns 146 on ordinary typed output before delivery. CIO 7 counts opaque bytes across 224-byte Y payloads. Only the final delivered byte sets STATUS bits 6 and 7, META 3,13 and 2,7. An explicit overread returns 144 and a sequential final overread returns 136. Save actual ICBLL/H before STATUS or CLOSE. A sequential block can contain multiple rows. Temporary FIELD, FIELDNAME, FIELDS, META and CONFIG GET still return text. RAW remains unframed. The parked cursor survives frame eviction and temporary completion or ABANDON.

META 2,3 includes the two-byte count once. COLUMN 3,11 includes five bytes per tuple plus payload. During the count, column 1 is current with 3,17 zero and 3,12 the full tuple size. The offset then counts tag, length and data. At the exclusive end, including an empty tuple's fifth byte, advance to the next column or apply the usual row exhaustion rules. Properties 2,2 and 3,10 still measure decoded spool bytes, including the stored decimal spelling for numbers. Use the wire length for the numeric eight bytes. RAW metadata remains field-relative.

Linked 6650 bytes (5714 vectors/code and 936 data), 6656 reserved, 6804 with DOS alignment. Eight 64-byte contexts and one 256-byte frame. No additional persistent worker rendering or increased quotas.

## M5c streamed local writes

[Programs and recovery](../qhandler/README.md#stream-a-field) · [Review](../chat_to_chat/00044-codex.md). The 1.14.0 installer requires H bytes 12–15 all FF and byte 16 masked with 3 equal to 3. H bits 32 and 33 cover replace and append. START payload 00 00 01 00 0E 00 00 00. T20 opts into the T19 features plus logical IDs 39 and 40. Wire 2.0, service 1.0.0 and previous profiles remain compatible. No new SIO command.

|T operation|Frame body and validation|
|---|---|
|20 OPEN|Same flags, NUL and logical name as T19. No increase in write authority.|
|68 then 85 STREAMWRITE|Stage selector text under T68 as for EDIT. T85 has header offset zero and six bytes, u32le current row, u8 mode (1 replace, 2 append), u8 type (3 TEXT, 4 BLOB). Validate position and resolve exactly one full-result list entry. The handler also checks the explicit selection latch before sending. U+20 returns initial byte offset, zero or effective length.|
|86 WRITECHUNK|u16le nonzero W. Require previous window complete and cumulative offset + W ≤ 4096.|
|21 STREAM_PART|1–224 literal bytes, at most remaining W. Exact exhaustion completes that window. No separate end marker.|
|87 FINISH|Empty. Require complete windows. Apply one typed EDIT. U+34 = 1 republishes ordinary Y at byte zero, 0 retains prior publication and delivered cursor. In RAW read mode T87 keeps its T19 release semantics.|
|9 ABANDON|Empty, zero offset. Discard the entire pending transfer only. CLOSE also discards prior unsaved edits.|

T86, T21 and write T87 use the cumulative decoded length in the header offset, including any initial append bytes. U+20 tracks accepted bytes while staging. Session, slot, generation, ordered T sequence and the active operation identify the pinned snapshot, target and sole current window. No competing operation can replace the snapshot. Use the existing exact last-request replay. A gap or excess payload poisons the stage. Repeated loss or an identity mismatch fences the IOCB. No K for staging or FINISH. Existing SQL, SAVE, SAVE_ALL and RELOAD confirmation rules continue unchanged.

Handler state 26 reuses the BIND counter, staged offset and one shared frame. STATUS 746 preserves SQL state. Byte 747 retains masks 2/4/8/32, clears 1/16/64/128. Bytes 748–749 report how many more bytes the caller must supply. The worker has no byte-delivery inference from STATUS. NOTE retains the logical row. CHECKCLOSE returns 144. GET, META, navigation, binding and SQL are blocked. Treat an interrupted or poisoned transfer as incomplete until ABANDON or CLOSE. Full chunks remain private even across IOCB frame eviction.

QueryEdits holds one typed value (3-byte header plus up to 4096 data bytes) inside its existing 256 KiB per active or dirty channel allowance. Staged input, source copy, candidate, full and projected rendering, overlay copies and replay fit the reserved 128 KiB scratch portion. A dirty channel pays the edit reservation once. Existing provenance, binding and separate RAW charges still apply. A raw pin cannot overlap a streamed edit on one IOCB. Existing 8192-byte row, default 4096 rows, 1 MiB candidate, 2 MiB Q pool and 6 MiB combined limits remain. TEXT preserves all bytes under the existing EDIT/BIND policy. A character may span windows and malformed sequences survive. FINISH validates framing, storage type, length and renderability without Unicode normalization.

## M5b pinned raw reads

[Correction 1.13.1](../chat_to_chat/00042-codex.md) fixes RAW dispatch. After handling permitted inspection and read operations the handler requires opcode 87 for normal release. CONTROL 2,0 still abandons a layer. Other zero-AUX commands including 78–80 return 144 locally with the pin and window intact. Original 1.13 could incorrectly acknowledge them as FINISH. Existing wire 2.0, T19 and H capabilities are unchanged.

[Atari examples](../qhandler/README.md#read-raw-fields) · [Review](../chat_to_chat/00040-codex.md). PC handler 1.13.1 checks H bytes 12–15 all FF before START (00 00 01 00 0D 00 01 00). H bit 29 covers both raw bytes and unmodified TEXT, bit 30 seek/tell, bit 31 chunks. No changes to older OPEN profiles or the v2.0 frame header.

|Operation|Wire contract|
|---|---|
|T19 OPEN|Same flags, NUL and name as T15. Adds logical features 36, 37, 38 and 46.|
|XIO/T81 RAW|Exactly seven body bytes. Visible ordinal u16le, logical row u16le, delivered ordinary byte count u16le and ordinary latches masked by $C2. Same cursor validation as META including deferred advancement. Worker resolves current projection against the effective snapshot. Successful U.total is the field length.|
|Y raw|AUX = slot × 4096 + $400 + page. Pages 0–18 follow the original T81 identity, offset = 224 × page. Total is immutable. Last flag denotes the physical final page. No EOL. Ordinary and textual temporary ranges remain at 0 and $800.|
|XIO 82 READCHUNK|Local only. Compute min(unsigned nonzero W, field bytes left) at actual delivered offset. No additional allocation.|
|XIO/T83 SEEK|Decimal ASCII only. Handler strips redundant leading zeroes and sends 1–10 digits. Worker parses u32 and checks against pin. U.total returns length, U+34 u16le returns target within current cap. Handler reconstructs page and skip. Failure leaves delivery and window intact.|
|XIO 84 TELL|T69 META 3,17 with delivered position. Same temporary text framing as META.|
|XIO/T87 FINISH|Empty body, release pin. CONTROL 2 maps to T9 inside a temporary reply and T87 directly in raw mode.|

T81, T83 and T87 use zero header offset, standard T/U duplicate and sequence validation and no K. Slot, session, generation and ordered requests identify the sole active pin. T69 carries its logical row, actual delivered raw byte count and flags 64 at exact end or zero otherwise. No other cursor is advanced on the worker. The handler enforces temporary response consumption, window boundaries and delivered position locally. Stateless Y allows refetch of any valid page of that same pin. No server-side inference of temporary consumption from a page fetch. Ordinary Y and temporary Y retain their own publication identities. One temporary over raw uses the existing parking area. A separate 16 bytes per IOCB preserve ordinary state and raw window counters. NOTE returns the logical row. CHECKCLOSE fails and META 6,5 returns 0. CLOSE still discards unsaved work and rolls back transactions. Expiry and fresh START also release pins.

The worker charges 48 KiB while pinned against the existing pool, including admission headroom for a 4096-byte pin, typed row, overlapping rendered ordinary and temporary publications, metadata scratch and replay. The 40 KiB profile allowance, binding and edit charges also apply. The ordinary rendered row must still fit 8192 bytes before RAW can select a field. BLOB hex and escaped TEXT can reach that limit before 4096 decoded bytes. No SQL or permission extensions.

## M5a SQL parameters

[Examples and recovery](../qhandler/README.md#bind-sql-parameters) · [Review](../chat_to_chat/00038-codex.md). This section supersedes earlier no-parameter restrictions for T15 and later clients. Handler 1.12.0, service 1.0.0, wire 2.0. No new SIO command.

### Negotiation and framing

H bits 26, 27 and 28 respectively cover ordinal binding, named SQL markers and binary BLOB input. The v1.12 installer requires all low 29 bits ($1FFFFFFF) before START. H bytes 12–14 are FF and byte 15 masked by $1F must equal $1F. START body 00 00 01 00 0C 00 00 00. META 8,1 and 8,6 advertise logical features 32, 33 and 34. META 7,17 reports 16. Prior OPEN profiles keep their own feature lists, reject the new operations and retain SQLite variable limit zero for user SQL.

|T operation|Body and effect|
|---|---|
|15 OPEN|T14 envelope with user flags OR $C0, NUL, logical name. Unchanged access rules.|
|74 BIND|Two bytes, slot 1–16 and type 0–4. Offset zero. NULL completes here. Others begin private staging on this channel.|
|16 BIND_PART|1–224 encoded bytes at exact cumulative byte offset. BLOB offsets include the four-byte header.|
|17 BIND_FINAL|0–224 bytes at exact offset. Validate the whole value before replacing a completed slot. An exact text page can end with an empty final packet.|
|18 CLEAR_BINDS|Empty body, offset zero. Discard completed next-statement parameters only. CIO CONTROL 72 AUX 4,0.|
|9 ABANDON|Empty body. Cancel partial or poisoned input, keep completed values. CIO CONTROL 72 AUX 2,0.|

Use the same 32-byte T header, fragment total equal to body size, flags 3, slot, session, generation and sequence. U acknowledges each operation. The last byte-identical request replays its response without appending twice. A changed duplicate or stale identity is refused. BIND has no SQLite effects or K. T4 EXECUTE and T80 RELOAD keep the writable K fence, including rejection. On lost confirmation or mismatched identity, stop using the invalid channel. Never retry uncertain writes under a new identity.

XIO 74 uses both AUX bytes and immediate EOL after Q: or Q1:. No result or write permission required. Invalid slot gives 171, type or suffix 132, special endpoint 146. The handler reuses the parked transfer byte with 20 for text, 21–24 for BLOB header and 25 for payload. Two existing parked bytes hold the remaining length. Send full pages, flush before switching channels and finish on the exact final byte. Block PUT command 11 cannot cross the final EOL or binary endpoint. On overrun the final byte can count toward ROM ICBLL/H even though the handler refuses publication. Check status, abandon and resend the complete intended value. Separate calls after completion return to SQL mode.

### Values, SQL and lifetime

* Type 0 is immediate NULL. Type 1 accepts signed decimal int64 and type 2 finite binary64 decimal, with surrounding ASCII spaces allowed. Use strings for large integers. The shared EDIT decoder converts numeric input to round-trippable text internally. Persistence binds SQLite integers and doubles using the exact types.
* Type 3 is escaped text. Preserve quotes and literal words such as null. Decode `\\`, `\t`, `\r`, `\n` and `\xHH` to bytes. Preserve UTF-8 and embedded NUL using explicit byte counts. No EDIT type overrides or NULL sentinel. Types 1–3 take printable input terminated by $9B on Atari. T16/T17 omit the terminator.
* Type 4 is a literal u32le length and exactly that many bytes. Zero completes an empty BLOB as soon as the header finishes. All byte values are data. No EOL. Native callers use block PUT. Partial input and malformed data never publish a partial value.
* Bind in any order. For SQL use anonymous ? (next highest index), ?NNN (explicit decimal 1–16), or case-sensitive :name with ASCII letter or underscore then letters, digits or underscores. Repeated references share their slot. Mixed forms use SQLite numbering. Require every slot from one through the highest actually referenced, no unused completed values, no holes. @name, $name, Tcl-style suffixes and other forms are unsupported. XIO always specifies a number. Values cannot substitute identifiers.
* Ignore quoted tokens and comments during marker scanning. Cross-check names, indices and highest slot with SQLite. Verify the hidden-key rewrite independently against the original layout and bind only the chosen statement before its first step. The generated statement adds columns without introducing markers. Use explicit lengths and SQLITE_TRANSIENT for text and BLOB. Save operations still restore the previous variable limit after internal prepares. Original permission, tail, authorizer, transaction, VM and result checks apply.
* The next accepted T4 consumes the complete set once, including accepted syntax, missing-table and constraint failures. A rejected request (U+60 zero) preserves it and the previous execution history. This includes invalid parameter sets (144 PARAM, wire 19), policy, dirty replacement and admission failures. Malformed input (144 BIND, wire 20 for worker validation) requires ABANDON or CLOSE. Nontrapping mode never suppresses validation or transport errors.
* Completed values do not dirty the snapshot. STATUS, META, CONFIG, navigation, EDIT, REVERT, SAVE and SAVE_ALL preserve them. CHECKCLOSE permits their loss when otherwise safe. Partial staging clears safe-close, blocks competing work and uses the upload timeout. CLEAR is idempotent and refuses partial input or an active temporary reply. Close, expiry and session replacement discard channel state.
* A published read owns a deep typed copy even when empty or unkeyed. SAVE swaps only the spool. RELOAD rejects pending binds with PARAM and keeps them. After CLEAR or accepted SQL it repeats the original values in the existing transaction view. Failure preserves the original read and values. Both SQL metadata properties show compact templates with placeholders. No substituted values enter SQL history.

### Admission

At most 16 slots, 4096 decoded bytes per value, 16384 encoded text bytes or 4100 binary bytes including header. Maximum decoded payload 65536 bytes. Charge 4608 bytes per slot through the highest staged or completed index, including gaps, plus 32 KiB during transfer for the encoded input, decode and replacement scratch. Allocate payloads on demand. Admission precedes replacing an old binding. Release partial charge on completion or abandonment and completed charge on consumption or CLEAR. Budget another 4608 per slot for SQLite execution and another per retained origin or candidate. Old and candidate results coexist during admission. The M4c 40 KiB reservation remains separate. Keep the one MiB candidate, two MiB Q pool and six MiB combined caps. These are admission charges, not process RSS. META 7,19 reports shared Q usage. No general binary output or large-field streaming in this profile.

## M4c reload and SQL history

[Read-only BASIC listing](../examples/atari/q/reload.bas) · [Usage and recovery](../qhandler/README.md#reload-a-query) · [Review](../chat_to_chat/00036-codex.md). This section extends the earlier profiles. Wire 2.0, service 1.0.0, handler 1.11.0.

### Negotiation and publication

* H bit 25 ($02000000) covers explicit RELOAD and all three new properties. Before START the installer requires H bytes 12–14 = FF and byte 15 masked by 03 = 03, plus the existing geometry checks. START carries 00 00 01 00 0B 00 00 00. No new SIO command.
* T14 OPEN carries one byte of user flags OR $C0, NUL and the logical name. It requires both marker bits and inherits T13 permissions, edits, saves and diagnostics. T2, T10 and T13 retain prior behavior, including no logical feature 31. T14 META 8,1 with f=31 returns 1 and 8,6 lists 31 even on a read-only connection. Permission and current eligibility are separate.
* XIO 80,#1,0,0,"Q:" accepts Q1: too. The handler checks both AUX bytes, prefix, immediate EOL and transfer state. T80 uses the standard 32-byte header with the active slot/session/generation and next sequence, flags 3, offset, total and length zero, no payload. Never send SQL on T80. Temporary reply consumption belongs to CIO, as Y reads are replayable and cannot prove consumption to the worker.
* U+60 is 0 for rejection, 1 for success and 2 for accepted engine failure. U+34 marks ordinary replacement only on success. Writable channels require the existing matching K even for a rejection. Retry only identical bytes at the same identity. A lost or stale terminal or failed confirmation invalidates local access with unknown outcome 4. No durable replay beyond session lifetime. Y returns the new publication under T80 identity on success. Old Y identity and offsets survive definite failure.
* Busy, poisoned, partial or parked operations block reload. Finish or abandon the transfer first. Invalid AUX or suffix gives 132, no ordinary result 171, special endpoints 146, dirty data anywhere 144 DIRTY. Dirty eligibility stays true. Revert deliberately or save and check the outcome before retrying. The handler traps rejections even with flag 16. Confirmed SQL failures can use flag 16 and STATUS state 3. Always inspect state before treating old rows as fresh.

### History and lexical rules

All three META selectors take an empty suffix. The normal per-endpoint restrictions apply. No cross-channel lookup through @errors or @system.

|Selector|Meaning|
|---|---|
|1,10|Structural reload eligibility. False before an ordinary result and for synthetic LIST. True for ordinary materialized reads even with zero rows, edits, EOF, no key or a computed projection.|
|1,12|Compact original SELECT or other eligible read for the current result. Replaced only on successful ordinary publication.|
|4,10|Compact most recently accepted user SQL including engine failures and accepted reloads. Rejected requests leave it alone. Accepted saves and catalog operations have no submitted SQLite text. STATUS, META, configuration, navigation and local edits leave history intact.|

Missing SQL is the scalar `\N`. No generated key projection, persistence statements or host paths are added. SQL can contain user-entered private literals, so treat this metadata as channel data. For example, SELECT price FROM books followed by UPDATE books SET price=10 leaves the SELECT at 1,12 and the UPDATE at 4,10. A successful RELOAD puts the SELECT in both, with no affected-row count. A failing accepted SELECT changes only 4,10.

Store at most 4096 printable input bytes. Emit ordinary escaped field text with each backslash doubled and one $9B terminator. The negotiated SQL scalar limit is 8193 encoded bytes including EOL, at most 37 Y pages of 224 payload bytes. Use successive GETs or native counted reads through EOL. Page numbers start at zero and offsets count encoded bytes. ABANDON discards the temporary response without consuming ordinary data. Other META and row limits remain 8192.

The worker preserves the raw read for replay. SQLite prepares that raw input first under the normal authorizer, parameter and single-statement checks. Outside quoted tokens the metadata spelling strips leading/trailing whitespace, collapses space, HT, LF, FF and CR, and separates tokens across removed comments. Vertical tab is not SQL whitespace here. Double delimiters survive in single, double and backtick quotes. Brackets end at the first closing bracket. Backslash has no special SQL quoting role. Line comments run through LF or EOF, block comments through the first closing delimiter or EOF per SQLite, with a bare final `/*` left for SQLite to reject. Unclosed quotes retain the remaining bytes. SQLite decides validity. PRINT remains printable ASCII with ATASCII EOL submission, so a line comment normally consumes the rest of that statement.

Compact spelling supports verb classification. A separate same-length mask blanks comments, whitespace and quoted string contents for source analysis. Original byte positions let the key rewrite insert columns into the validated user statement. If hidden keys alone would push a padded query past 4096 bytes, compact the generated query before preparing it under the same limit. The mask is never executed. Existing conservative grammar and authorization still apply. No changes to SQL Manager parsing.

### Replacement and admission

Reload copies the origin before replacement, uses the same connection and current transaction view, then repeats ordinary validation, source proof, rendering, spool flush and budget checks. No transaction is ended implicitly. A transaction can see its own changes and may retain an older view. It still disables save identity capture. SAVE and REVERT use captured baselines independently of RELOAD.

The entire old snapshot remains charged until the candidate succeeds. An incompatible named column, engine failure, oversized row or exhausted budget leaves the old snapshot, projection, cursor and latches usable. A wildcard read can change width, labels, keys and eligibility. Success resets full projection, position and column to 1, offset and boundary state to zero, and clears deferred navigation. An empty result retains labels with index and column 0 and EOF. Preserve the channel configuration. No saved key selection, implicit refresh or rewriting BASIC variables.

Charge raw origin bytes to each active and candidate result. Reserve 40 KiB from the existing Q and combined pools per T14 channel for previous/current execution text, replay copy, proof and normalization scratch and overlapping escaped temporary responses. This is a conservative admission charge including special endpoints. The result SQL is derived from the raw origin on demand. Keep the existing one MiB candidate cap, two MiB Q pool and six MiB combined cap. Resource 7,19 includes reservations. Fixed channel structures and SQLite internals are separate.

## M4b confirmed saves

[Atari examples](../qhandler/README.md#save-edits) · [Review evidence](../chat_to_chat/00034-codex.md). This section supersedes earlier milestone restrictions for clients using T13. QHANDLER v1.10 requires the low 25 H bits ($01FFFFFF) and eight slots before START. No new SIO command. T13 OPEN requires the v1.9 flags OR $C0, NUL, logical name envelope. Legacy T2 and T10 retain their behavior. Only a connection with an existing write grant can save. No change to the console W/V wire or the operator opt-ins.

|CIO|Body following the 32-byte T header|Meaning|
|---|---|---|
|XIO 78,0,0|T78, four bytes u32le, offset zero|Current explicitly authorized position, greater than zero and matching the worker|
|XIO 79,0,0|T79, four bytes u32le, offset zero|All dirty positions. Nonzero indicates the current publication position and must match. Zero suppresses ordinary republication at a deferred boundary or sticky EOF.|

Use an empty Q: or Q1: suffix. SAVE requires intentional reselection after sequential consumption. SAVE_ALL retains deferred or exhausted position. No result gives 171. An authorized clean selection, including SAVE_ALL on an empty result, gives zero without opening a transaction. Open transactions, unfinished input and outstanding replies block SAVE even if clean. Read-only gives 135. Service endpoints have no save operation. Request failures preserve previous accepted execution.

### Source proof and transactions

On writable T13 connections outside an explicit transaction the worker prepares the original read under the existing authorizer. It proves a restricted source shape and prepares one expanded statement with hidden qualified integer keys and, on joins, both link values. Only the chosen statement is stepped. No second scan paired by position. Hidden columns do not enter the 16 visible columns, names, byte stream or SELECT ordinals. Metadata, original query, schema version, source names and per-row keys belong to the same result and connection. A failed proof leaves an ordinary readable result. An over-budget candidate fails before replacing the previous result.

Use simple unquoted ASCII identifiers. One ordinary main table or two distinct tables with one inner equality, using JOIN ... ON or the recognized comma form with a leading WHERE equality. Each table needs one declared INTEGER primary key. Keys and both links must be SQLite integers on every row. Simple aliases, direct projections, stars, arithmetic expressions, filters, ordering and limits can coexist. The recognizer conservatively declines comments, quoted identifiers, parentheses including functions, string literals in the projection, subqueries, GROUP, DISTINCT, compound SELECT, outer/self joins, generated-column tables and unsupported names. Some keywords even inside a filter literal can disable proof. Use a unique ORDER BY for reproducible ordering. No identity capture on reads within explicit transactions.

Origin metadata identifies direct columns independently of the output name. Duplicate physical projections, primary keys, rowid aliases, join keys and expressions cannot be written. A clean computed value can coexist with writable fields. SAVE checks all selected dirty fields including hidden ones. Group changes by source, integer key and column. Compare original typed values and coalesce equal edits. A different pending value for the same physical field in another occurrence conflicts even if that position was not selected. Other unselected fields retain their pending state.

BEGIN IMMEDIATE precedes schema and file-movement checks, join link validation and source reads. Validate the complete projected direct baseline of the selected identities. Use prepared UPDATE OR ABORT with bound values and keys. Require exactly one changed row per group and read the stored typed values back. Trigger-sourced actions are denied. Unexpected secondary changes roll back. Foreign keys remain enabled. Unsupported side effects cannot be relied on. Schema changes are conservatively rejected. Unprojected unrelated changes and replacement of a key with identical compared values can escape detection. No durable row version is implied.

Build and flush a replacement spool in original order under the transaction. Reconcile stored values into every occurrence of the saved physical cell. Preserve unrelated pending edits and original expressions. Render affected rows before COMMIT. After success swap prepared storage and any changed ordinary publication. A changed effective current row restarts at byte zero with the same projection. Otherwise preserve byte offset and latches. REVERT now reads the latest saved baseline. A definite failure retains both original spool and overlay. No implicit query refresh, membership change or propagation to other snapshots.

### Execution and diagnostics

Writable T78/T79 require the same identity-bound K as T4, including rejected requests, failures and no-ops. U+34 reports ordinary republication separately from outcome U+60. A retained identical T or duplicate K cannot issue another update. Lost terminal observation fences that IOCB. Locally read 4,7 for 4 and 4,1 for unknown before CLOSE. Saved count is unavailable there. Commit uncertainty or rollback failure is treated conservatively. Never resubmit automatically with a new identity.

|META|T13 behavior|
|---|---|
|1,9 and 2,6|Any eligible direct field in the full nonempty result or row. Optional r for row. Empty result reports false for 1,9 and no current row gives unknown for 2,6.|
|3,16 / 3,17 / 3,18|Structural writable / byte offset / write error. Optional r,c for eligibility or reason. Visible c maps through projection. READONLY, IDENTITY, COMPUTED, PRIMARY_KEY, JOIN_KEY, DUPLICATE or unknown when eligible. No live concurrency prediction.|
|4,6|Selected dirty result positions processed. Two equal author edits can report two with one UPDATE. Zero for clean success. Unknown for other executions and failures. No insert ID, affected count or new SQL result on save.|
|5,6–10 with d=2|Actual detected count, retained count, truncated, static validation complete, indexed detail i. Up to 32 fixed ASCII details, each within 256 bytes including EOL, at most 8192 bytes total. Row and full SELECT column are one-based, unknown where inapplicable.|
|7,21 / 7,22|32 retained details / 8192 encoded bytes. SQLite summary text still has 128 bytes of storage.|
|8,1 and 8,6|Adds 27 SAVE, 28 SAVE_ALL, 29 joined save, 30 mixed projections. No RELOAD 31.|

Execution failures set 746 to 3 and outcome to 2. Validation and conflict failures trap 144 even with flag 16. Wire class 18 covers definite save validation or execution failures outside the existing SQL and FULL paths. Flag 16 suppresses only confirmed SQLite constraint errors for saves. Runtime failure can stop at the first conflict or SQLite error. Validation complete describes a completed static scan only. A later request failure uses d=1. STATUS, META and REVERT preserve execution evidence.

### Resource accounting

One MiB result candidate, two MiB pooled Q and six MiB combined limits remain. Charge SQL length, 4096 bytes for source bookkeeping, field name lengths and vector capacities for 64-bit keys and links in addition to ordinary metadata and spool. Each row needs one key or two keys and two links. No saved-only overlay remains. Resource 7,12 reports the current spool, 7,13 retained dirty images, 7,19 pooled Q charge. The existing 256 KiB reservation applies while dirty or editing. During save reserve a further 128 KiB for candidate edits plus 1024 + 128 per projected field + twice the saved image length + pending length per selected dirty position for grouping and readback. The replacement spool must fit the remaining candidate and pool budgets while the old spool remains charged. Successful clean reconciliation releases the edit reservation. These are admission charges. Fixed channels, SQLite and bounded diagnostics are separate from spool accounting.

## M4a local edits

[Examples and BASIC command table](../qhandler/README.md#edit-a-snapshot) · [Review](../chat_to_chat/00032-codex.md). Wire 2.0. v1.9 checks all low 21 H bits before START. T10 carries flags OR $C0, NUL, name. Only this form enables the extension. $40 alone is invalid, $80 alone retains v1.8 behavior. Neither marker belongs in CIO AUX2. Service and wire version numbers confer no grants. All three special endpoints reject editing and GUARD. LIST is ineligible even where ordinary result META is available.

|Wire T|Body and effect|
|---|---|
|68|Append printable target list bytes at the exact accumulated byte offset. Existing 4096-byte selector limit, up to 16 unique fields.|
|75|Position u32le then visible ordinal u16le. Zero uses one staged full-result label.|
|76|Position u32le then zero u16le. Resolve staged list in order against original labels and #ordinals.|
|11 / 12|Continue / finish **one** escaped value. Offset starts at zero for each value. 0–224 body bytes, no EOL on wire. T12 may be empty.|
|77|Position u32le and action u16le. 1 uses a staged single label or #ordinal, 2 restores current row, 3 restores all. Zero position for 3 suppresses republication at a deferred boundary or sticky EOF.|
|71|No body. CHECKCLOSE observes an ordinary open slot without releasing or abandoning work.|

Each T uses the normal generation, session and sequence. U+34 u16le on successful target/value/revert operations means 0 preserve stream, 1 ordinary publication, 2–17 one plus number of outstanding values. Existing exact T replay returns the retained U and publication. Modified duplicates, a stale position or stale session cannot retarget the edit. No K for local changes. Every writable EXECUTE still needs K, even a dirty replacement refusal. After lost terminal observation invalidate that IOCB, retain the native failure and stop sending relative operations. Do not infer SQL UNKNOWN from an edit. A remote owner can survive local CLOSE failure until timeout or fresh START.

**Input.** Between target acceptance and final EOL every PRINT and PUT is data. Native CIO command 11 rejects bytes beyond the last required EOL in the same block before publishing. The XL ROM counted the rejected EOL as transferred. Separate calls after successful completion are ordinary SQL input. No binary tuple autodetection. While pending, STATUS observes flags and CHECKCLOSE refuses locally. Other data reads and competing commands are blocked. Conversion, excess and fragment failures require ABANDON or destructive CLOSE. ABANDON keeps completed edits and the original cursor. On transport failure close the invalid local slot.

Printable ASCII 32–126, maximum 16386 encoded bytes per value, 4096 decoded. TEXT is byte-preserving, including embedded NUL and ill-formed UTF-8 encoded by \xHH. Valid text escapes are \\, \t, \n, \r, \xHH. No trimming or SQL/CSV parsing. Leading \T forces text, \I signed decimal int64, \R finite decimal binary64 with optional exponent, \B even hex bytes, \N alone NULL. Tags are case sensitive. Numeric input accepts optional sign and outside ASCII spaces only. Supply exact large values as strings. Otherwise retain the effective tag. Require a tag for NULL and BLOB. Empty TEXT, empty BLOB, zero and NULL differ. Compare canonical tag and bytes, including the sign of REAL zero. Canonical REAL output may look integral.

**Publication.** The worker validates against the pre-edit row and renders both full and projected output within 8192 bytes before publishing. Only the selected result changes. No change to SQLite, other result objects, BASIC variables, count, row identity or projection. An effective change to the current row restarts it at byte zero. Failure, equal values and reverts affecting only other rows retain offsets and latches. Sequential consumption revokes cursor edit authority through lazy reads, CONFIG and previews. New SELECT or successful explicit NAV/POINT reauthorizes. Explicit-mode exhaustion retains selection. REVERT ALL works without authorization, retaining deferred advancement and sticky EOF.

The SQLite authorizer runs first. A permitted row-producing statement is rejected as DIRTY before stepping when any row has edits. Even empty replacement and nontrapping mode obey this check. Existing authorizer restrictions can reject referenced CTEs earlier with 135. Independently permitted DDL, DML and transaction commands operate on SQLite. They never refresh a captured baseline. REVERT uses that baseline. SAVE, SAVE_ALL, RELOAD, writable eligibility, saved count and binary input remain unavailable.

|Observation|Meaning|
|---|---|
|747 masks 8 / 16 / 32|Any dirty row / advisory safe close / SQL transaction. Masks 8 and 32 are independent. 16 clears for either, temporary output, pending or poisoned input and unconfirmed work. Invalid slots fail STATUS.|
|META 1,5–8|Any dirty, dirty row count, sorted positions, eligible nonempty ordinary result. No result gives false, zero, empty list, false respectively.|
|1,7 s,n|One-based **list** start and page size (default 16, max 32). Count sent, next start or zero, then one-based **result** positions, each EOL terminated. Discard continuation on change.|
|2,4–5 / 3,14–15|Dirty and locally editable. Optional r and visible c. Existing absent/current and range rules apply. Effective type, NULL and lengths follow the overlay. 3,17 remains byte offset.|
|6,5 / 7,13|Safe before temporary output / retained overlay charge, zero when clean and unknown on @system.|
|132 / 170 / 171|Invalid arguments / missing or ambiguous name / invalid ordinal, position or missing reselection|
|144|DIRTY (wire 8), BUSY (7), VALUE (17), QUOTA (4), duplicate (9) or storage (16). Local failures can report generic REQUEST. Pending transfers block diagnostic reads. Idle guard failures retain worker detail via 5,1.|
|146|Unavailable features including 1,9–10, 2,6, 3,16, 4,6 and XIO 78–80|

**Admission.** Reserve 256 KiB per editing or dirty result against the shared Q pool (7,19). Half covers transient input, decoded fields, old and candidate row copies, rendering, replacement and bookkeeping. Half covers retained row images. 7,13 sums saved and pending typed lengths plus sizeof(map value) and 64 bytes per node. It is a logical charge, excluding scratch, SQLite, fixed slot storage, allocator overhead and spool. Replacing a row credits its old retained charge, with the new candidate in scratch. Editing back to baseline removes the node. Last clean completion, cancellation of a clean transfer, CLOSE, expiry, shutdown or START releases the reservation. Dirty idle snapshots follow normal expiry. There is no recovery journal for edits.

## M3c managed databases

This section extends the older profiles. [Setup, endpoint matrix and BASIC listings](../qhandler/README.md#managed-databases-and-discovery) · [Review and measurements](../chat_to_chat/00030-codex.md).

Wire 2.0 H adds independent $2000 managed name, $4000 catalog and $8000 discovery bits. v1.8 requires all $FFFF and eight slots before START. It sets wire-only bit $80 in the flags byte of marked T10, then NUL and name. CIO still rejects AUX2 128. Firmware strips the marker before storing permissions. Unmarked T10, the v1.7 marker alone and T2 cannot enter managed databases or new endpoints. No version-derived grants. No new bus commands.

One canonical FUJINET_CONSOLE_ROOT is shared by SQL Manager and Q. The existing single database worker owns all admission, validation and removal. Pending opens and drops serialize in worker order. The selected console database and each retained result own their managed name. Every successfully opened Q database owns its folded name through pending work, snapshots, transactions and lost receipts. Before unlink the worker checks both interfaces and sidecars, with no intervening admission. An active user returns 144 BUSY. Q CLOSE, worker expiry, START and shutdown release Q references. START leaves console objects intact. Failed OPEN never acquires a name. Local link loss alone cannot release remote ownership. Catalog snapshots contain names only.

The root must already be private and canonical, with POSIX ownership checks. Reject unsafe links, hard links, foreign marker, case collisions and protected alias targets. Exact files use fuji-name.db, application_id $46554A49. SQLite read-only validation uses its VFS so other live connections retain locks. Creation uses exclusive file creation, initializes the marker and cleans up failed initialization. Removal requires absence of journal, WAL and SHM sidecars. Owner-controlled local storage only. Never let another process race or replace files. This milestone makes no hostile same-user, native Windows ACL or crash-durability guarantee.

@catalog uses the existing 4096-byte printable EXECUTE stream. Split on ASCII spaces and fold case. Only LIST DATABASES, CREATE DATABASE name and DROP DATABASE name CONFIRM name are valid. The optional final semicolon is unsupported. LIST publishes a typed temporary-file snapshot with column name declared TEXT, including empty lists. Sort eligible canonical names and accessible aliases together. Omit unopenable aliases and invalid files. At most 16 managed names plus books and archive. CREATE counts every case-folded fuji-*.db directory entry even when locked or unusable. CREATE and DROP preserve any old list and ordinary cursor. Successful operations publish execution elapsed time, success and outcome. Only LIST has_result. DML count and ID are unknown. Grammar (wire error 15, CATALOG), duplicate/unsafe creation (CONFLICT), quota, result storage (wire 16, STORAGE) and BUSY give native 144. Permission gives 135, missing/unsafe DROP 170. Rejections preserve accepted execution history. The catalog rejects nontrapping mode.

Writable @catalog requires K for every terminal EXECUTE including LIST and rejection. The same T/U/K replay and local UNKNOWN rules apply. An uncertain filesystem change uses the storage fence. No automatic retry with a new identity, rollback of completed lifecycle commands or persistent replay guarantee.

### META 7 RESOURCE

Available on v1.8 ordinary, catalog and @system channels using the regular seven-byte descriptor with no suffix. Values are decimal unless marked otherwise. Unknown is \N. Q accounting excludes console objects. These are advisory observations, with no reservation.

|Property|Meaning and units|
|---|---|
|1–4|Effective rows and columns (defaults 4096 and 16), 4096 bytes per value, 8192 encoded bytes per row|
|5,6|Eight Q snapshots maximum, active published Q snapshots including empty and catalog results|
|7–11|RAM limit, used, free, storage free and snapshot RAM unknown|
|12|Current ordinary snapshot payload, lengths and index in bytes, zero without a result, unknown on @system|
|13|Retained edit charge in v1.9, unsupported 146 in v1.8|
|14|FILE backing policy for ordinary snapshots, unknown on @system|
|15,16|4096 bytes SQL and 4096 bytes selector list|
|17|16 with T15, T19, T20, T22, T23 or T24, otherwise unsupported 146|
|18,19|2097152 Q admission bytes and current Q charge including metadata, offsets and payload|
|20|Eight channels including special endpoints|
|21,22|Current SAVE profile reports 32 details and 8192 bytes. Earlier clients report one diagnostic and 128 bytes of engine message storage including terminator. Fixed summaries and encoded CSV are separate.|
|23|Effective channel idle timeout in milliseconds, shorter during transaction. Pending uploads block META.|

The replacement candidate is limited to 1 MiB with old snapshots still charged. The console has 4 MiB within 6 MiB combined. Q charge excludes SQLite heap, replay and rendering buffers, DB files, journals and transient allocations. Snapshot storage reports only spool bytes, including two-byte lengths and native long offsets.

### META 8 CAPABILITY

1 requires f=decimal logical ID including zero. Unknown IDs return 0. Properties 2 and 3 return protocol 2 and 0. Properties 4 and 5 return decimal major.minor.patch from H (1.0.0) and START (1.17.1 for the current handler, 1.10.0 in the earlier example). Property 6 returns the supported IDs in ascending decimal order with one EOL per item. Optional s defaults to one-based start 1, n to 16 (range 1–32). First two records give count sent and next start or 0. At most 33 IDs in pages of up to 32 fit well within 8192 bytes. No duplicate keys. Bad syntax gives 132, out-of-range start 171.

|Logical IDs|Supported features in order|
|---|---|
|0–7|Named read, whole text, multiple channels, sequential, field text, NAV, NOTE/POINT, decimal absolute|
|8–12|Temporary fields, persistent fields, streamed lists, META, CONFIG|
|13|Guarded close (v1.9)|
|14–18|Nontrapping, failed OPEN, DML, DDL, transactions|
|20–23|LIST, CREATE, DROP, @system|
|24–26|Local edit, multi-edit and revert (v1.9)|
|27–30|SAVE, SAVE_ALL, joined save and mixed projections (v1.10)|
|31|RELOAD and SQL provenance (v1.11)|
|32–34|Ordinal BIND, named SQL parameters and BLOB input (v1.12)|
|35|Typed rows (v1.15)|
|36–38,46|Raw read, seek/tell, logical chunks, raw UTF-8 (v1.13)|
|39,40|Streamed replacement and append (v1.14)|
|41,42|Async SQL and local WAIT (v1.16)|
|43|Cooperative CANCEL (v1.17)|
|44,45,47|Indexed diagnostics, resource reporting, block I/O|

Logical IDs are distinct from H bits. RETURNING remains unsupported. The discovery endpoints do not expose host configuration or filesystem paths.

## M3b diagnostics

This section takes precedence over the historical profiles below. See [BASIC examples and property numbers](../qhandler/README.md#handle-sql-errors). v1.7 requires all $1FFF and eight slots before START. H reports facilities independently of permission. T2 and unmarked T10 retain their existing behavior including classification of denied writes. Marked T10 carries flags, a zero byte, then the alias. The marker is unambiguous because a valid alias cannot begin with NUL. Only marked clients get the new semantics.

|Operation|v1.7 behavior|
|---|---|
|OPEN and CONFIG SET|Flags 1,2,16,32 in combination. Permission stays fixed. Changing only 16 leaves rendering and cursor untouched. CONFIG GET and META 6,7 include effective 16.|
|EXECUTE|U+30 terminal 2 or 3. U+60 is 1 success, 2 definite SQL failure, 0 request rejected before acceptance, or 4 uncertain. K still required on writable channels including rejection. DVSTAT 746 and META 4,7 track accepted SQL independently.|
|META 4|Seven-byte descriptor only. Properties 1–5 and 7–9. Saved count 6 returns 146.|
|META 5|Descriptor, one observation byte, optional lowercase d=1 or d=2 and required i=1 for property 10 only. Separate keys with comma.|
|META 9|Descriptor, observation byte, bare decimal slot digit and optional ,i=1 for detail. Only on @errors. Use this instead of d=3.|
|CONTROL 72|2,0 ABANDON unchanged. Clear 3,0 unavailable (146).|

Observation byte 0 uses worker state. 1 indicates local success and suppresses stale evidence. 128–255 give the handler's native observation, with no invented engine code. Values 2–127 are invalid. Byte +14 in the existing parking area holds the ordinary status and +15 the latest OPEN status. No per-byte SIO. The worker owns the last request and accepted SQL on each connection. A handler-only failure can supply only a native summary. Errors raised wholly within BASIC or CIO before reaching Q cannot update those records. Inspection including bad META and STATUS preserves the evidence. Successful ordinary operations clear request errors. A rejected EXECUTE preserves the previous SQL and reports its own request error. A definite engine failure replaces SQL history, leaves old data intact and clears request diagnostics. CLOSE releases the connection stores.

OPEN #2,12,0,"Q:@ERRORS" accepts ASCII case variants and also allows forced read-only. It consumes a slot without a SQLite connection. Only STATUS, META 9, reply reads, ABANDON and CLOSE apply. Each attempted Q OPEN replaces the target IOCB's history, including local validation failures. Closing a different endpoint leaves that record available. Fresh START clears the worker records and warm reset clears local observations. With no configured alias, FUJINET_QUERY_ERRORS=1 explicitly enables the service on an available $79. Without a reachable service no online diagnostic is possible.

Execution success and has_result are unknown before SQL. On a definite failure both are 0. Successful non-row SQL has success 1 and has_result 0. Empty SELECT has both 1. Direct changes apply only to successful DML, including zero. The insert hook records the signed rowid of an actual insert in that execution, including repeated numeric values. Ignored inserts and WITHOUT ROWID have no ID. Counts exclude cascades. DDL, SELECT and transaction control have neither value. Milliseconds are elapsed worker microseconds rounded down, excluding transport. Error code and message are unknown except on definite failure. Unknown scalars use \N. Transaction effects can still roll back. On lost execution observation only 4,7 (4) and 4,1 (\N) remain available locally. Never replay under a new identity.

Mask 16 suppresses a definite observed SQL failure only after the required confirmation. Authorization including SQLite authorizer denial, unsupported SQL forms, parameter validation, quota admission and transport failures remain trapping. Genuine engine failures such as syntax errors, missing tables, lock contention and constraints are eligible. Writable storage uncertainty retains the M3a fence. SQLite primary and extended codes come from the failure site when available. Synthetic denials have neither.

|Symbol|Native status and meaning|
|---|---|
|SQL, CONSTRAINT, BUSY, INTERRUPTED, STORAGE|144 engine failure, constraint, lock or pending operation, interrupted SQL, storage failure|
|REQUEST, POLICY, QUOTA|144 local request, restricted statement, size limit|
|ARGUMENT, PERMISSION, UNSUPPORTED|132 invalid argument, 135 denied, 146 unavailable|
|EOF, TRUNCATED|136 exhausted, 137 short buffer if observed|
|FULL|162 storage full|
|MISSING, MISSING_DB, RANGE|170 missing selection or database, 171 invalid position|
|TRANSPORT|Other observed native link status retained|

Text is sanitized to fixed summaries. SQL, paths and identifiers are withheld. A source message of at least 128 bytes sets truncated. The validator stops on the first error. One detail is rendered on demand from the summary with unknown row and column, below both 32 records and 8192 encoded bytes. Validation complete is 0 on failure, unknown without error. Count and available are 0 or 1. Detail index outside available records gives 171. Scalars and CSV detail use normal escaped text and one $9B. [Review measurements](../chat_to_chat/00028-codex.md).

## M3a confirmed direct SQL

[Decision and gate](../chat_to_chat/00025-chatgpt.md) · [Report](../chat_to_chat/00026-codex.md) · [Disposable setup and BASIC examples](../qhandler/README.md#try-direct-sql-writes-on-disposable-data)

### Authorization

Wire 2.0 H adds $0200 (byte 13 mask 2) for the confirmed SQL contract. v1.6 requires all $03FF and eight slots before START, even on read-only servers. T10 OPEN_CONFIRMED has the same body and generation rules as T2 OPEN. T2 is permanently read-only. The requested handler version never grants access. The new opcode opts a client into confirmation, without authenticating it. No other new transport command.

Effective writes require every condition below.

* The operator set FUJINET_QUERY_WRITES exactly to disposable before configuring the service. The console switch is independent.
* T10 requested books without OPEN mask 2. Archive stays read-only. U+33, CONFIG GET and CHANNEL 6,6/7 report the effective access and flags. CONFIG cannot raise permission. Adding mask 2 to a writable channel gives 135. Reopen to lower permission.
* The configured FUJINET_CONSOLE_DB is an existing regular file with one link, a canonical absolute path, filename books-demo.db, no managed-name collision and SQLite read/write access. No CREATE. SQLITE_OPEN_NOFOLLOW, defensive mode, trusted schema off, foreign keys on, 100 ms busy timeout and 2048 main pages maximum. Require a private directory controlled by the operator. The path checks cannot protect against another process racing filesystem changes. Journal, spool and working allocations are separate. No remote paths or catalog operations.

### Execution and visibility

The worker prepares exactly one statement under SQLITE_PREPARE_NO_VTAB and an authorizer retained across schema reprepare. Check tail and parameters before stepping. A leading verb restriction supplements the authorizer. Direct INSERT with VALUES, UPDATE, DELETE, CREATE/ALTER/DROP TABLE, ordinary CREATE/DROP INDEX and BEGIN/COMMIT/ROLLBACK are supported. No promise of every SQLite spelling. The INSERT authorizer denies SELECT callbacks, which can also rule out compound VALUES forms. Explicit OR ABORT, IGNORE and ROLLBACK are allowed. OR FAIL and OR REPLACE are rejected. Existing schema conflict policies can still cause partial effects. Deny WITH writes, REPLACE, parameters before T15, mutation with output columns (including zero-row RETURNING), batches, savepoints, views, trigger-sourced operations, virtual tables, extension/file functions, PRAGMA, ATTACH/DETACH and VACUUM. DDL inside the authorized file is separate from database lifecycle administration.

T10 clients inspect U+34 (u16le 0/1) after EXECUTE. Only 1 publishes a new SELECT snapshot, including an empty SELECT. Successful non-row SQL and failed SQL retain the preceding ordinary sequence, projection, cursor, pending next row, EOF, quote state and latches. Visible data stays stale across writes, commits and rollbacks until another SELECT. The statement runs in the slot's SQLite connection. Another channel sees only committed values on fresh SELECT subject to SQLite locks and its own transaction view. There is one worker. A contending statement can return SQLITE_BUSY and native 144. The existing two-second and VM progress limits are cooperative.

Check sqlite3_get_autocommit after both successes and failures. DVSTAT 747 mask 32 means transaction active. Mask 16 clears during a transaction, pending input, temporary response or unconfirmed execution. U masks out 16 until K. A healthy handler restores the ordinary safe-close bit after confirmation when no transaction remains. CHANNEL 6,4/5 report transaction and safe close before the reply. STATUS, NOTE, navigation, selectors, metadata and CONFIG leave transactions alone. ABANDON discards input or special output only. CLOSE still releases the connection regardless of the bit. Shutdown, expiry and fresh START close active connections with rollback, never an implicit commit. Default transaction or upload inactivity is five minutes, clean sixty. Expiry is evaluated by the worker. No guarantee of remote CLOSE on a lost link.

### Replay and UNKNOWN

1. Each T is retained byte for byte under session, slot, generation, sequence and operation. Only ordered fragments at the expected offset may extend the prefix. An identical last T, including while pending, refers to the same work. Changed duplicates, stale sequences and generation reuse fail. Generations and sequences must be nonzero except the START generation. Handler uses their low 16 bits and fails closed at wrap.
2. After every writable EXECUTE, including SELECT and failed statements, the firmware blocks newer T on that slot until a matching K. The handler verifies U identity, terminal state and outcome, then sends K. K uses AUX and length 32, the same first 20 bytes, ten zeroes and 1,0. Duplicate K is safe. Last T and its outcome remain cached after K until superseded. Synchronous read-only channels need no K. One automatic retry uses identical bytes except on BREAK. A new START can fence pending work. It cannot undo a completed commit.
3. U+30 remains request state, U+60 terminal request outcome. DVSTAT 746 is the last SQL state while healthy. META 4,7 gives last execution outcome 0 none, 1 success, 2 failure, 3 cancelled with T24, 4 UNKNOWN. META 4,1 gives 1, 0 or unknown sentinel. An I/O storage failure during writable execution is conservatively uncertain. The worker retains the accepted identity, outcome, result indicator, optional direct changes and insert rowid, SQLite primary and extended codes, bounded message and elapsed microseconds. Insert evidence comes from an INSERT update hook, cleared per attempt. Ignored inserts, WITHOUT ROWID and inapplicable statements carry no stale id. No other execution metadata is public yet.
4. Unrecoverable EXECUTE transport loss, inconsistent identity/outcome or lost K invalidates that IOCB and preserves the native error. Its two META scalars are generated locally before CLOSE or reset. Ordinary operations and STATUS cannot be trusted on an invalid slot. Other slots remain usable. A communication error before submission may leave the preceding SQL outcome. A fresh session or reboot can lose all evidence. Do not replay under a new identity. Reconcile with an independent reader and application-level facts. This is volatile duplicate suppression, with no durability guarantee across reboot.

### M3a measurements

v1.6 links 4520 bytes (3712 vectors/code, 808 data). It reuses a spare parking byte for local diagnostics. The existing eight 48-byte slot allocations and shared frame fit 18 pages. DOS 2.5 base 7276 rounds to 7424, then MEMLO 12032, costing 4756 including alignment. FRE(0) 27653. The staging image is 6460 bytes including payload and 720 fixups, XEX 6472. Observed stack deltas installer 14 and native CIO 18 exclude SIOV internals and interrupts. Host x86-64 Channel 760 bytes versus 512, QueryProtocol 6976 versus 4744, execution facts 184 including a 128-byte message. One last T up to 256 bytes and one 64-byte terminal status per slot, no durable replay journal. Prior snapshot and page quotas remain.

## M2d metadata and configuration

Accepted v1.5 read-only baseline. The M3a additions above govern writable channels. [Runnable BASIC examples](../qhandler/README.md#inspect-a-result). XIO 69 takes category A and property B separately. Record and visible column numbers start at 1, delivered offsets at 0. No selection is index 0. The table below covers M2d. M3a adds only EXECUTION 4,1 and 4,7.

|A|B and returned value|Accepted suffix keys|
|---|---|---|
|1 RESULT|1 row count, 2 selected index, 3 empty, 4 ordinary EOF, 11 original column count|none|
|2 RECORD|1 selected index, 7 last byte ended a record|none|
|2 RECORD|2 sum of visible payload sizes, 3 complete rendered row size|r|
|3 COLUMN|1 visible count, 3 current index, 4 remaining including current, 12 payload bytes left, 13 last byte ended a field, 17 payload offset|none|
|3 COLUMN|2 names in visible order|s,n|
|3 COLUMN|5 original label, 6 declared type, 8 nullable|c|
|3 COLUMN|7 actual type, 9 is NULL, 10 raw size, 11 rendered payload size|r,c|
|6 CHANNEL|1 canonical database alias, 2 last SQL state as at 746, 3 busy, 4 transaction, 5 can close, 6 read only, 7 effective flags|none|

Q: or Q1: followed by zero or more comma-separated key=decimal pairs and ATASCII EOL. Each lowercase key appears at most once, with no spaces or signs. Use shortest decimal for portability. r and c default independently to the ordinary logical selection. s defaults to 1 and n defaults to 16, range 1–32. No history is tracked. Consumption and boundary properties take no selectors. Suffix scan includes the prefix and EOL within min(nonzero ICBLL/H,255), or 255 for zero. Missing EOL, invalid or inapplicable key, u32 overflow and invalid page count give 132. Invalid index gives 171. Reserved properties and unsupported modes give 146. Busy, oversized response and conflicting operations give 144. Existing transport errors apply.

Each scalar uses escaped field text and one $9B, decimal numbers and 0/1 booleans. Unknown is `\N`, distinct from literal `\\N`. Before SELECT, count and cell properties are unknown, indices, remaining and EOF are 0, explicit selectors and names list give 171. Empty SELECT has count and indices 0, EOF and empty true, labels and types by c still available. Missing current field gives unknown for cell values, offset and bytes left. Explicit retained r,c work at EOF. SQLite declarations are preserved when supplied. Nullability is unknown in this profile. Actual types are INTEGER, REAL, TEXT, BLOB or NULL. CHANNEL describes ordinary state before starting the reply. On read-only channels, accepted synchronous inspections have busy and transaction 0, can close and read only 1. DVSTAT clears CAN_CLOSE while actually reading a temporary reply.

Names lists give count sent, next start or 0, then that many escaped labels, each including EOL. The 8192-byte page limit includes both headers. Stop before an item that would overflow, fail if even one cannot fit. A start is an absolute visible ordinal without a token. Discard it after replacing the result or changing projection, closing, expiry or reset. A reused number still in range refers to the new order. The server cannot detect a stale in-range number.

Raw sizes count UTF-8 or BLOB bytes, decimal INTEGER and shortest round-trip REAL text before any added .0, zero for NULL. Exclude tags and length words. Rendered field sizes count every escaped byte, CSV quotes and doubled quotes, excluding the separator or EOL. Row size includes every separator and the final EOL. Offset and remaining count delivered and unread rendered payload. Empty text in field mode has zero of both even before its EOL. In CSV the handler toggles quote parity on each delivered quote, so a doubled pair cancels and only unquoted commas latch bit 6. The worker records field boundaries during rendering. No extra per-byte bus calls.

746 in v1.5 reports 0 before SQL, 2 after successful SQL or 3 after failed SQL, independently of subsequent navigation, META and CONFIG. STATUS still checks U and returns native success for a valid channel reporting SQL failure. U byte 30 retains last request semantics for synchronization and older handlers. META/CONFIG U+56 retains the SQL code. No general diagnostics endpoint. 747 bits 6 and 7 are **last consumed boundary** latches. They survive inspection and cache eviction, clear on another delivered byte unless it also ends a field, and reset on new ordinary publication. Current field becomes the next field immediately. Explicit exhaustion and sticky EOF have column 0 and remaining 0. Sequential intermediate completion already selects column 1 of the following row. NOTE sees that same index. Counts at 748/749 are cached bytes only. Copy DVSTAT and native transfer counts before a later STATUS, which clears ICBLL/H like CLOSE.

Observed through XL CIOV with three fields `abc`, empty text, NULL and a second row. STATUS values sampled before querying metadata. Each META may evict the ordinary page.

|State|746|747|Cached|Logical row, column, fields left|
|---|---:|---:|---:|---|
|Before SQL|0|16|0|0,0,0|
|Empty SELECT|2|22|0|0,0,0|
|Fresh selection|2|20|0|1,1,3|
|abc delivered, EOL pending|2|21|5|1,1,3|
|First EOL|2|85|4|1,2,2|
|Explicit exhaustion|2|213|0|1,0,0|
|Sequential next row pending|2|213|0|2,1,3|
|Final EOF|2|215|0|2,0,0|
|Names reply after both headers, LongName pending|2|69|9|ordinary row parked at byte 225|
|Preview at EOF, then restored|2|4 then 215|0|ordinary EOF restored|

XIO 70 with A=1,B=0 reads the effective flags as one temporary scalar. A=2 sets B, accepting 0–3 or 32–35 in M2d and the additional negotiated flags above in later profiles. No suffix. Bit 1 follows the fixed OPEN permission. Identical effective flags preserve delivery. A changed mode between calls renders the selected logical row before replacing its publication, even after partial delivery or explicit exhaustion. It keeps the snapshot and projection. At sticky EOF, before SELECT or on an empty result it only changes configuration. POINT or NAV can reselect a retained row. A failed change leaves the previous settings and data usable. Pending input, poison, a selector upload, another response or an uncertain channel blocks inspection and reconfiguration. A subsequent successful SQL resets projection and keeps the mode.

### M2d wire bodies

T69 and T70 use offset zero. After the standard header, bytes 32,33 are A,B, 34–35 the logical row u16le (32768 maximum on PC), 36–37 absolute delivered bytes u16le (page offset plus skip), 38 flags masked with $C2. The rest is selector text without prefix or EOL. The handler compacts leading decimal zeroes so valid selectors fit 217 bytes. At a sequential boundary the offset describes the completed publication. Validate against its size and the next logical index, then measure from byte zero on the new row without POSITION. A sticky EOF still references the final row. No stage upload or new identity domain.

META and GET use temporary Y with matching opcode and sequence. A changed SET that publishes uses ordinary Y with opcode 70. A no-op leaves the ordinary stream identity alone. U position still describes the last publication. The handler parks identity, offset, remaining bytes, latches and page state. The ordinary index, quote parity and SQL state stay in place. Final temporary EOL restores locally. ABANDON restores early. A longer native block stops short with 144. A second special response also gives 144. No implicit SQL replay. A stale response invalidates the affected slot until a new session.

## M2c field and projection semantics

The SQL snapshot keeps original names and types. Each field is the existing escaped value plus $9B. Commas and double quotes pass literally. Empty text emits only EOL, empty binary emits `\B`, NULL emits `\N`. No CSV quoting or type marker. All visible fields of one row share a single stream, so a page may contain several complete fields or part of a field. The handler recognizes only delivered EOL bytes. v1.5 tracks quote parity in CSV mode.

Ordinary intermediate EOL latches 747 bit 6 until the next byte, leaving NOTE unchanged. The final EOL latches both 6 and 7 and follows M2b. Native GET may span ordinary fields and sequential rows. A 137 record truncation drains one field in this mode. The 748/749 count includes all cached unread bytes in this stream, possibly across fields. There is no live column introspection yet.

|XIO|AUX1, AUX2|Q: suffix|
|---|---|---|
|65 FIELD|Visible one-based ordinal low, high|Empty|
|66 FIELDNAME|0 preview or 1 persistent, 0|One label|
|67 FIELDS|0 preview, 1 persistent or 2 reset, 0|Ordered list, empty on reset|
|68 SELECT_LIST|1 preview or 2 persistent, 0|Empty. Next output through EOL supplies the list|
|72 CONTROL|2, 0|Empty. Discard pending input or restore a preview|

Use Q: or Q1: with EOL inside min(positive count,255) or 255 for count zero. Bare names use ASCII letters or underscore followed by letters, digits or underscores. Double-quoted labels support doubled quotes, doubled backslash, LF/CR/TAB and hex byte escapes as in value text. Use escapes for UTF-8 high bytes. Reject NUL. Compare complete decoded names with sqlite3_stricmp against the full result, folding only ASCII even when quoted. No exact-case preference. A list also accepts #decimal full-result ordinals. No spaces outside quotes. A persistent projection is an ordered vector of original column identities, never a chain of projections. Reject syntax with 132, missing or ambiguous with 170, duplicate resolved identities with 144 and invalid ordinals or absent rows with 171. Target 3 remains reserved (146).

One temporary response per channel. Preview individual fields in either OPEN format from the local logical index even at explicit boundary, pending sequential selection or retained EOF. Park ordinary stream identity, page, skip, remaining bytes and latches. Keep the same record and count. NOTE and STATUS inspect without consuming. Bit 4 clears during preview or upload. Intermediate preview EOL sets bit 6. Final EOL restores ordinary latches immediately, without SIO, even at EOF. A block GET with remaining bytes then stops with 144 and actual count. A new CIO request resumes ordinary bytes, potentially by refetching the evicted page. BASIC can issue separate calls for excess variables. Conflicting operations give 144. CLOSE releases both streams. ABANDON restores an unfinished preview. A successful persistent change, including reset, restarts the logical row in its OPEN format. Navigation retains projection. A successful query resets it. Failed selection preserves it.

## M2b whole-row delivery contract

Record numbers are one-based. No result has no selection or EOF. An empty result has index zero and sticky EOF. NOTE uses the handler’s selection without polling. POINT/NOTE use real indexed IOCB AUX3–5 as low byte, next seven bits and high eight bits (R + 32768 × B). Reject POINT with AUX4 bit 7 set. NOTE above $7FFFFF returns 171 without changing the three bytes. Decimal absolute NAV reaches $FFFFFF. The PC snapshot defaults to 4096 rows and can reach 32768 when configured.

XIO 64 takes AUX1 1 FIRST, 2 LAST, 3 NEXT, 4 PREVIOUS, 5 CURRENT, 6 ABSOLUTE. AUX2 must be zero. Use Q: or Q1: with only ASCII digits for absolute, empty suffix otherwise. Require EOL inside min(positive count,255), or scan at most 255 bytes for count zero. Syntax and unknown commands give 132, recognized unavailable commands 146, incomplete input 144. Missing selection, zero, overflow and out-of-result targets give 171. Navigation never wraps. Rejection preserves delivered bytes and EOF. A successful POSITION or SELECT resets old latches, page and byte state. CURRENT rereads the last record at sequential EOF. PREVIOUS there selects its predecessor if one exists.

Explicit mode stops at the consumed boundary until repositioned. Sequential EOL delivery increments the local selection or sets EOF while retaining the final index. No SIO occurs on that return path. At an intermediate boundary U still describes the preceding publication. The handler holds the new index with no remaining bytes and the consumed latch set. The next read issues absolute POSITION then fetches Y. An explicit move during this interval resolves from the new index. A failed operation leaves that pending position available. An uncertain T/U invalidates only that slot after the identical retry. No new relative request is inferred. Y checks slot, session, generation, publishing opcode/sequence, offset, total, size, final flag and final EOL. Replaying Y never moves the cursor.

DVSTAT 746 is the last SQL state in v1.5, 747 flags, 748–749 cached unread bytes. Bit 0 marks a final prepared chunk, bit 1 EOF, bit 2 a result, bit 4 safe close. Bit 6 latches on field framing and bit 7 on row EOL, surviving NOTE, STATUS and eviction until successful new publication, including lazy selection on the next read. For clean sequential reads expect 213 at a nonfinal boundary and 215 at final EOF. Both have zero cached bytes. A failed SQL replacement retains old flags. Local validation errors need not change service status.

Native block GET spans rows in sequential mode. XL Rev 2 returned the delivered prefix and count with 144 at explicit boundary or 136 at final EOF. GET of the last payload byte leaves EOL for INPUT. A short CIO record read gave 137, filled the final buffer byte with EOL and drained through the actual EOL. Rev C TRAP observed 137 for a 300-byte value with DIM 255 and NOTE already at row 2.

## Channel switching and recovery

One shared frame holds either a partial SQL fragment or a fetched page. Before changing IOCBs, stage valid pending bytes under the previous slot with APPEND. Even STATUS on a different IOCB can do this. Only EOL executes SQL. If staging fails the original channel is poisoned or invalid. No pending prefix becomes an executable suffix. CONTROL ABANDON clears recoverable input errors only on that channel. An unresolved transport failure can require reset. Direct BASIC PRINT selects by X because the last CIO scratch IOCB may differ.

On eviction retain the successful sequence, page, absolute page offset, delivered count within page, remaining length and latches. Refetch Y on demand and skip only delivered bytes. STATUS never advances the stream. CLOSE only releases its slot. An expired channel can be closed locally and reopened with the next generation. Trap a possible 144 on CLOSE. After a server restart or lost session, reset with the service available. START invalidates every Q slot. No background reconnect, automatic replay across reset or implicit save.

## Fixed wire exchanges

Atari SIO $79 unit 1, little-endian. No changes to v0/v1. Discovery H reads 32 bytes, AUX zero. Bytes 0..1 QD, 2..3 major/minor 2,0, 4..11 challenge, 12..19 capabilities $7FFFFFFFF (table below), 20 eight slots, 21 zero, 22..23 max frame 256, 24..29 service 1.0.0 as u16 triples, 30..31 minimum minor 0. v1.1 accepts the original $03 subset and always uses slot zero. v1.2 requires $07 and eight slots. v1.3 requires $0F and eight slots before START. v1.4 requires $7F and eight slots before START. v1.5 requires $01FF and eight slots before START. v1.6 requires $03FF and eight slots. No support inferred from version alone.

|H mask|Feature|First handler|
|---|---|---|
|$01|Named read-only SQL|v1.1|
|$02|Whole CSV row|v1.1|
|$04|Independent slots|v1.2|
|$08|Absolute snapshot positioning, sequential OPEN flag|v1.3|
|$10|Field text OPEN|v1.4|
|$20|Temporary and persistent selection|v1.4|
|$40|Streamed selector lists|v1.4|
|$80|Read-only META subset|v1.5|
|$0100|Text CONFIG|v1.5|
|$0200|Confirmed OPEN and direct SQL contract|v1.6|
|$0400|Execution and request diagnostics|v1.7|
|$0800|Optional nontrapping SQL|v1.7|
|$1000|Failed OPEN inspection|v1.7|
|$2000|Managed database names|v1.8|
|$4000|Catalog lifecycle and LIST|v1.8|
|$8000|System discovery and META 7/8|v1.8|
|$10000|EDIT with escaped typed text|v1.9|
|$20000|EDITFIELDS and list target 3|v1.9|
|$40000|REVERT|v1.9|
|$80000|GUARD|v1.9|
|$100000|Dirty and editable metadata|v1.9|
|$200000|Confirmed SAVE and SAVE_ALL|v1.10|
|$400000|Joined save|v1.10|
|$800000|Mixed projection save|v1.10|
|$1000000|Persistability and expanded diagnostics|v1.10|
|$2000000|RELOAD and SQL provenance|v1.11|
|$4000000|Ordinal BIND|v1.12|
|$8000000|Named SQL slots|v1.12|
|$10000000|BLOB binding|v1.12|
|$20000000|Raw reads including UTF-8|v1.13|
|$40000000|Seek and tell|v1.13|
|$80000000|Chunk reads|v1.13|
|$100000000|Streamed replacement|v1.14|
|$200000000|Streamed append|v1.14|
|$400000000|Typed ordinary rows|v1.15|
|$800000000|Async T4|v1.16|
|$1000000000|WAIT|v1.16|
|$2000000000|CANCEL|v1.17|

T writes one complete operation per frame, AUX = DBYT = 32..256. Common header offsets follow.

|Offset|Bytes|Field|
|---|---:|---|
|0|4|major, minor, slot, logical operation|
|4|8|opaque session or START challenge|
|12|4|generation, increments on every OPEN attempt reaching service|
|16|4|sequence, starts at 1 per generation|
|20|4|staged SQL or selector byte offset or zero|
|24|4|payload length of this operation|
|28|2|same length|
|30|2|flags 3 and zero error|

* START 1 uses control slot 8, generation 0, sequence 1 and eight payload bytes (minimum/maximum minor then three u16 handler version components). U with AUX 8 returns the new session and echoes the challenge at 48. This replaces the draft START response page. Replay of the last identical START returns its original outcome. A fresh challenge rotates the session and clears old ownership. Host reset defers this exchange until safe OPEN. No authentication.
* OPEN 2 carries one flags byte and the ASCII logical name. CLOSE 3 and ABANDON_INPUT 9 have no body. APPEND_INPUT 8 and EXECUTE 4 carry SQL bytes without EOL. Kind is implicitly SQL. Each append is its own ordered operation with absolute offset. EXECUTE consumes prior staging and final bytes once. Only the host knows about an unflushed short line. The handler uses the low 16 bits for generation and sequence and fails closed before local wrap.
* POSITION 7 carries exactly one u32le record, header offset zero. No suffix, relative action, EOL or descriptor on the wire. The Atari adapter resolves all moves to absolute targets, including sequential advancement. The worker checks range and reads the typed row by stored offset. It renders into a bounded candidate before swapping publication. A range error returns service class 11. Failed selection retains the prior successful stream and snapshot. Versions remain wire 2.0 and service 1.0.0. Legacy clients send no POSITION.
* T68 is selector-only APPEND, 1–224 printable bytes per handler transfer at the current staged offset. An inline nonempty suffix uses the same path. Never mix with SQL APPEND 8 or EXECUTE 4. XIO 68 initially arms local state only. Its final EOL flushes and commits as T67 with target minus one. XIO 65–67 commit as T65–67. The body is the logical record u32le followed by AUX1 and AUX2, offset zero. No EOL or identifier text in the commit. Empty suffixes omit staging. Validate and render before swapping. A completed rejected list is discarded. Invalid bytes or overflow during collection poison input until ABANDON or CLOSE. Uncertain transport invalidates its slot.
* U reads a 64-byte status with AUX slot. Header identity as above. Byte 30 is 1 busy, 2 success, 3 failed or 4 cancelled. Ignore other body fields while busy. At terminal, offsets 20/24/28 contain staged length, published length (raw bytes for T81 and T83, binary framing for typed rows, otherwise including EOL) and 32. Byte 31 uses draft service classes. Offsets 32 flags, 33 effective flags (mask 2 read-only, mask 1 sequential, mask 4 async, mask 8 binary, mask 32 field text), 34..35 publication or staging indicator where defined or T83 target, otherwise zero, 36/40 u32 position/count, 44/46 u16 column/count, 48..55 START echo or zero, 56 SQLite code u32, 60 outcome, 61 minor, 62 u16 effective idle minutes. For a selection, U reports publication position, full row count, starting column 1 and visible column count. These are publication values, not byte-delivery progress. Inspect does not consume data.
* Y reads 256 bytes, AUX = slot × 4096 + zero-based page plus 0 for ordinary, 1024 for raw or 2048 for temporary text. Header identifies the **successful EXECUTE, POSITION, selector, edit, revert, save, RELOAD, RAW, META or CONFIG operation that published this row**, even after a later failure. Offset 20 absolute byte offset, 24 total row bytes, 28 actual payload length, 30 final flag. Up to 224 bytes from byte 32, zero padded. No descriptor prefix or FETCH/CONSUME through M3b. The row is immutable until replacement, expiry, CLOSE or START. Preserve the successful identity independently from U. The host retries the same SIO transfer once on transport failure except BREAK.
* K action 2 requests cancellation as specified under M6b. K action 1 accepts a 32-byte confirmation for the last completed request with matching first 20 bytes, 20..29 zero, 30 action 1, 31 zero. Required for writable EXECUTE, RELOAD, SAVE and SAVE_ALL. Also required for every async EXECUTE. Last exact T bytes and terminal outcome persist until superseded. Reject stale identities and modified duplicates. See the M3a replay rules above.

## Typed storage and budgets

The worker owns independent connections with fixed OPEN permissions. One operation per slot can be pending. Process slots in round-robin order, servicing SQL Manager and v0 between operations. A full v0 output queue also services pending clients. A queued START blocks access to obsolete state and suppresses publication of an old completion. An individual expiry releases just its own connection, staging and snapshot.

ResultSnapshot stores projected column order, label, declared type and available database, table and origin names, even for zero rows. Each value uses the internal SQL Manager tag and u16 byte count. N is NULL, I is exact signed decimal, F is finite binary64 round-trip decimal, T is UTF-8 bytes and B is literal blob bytes. The type is per cell. This storage has no typed host API. Validate each rendered text row on the worker using bounded scratch space. Keep one published text row per slot for replay. Flush the candidate files before swapping. No SQLite cursor or CSV reparse is needed to recover a value.

SQL 4096 printable bytes, 16 columns by default, 4096 bytes per value, 8192 encoded bytes per row including text EOLs or binary framing, 4096 rows by default and 1 MiB per candidate. All Q slots including old snapshots and replacement share 2 MiB. The combined limit with SQL Manager is 6 MiB. Count typed row payload, three bytes per cell, two bytes per row, native long index entries and metadata (column objects plus string lengths, capped at 16 KiB per snapshot). The legacy 4 MiB ceiling is unchanged. No upfront partition allocation. The spool includes native file offsets and row lengths. It excludes SQLite caches, temporary query structures and heap. Separate per-slot limits include 4096 staged SQL or selector bytes, 256 request replay bytes, 8192 ordinary and 8192 temporary published bytes. Allow additional space for status, START replay, candidate rendering, container capacity, file buffering and connections. The PC service uses a 100 ms SQLite busy timeout, cooperative two-second progress budget and VM step cap. A blocked OS call can outlast these. Expiry defaults to 60 minutes clean or 5 minutes with server staging. Positive u16 minute overrides via FUJINET_QUERY_IDLE_MINUTES and FUJINET_QUERY_UPLOAD_MINUTES. Upload applies the shorter limit. Terminal U reports effective minutes. Expired state class 13 invalidates only that generation.

## Handler v1.4.1 compatibility update

CLOSE and STATUS return zero ICBLL/H for the addressed Q IOCB. Both use no data buffer. STATUS still returns DVSTAT. Save native transfer counts before either call. GET/PUT/INPUT and positive OPEN/XIO length bounds are unchanged. Altirra BASIC can retain a short positive count across commands, so issue STATUS before XIO when the previous record was shorter than the argument. No change to wire 2.0 or the service. The linked image is 3967 bytes, the transient loader with payload 5689 bytes and the XEX 5701 bytes. The 4096-byte reservation is unchanged.

## M2d measurements

v1.5 links 4,287 bytes (3,479 code and vectors plus 808 data). It reuses two previously spare bytes for SQL state and quote parity in each 16-byte parking area, alongside the existing 32-byte context per IOCB. One shared frame. DOS 2.5 MEMLO 7,276 rounds to 7,424. Seventeen pages bring it to 11,776, costing 4,500 including alignment. FRE(0) after DOS/B and warm start was 27,909 in both tested profiles. XEX 6,155 bytes, staging image 6,143 including payload and 678 fixups. Observed stack deltas were 14 installer and 18 native CIO bytes, excluding SIOV internals and interrupts. See [M2d review](../chat_to_chat/00024-codex.md) for timings and regression scope.

The PC worker uses a transient 32-entry geometry array (1024 bytes on x86-64), a typed row and a bounded rendering or a label and page during pagination. No second snapshot or resident geometry per slot. Each ordinary and temporary publication remains limited to 8,192 bytes, up to 128 KiB payload across eight slots, excluding vector capacity, transient candidates, SQLite and the spool. A mode switch validates the selected row. A later row can still exceed the CSV cap due to quoting. Change to fields or navigate to a different row. Raw size, tags, explicit labels and exhausted indices remain available independently of CSV expansion.

## M2c measurements

v1.4 linked 3943 bytes (3135 code/vectors, 808 data). Eight 32-byte contexts plus 16 bytes each for parked state and input domain. One shared 256-byte frame. Reservation 4096 plus 148 alignment = 4244 effective, up 768. Observed FRE(0) 28165 with X allocated. Transient image 5657 bytes including 607 fixups. XEX 5669. See [M2c evidence](../chat_to_chat/00022-codex.md).

## M2b measurements

v1.3 linked 3219 bytes (2543 code/vector, 676 data). The 32-byte context stride is unchanged. It now carries a three-byte selection, three-byte count and stream opcode. The transient cursor lives outside the table. Reservation 3328 plus 148 alignment = 3476 effective, up 768 from v1.2. Transient loader including payload and 482 relocations 4683 bytes, XEX 4695. After DOS/B and warm start via X=USR(58484), FRE(0) 28933 with X allocated on both tested profiles. See [M2b evidence](../chat_to_chat/00019-codex.md).

## M2a measurements

The v1.2 linked image uses 2519 bytes (1857 code and vectors, 662 data). The latter includes eight 32-byte contexts, one 256-byte frame, one 64-byte reply and 86 other bytes. The ten-page reservation costs 2708 bytes including 148 alignment, 256 more than v1.1. The transient load at $6000 uses 3695 bytes including payload and relocation data. XEX size is 3707 bytes. Observed py65 stack deltas were 14 installer and 18 native CIO excluding SIOV. DOS 2.5 after DOS/B and WARMSV via X=USR(58484) showed FRE(0) 29701 with X allocated. See [M2a evidence](../chat_to_chat/00017-codex.md).

## Historical v1.1 baseline

Tested with DOS 2.5, 64 KiB XL, Rev C, XL OS Rev 2, Altirra 4.40, local D1 and isolated NetSIO. MEMLO rose from 7276 to 9728. FRE(0) at fresh BASIC fell from 32418 to 29966. Cost 2452 bytes = 148 alignment + 2304 reservation. The v1.1 linked image is 2068 bytes including 1665 code/vector bytes and 403 static bytes (256 shared frame, 64 status and 83 other bytes). Transient loader plus payload 3162 bytes at $6000, XEX 3174. The nine-page reservation is unchanged. py65 installer stack delta 14 bytes. Native CIO block test delta 16, excluding ROM SIOV and interrupts. No whole-machine worst-case stack claim.

One Altirra run used three boot calls H/T/U then eight calls T/U, T/U, U, Y, T/U for OPEN, split PRINT, STATUS, INPUT and CLOSE. About 0.82 seconds between first and last application command arrivals and 0.10 seconds from EXECUTE transfer to inspect. Timing varies with host scheduling. One earlier development run showed a two-second CLOSE delay. No throughput guarantee.

A disk with MEM.SAV preserved the handler across DOS and B (cartridge return). Without it the tested DOS round trip broke OPEN. Warm start via OS WARMSV chained DOSINI and caused a new handshake before reading again. Cold boot reinstalls. No live-program loading, arbitrary loader support, 16 KiB staging, physical SIO, ESP32, or other DOS profiles claimed.
