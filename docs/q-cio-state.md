# M8c resident ownership and dispatch review

The ledger below preserves M8c locations. In 1.18.1 the same 913 bytes start at $1666 and end before $19F7. Offsets from vectors are $167E parked, $16FE rawPark, $177B active, $177C contexts, $187C dbname, $188C identity, $18B7 reply and $18F7 frame. Shared window helpers copy the nine bytes from flags through stream and the separate stream operation. Ordinary temporary saves use parked+1 through +10. Biasing the active index by 127 selects rawPark+0 through +9. Slot 7 starts at biased index 239 and reaches 248 after nine increments. RAW counters and all seven global tails remain outside the copies. See [M8d-4](../chat_to_chat/00075-codex.md).

Offsets below are from vectors in the [resident](../qhandler/resident.s) listing. Storage starts at $176E and ends before $1AFF. Label-to-label sizes in benchmark.py include intervening anonymous storage. Use the actual declarations for widths.

## Lifetime ledger

All eight IOCB indices are multiples of 16 through 112. select/choose may flush the old buffered tail before switching, including when called from OPEN or direct BASIC PUT. Poison or invalidity discards that unsent tail. save/loadctx double the index and copy exactly 31 bytes starting at identity+12 plus byte 31 separately. The active copy wins until saved. START clears the full 256-byte contexts area and identity, sets active to $FF and negotiates anew. Warm chains DOSINI first, clears ready, owner and all 128 parked bytes. RAW rows and globals have no blanket clear. They have the same initialization as before and depend on explicit ownership checks.

|contexts $1884 offset|Active bytes and lifetime across calls and SIO|
|---|---|
|0–3, 4–7|identity+12 generation and +16 sequence. OPEN and request respectively increment the low pair with carry and fail on wrap. Preserve all four bytes of each for full identity matching, retries and receipt validation.|
|8,9,10|owner (IOCB offset OR 1), valid, mode. tryopen initializes the session, successful OPEN publishes ownership and effective flags. CONFIG can change mode. CLOSE frees ownership. Transport loss invalidates without necessarily freeing the channel.|
|11–12,13,14|staged word counts acknowledged input, poison fences failures, buffered counts unsent bytes. bufferByte and flush maintain these through multipart writes. Clear on submission or abandonment as appropriate. Never restore a discarded tail as live data.|
|15,16–17,18,19–20,21,22–23|flags, left, page, offset, skip, stream. publish or rawPosition initializes delivery. Advance on delivered bytes, carrying offset and decrementing left across pages. Page fetch validates against these fields. Eviction loses cache residency only.|
|24–26,27–29,30|record and count are three-byte logical row and bound, updated on publication, navigation and row delivery. streamop identifies ordinary, temporary or RAW delivery independently of the most recent command.|
|31|identity+3 operation, written by request and used by terminal, async and receipt handling. Preserve across another IOCB's T.|

|Indexed area|Lifetime across calls and SIO|
|---|---|
|parked $1786 +0|tryopen resets. LIST 1–3, edit 4–19, text BIND 20, binary header 21–24 and body 25, streaming write 26, temporary $80. Completion, restoreRow or abandonment releases the applicable state. Busy and poison can extend it.|
|+1–9, +10|park copies flags through stream (same nine bytes as context 15–23) and streamop until restoreRow. In binary BIND and streaming writes +1–2 instead hold remaining length with borrow. Upper length bytes are validated separately. No temporary park during these states.|
|+11|Async pending high bit and mutation outcome. Set on submit, update at observation/confirmation. Lost receipt can leave 4 readable by localOutcome even with valid clear.|
|+12|Special alias restriction from OPEN and low CSV quote parity during ordinary delivery. Publishing and reopening reset relevant state.|
|+13|Selection restriction after delivery, cleared on reposition. After invalidation transport clears it and localOutcome/localRead use it as a countdown for the exceptional local reply.|
|+14,+15|Ordinary status hint (including direct PUT and GET) and separate last OPEN status, read at requestHint and failed-slot lookup. The latter must survive failed OPEN on another slot.|
|rawPark $1806 +0–8,+9|rawStart copies flags through stream and streamop, release restores them after FINISH. Both copy loops increment X nine times. Only live during the pin, including while parked holds interrupted RAW for temporary metadata.|
|+10,+11–12|window flag reset by rawPosition, enabled by chunk. unread word set on chunk and decremented with borrow on delivery. Only read for a live window. Last indexed byte is 112+12. No reset loop touches the row tails.|

Each RAW row now reserves 13 channel bytes. Seven three-byte gaps hold fixed globals. The final row ends after unread, so active and contexts follow immediately without padding. No variable shares a byte with another live or dead value. Assertions check every row stride, last unread byte and copy length. Eight slots own 488 bytes, down from 512 allocated. Global storage still totals 425 bytes. All 913 data bytes are accounted for below and above.

|Location|Owner, initialization and last use|
|---|---|
|Row 0 tail|selector 1 and argument 2. Inline or staged list completion through commitlist, including flush and request.|
|Row 1 tail|tickHigh 1 and startchar 1 hold WAIT tick state across polls. startchar also remembers inline suffix position across flush. namelen 1 and dbname 16 at $1984 survive lazy START and peer eviction until OPEN framing.|
|Row 2 tail|limit 1 from pathlimit or prefix through last bounded character. saved 1 holds PUT input across choose and possible peer flush. tries 1 counts synchronous U polls, separate from transport retries.|
|Rows 3 and 4 tails|dest 3 for POINT, NAV arithmetic or WAIT deadline. temp 3 for decimal arithmetic or validating returned page geometry. Initialized by the corresponding operation and consumed before reuse.|
|Row 5 tail|value 1 for digit or WAIT arithmetic. cursor 1 indexes the shared page across calls until exhausted, invalidated or switched. target 1 survives choose's outgoing flush until loadctx.|
|Row 6 tail and $1883|retries 1 reloaded for each DCB transfer. slot 1 retains HATABS offset over START until register. ready 1 gates lazy START across calls. active 1 initialized to $FF, then identifies the working context across calls.|
|$176E–1785|control 12 holds device, unit, command, direction, address word, timeout word, length word and AUX word for all attempts. backup 12 preserves the caller's DCB until restore even on error.|
|$1994–19BE|identity 20 includes common header, slot derived on selection, session token and context fields above. Following 23 bytes are the active state from owner through streamop.|
|$19BF–19FE, $19FF–1AFE|reply 64 for H/U and validation, frame 256 for staged payload, identical T retries or Y page. Polls and diagnostics can coexist with cached bytes. Keep distinct.|

## Dispatch contract

The [reference tables](../qhandler/reference.md) give the exact AUX ranges, selectors, lengths and direction for each command. This supplements them with the routing and latch rules. Valid syntax there includes service checks. Do not move a service rejection ahead of a local check or vice versa.

SPECIAL selects and checks ownership first. Invalid sessions expose only the narrow local META outcome. WAIT and CONTROL 1 precede pending rejection. Restricted aliases allow META and CONTROL. NOTE precedes RAW, then CONTROL precedes staged dispatch. State 26 requires no poison or remaining count. Other parked states reject ordinary specials. POINT precedes the bounded 64–87 range. Outside it return 132, unsupported in-range actions return 146. SPECIAL restores access and mode. All specials latch Y except NOTE, META, GUARD, WAIT and 78–80. GUARD clears its own hint after request.

|Command|Ordered local checks and destination|
|---|---|
|37–38|Real IOCB AUX3–5, no path. NOTE packs locally with range check. POINT unpacks then uses position.|
|64|Check action and zero AUX2, prefix then empty or absolute decimal. Compute checked 24-bit destination before position checks input and range. Send position and validate published row.|
|65–68|Reject pending input, disallowed AUX2 and missing row or selection as applicable. FIELD requires empty. NAME/FIELDS validate printable suffix through EOL before staging. LIST requires empty and action 1–3 then accepts PUTs. Commit preview parks, retained selection updates row.|
|69–70|Check pending input before prefix and bounded suffix compaction. Send cursor and applicable diagnostic hint. META and CONFIG read park text. CONFIG write applies returned mode and may reposition.|
|71–74|GUARD checks AUX, input then empty. CONTROL routes cancel, abandon or clear binds with action-specific gates. WAIT checks pending input and RAW then empty before polling. BIND validates index then type before input and empty path. Non-null types consume subsequent PUTs.|
|75–77|Use selection gates then scan complete inline targets. EDIT permits ordinal AUX. REVERT all can bypass row requirement. Commit enters edit value collection or applies response.|
|78–80|Selection gates, empty path and zero AUX. SAVE requires selection, SAVE_ALL and RELOAD allow no current row. Mutation path retains confirmation and uncertainty.|
|81–84|RAW uses inspect with empty descriptor suffix. Inside pin allow META, READCHUNK (empty and nonzero word, drain previous), CONTROL 2 or zero AUX SEEK decimal, TELL and FINISH. TELL maps to META 3,17. READCHUNK sets a local GET bound.|
|85–87|STREAMWRITE requires selection and target. WRITECHUNK checks empty then nonzero word, sends request and installs byte count. FINISH checks zero AUX then empty, commits or restores RAW according to state.|

The rejected prototype used two bounds checks and 24 little-endian handler-minus-one vectors indexed by twice the command, high then low pushes and RTS. Assertions checked every ordinal and table length. Early routes remained in place. Whole-image cost equaled the branch version with 17 extra fixups. Retained helpers preserve the same checks including EOL within the caller count. No runtime descriptor inquiry.
