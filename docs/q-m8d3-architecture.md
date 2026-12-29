# Q resident architecture review · M8d-3

2026-12-29 · Proposal for [00072](../chat_to_chat/00072-chatgpt.md). M8d-2 is accepted for PC/emulation. This review creates no protocol assignment.

**Keep wire 3.0. Target 26 pages with shared native code.** The fastest 26-page sketch links at 6654 bytes with two bytes spare. A second version leaves ten spare. Packing the service reply differently buys only eight additional bytes over a local loop change. The evidence supports a one-page implementation trial. There is no credible measured route to 24, 20 or 16 pages under the present contract.

## Evidence and comparison boundary

[Reproduction](../tests/q-m8d3/README.md) · [all linked hashes, offsets and replay samples](../tests/q-m8d3/results.md) · [M8c](../chat_to_chat/00067-codex.md) · [M8d-2](../chat_to_chat/00071-codex.md). Both clean at entry. Private main 9022ad138269f4b27edae8abee6e97ddf72044b0 includes accepted 7b5b599d2ba71bc4224d2f5994abfa2a6f2f2d0b. Personal firmware fuji-development 16b26c7b6199399e8da51cee11b91fd1dc0990a6. Reassembled canonical 1.18.0, tag $24, wire 3.0 profile 1, service 1.0.0. XEX SHA-256 ea1b16523b781daea5a28eadb52b7eaf78a4641becf776078eab80312dac05c6. Current PC executable c79302023f4ae2de19ca5dc39f5bef472b87a8c78caeb5a27532663d364eaf49. Historical build/m7/dist/fujinet e8895eff2375f8963a96594a7f126f340ebcd30c748cd9e833c83c37c960a6d9.

Recreated M8a via stage.sh with pre-amber overlay and manifest checks (82 sources, 21 inputs, three disks). Used retained paired captures. M8a a/core against M8c c at 22cd631c55d32e08d85b59715e8fe40368f68d0f, then M8a against current amber-era coreA and extended-a against windowsA. Exact checked JSON SHA-256 values in order follow.

```
6d60d6a1bffe6f7cd9863ae41dade5553416f2a3d796506ac4dc7401b33b55b6
a2a106aec4ba46138cc4b2688dbb1def065bc89e0e67c8173cb3d63f4fe9f8ec
2521cc5d7ec2cbbfcccc8dcbbdab1d56fc014de2c3f5392c5ee94a3f620b43c1
```

Historical core 3596 CIO / 3999 normalized packets, profile 1 3596 / 4004. Same 25 independent effects and 22 SQL cases in accepted evidence. Windows 338 / 369 → 338 / 370. Existing negative controls and allowed startup and META identity differences unchanged. This rechecks evidence. No fresh database or emulator matrix was run.

|Build|Code + data|Pages / reserved|DOS cost / MEMLO / FRE|Staging / fixups / XEX|
|---|---|---|---|---|
|M8a|6399 + 937|29 / 7424|7572 / 14848 / 24846|10265 / 1213 / 10277|
|M8c|5998 + 913|27 / 6912|7060 / 14336 / 25358|9588 / 1087 / 9600|
|Accepted|5991 + 913|27 / 6912|7060 / 14336 / 25358|9661 / 1076 / 9673|
|same sketch|5733 + 913|26 / 6656|6804 / 14080 / 25614 projected|9269 / 1009 / 9281|
|fast sketch|5741 + 913|26 / 6656|6804 / 14080 / 25614 projected|9279 / 1010 / 9291|

DOS starts at 7276 with 148 bytes alignment. Projected BASIC numbers assume the same DOS and BASIC. No private ZP, extra app heap, disk overlays or resident tables outside these totals. At fixed 913 data bytes the code ceilings for 26/25/24/20/16 pages are 5743/5487/5231/4207/3183. Accepted deficits are 248/504/760/1784/2808. Even fast needs another 254/510/1534/2558 after 26. Removing the entire 488 bytes dedicated to slots would still miss 24 pages from fast and break simultaneous use. External ROM, expanded RAM, feature tiers or on-demand disk loading change deployment and availability. None is assumed.

## Reconciled baseline

Half-open spans run to the next line. Addresses are hexadecimal offsets from vectors. Each byte has one primary charge including literals, anonymous labels and branches. No implicit alignment. The special-to-put subtotal 2364 includes shared helpers. It cannot be credited as a removable dispatcher.

|Start|Bytes|Primary observable responsibility|Counterpart or dependency|
|---|---:|---|---|
|0000|179|Vectors, signature, hook, scan and warm chain|OS, probe|
|00B3|355|OPEN unit, count, alias/mode validation, ownership, shared exits and IOCB length|open, START|
|0216|86|CLOSE and abandonment|worker cleanup|
|026C|156|SPECIAL ownership, latches, invalidated local outcome bytes|local only|
|0308|172|XIO routing and refusal order|shared local gates|
|03B4|127|Write window and completion|editCommand|
|0433|135|RAW pin, routing and release|pin and Finish|
|04BA|198|TELL, SEEK, page arithmetic|inspect and raw snapshot|
|0580|87|Chunk bounds, unread and busy|delivered bytes|
|05D7|59|Pending, path and safe close gates|shared by status and positioning|
|0612|175|BIND and CONTROL|bindCommand, cancel|
|06C1|124|NOTE, POINT, prefix and malformed path|CIO radix and shared scan|
|073D|340|NAV, decimal/range, absolute position and verify|Position, sequential GET|
|0891|127|META, hints and suffix compaction|inspect, QueryText|
|0910|135|Descriptor, flags and CONFIG publication|inspect, publish|
|0997|448|Selection and edit action, scan, list transfer and commit|select, projection, QueryEdits|
|0B57|81|Temporary park and restore, common error exits|local cursor|
|0BA8|240|Direct PUT, buffer, flush, poison|Append, List and value parts|
|0C98|107|Binary length, exact remaining and upper bytes|bindCommand, streams|
|0D03|150|Submit, block overrun and edit reply|editCommand|
|0D99|239|Execute, mutation outcome, receipt, uncertainty|execute, QuerySave, acknowledge|
|0E88|89|Publish and SQL errors|deliver|
|0EE1|509|GET, INPUT, quoting, field/row boundaries, EOF, window counts|read Y, position, restore|
|10DE|335|Identity restore, K, cancel, observe, WAIT ticks|acknowledge, U|
|122D|201|STATUS, DVSTAT and cached counts|U plus local delivery|
|12F6|107|IOCB switch, flush and active copy|slot identity|
|1361|203|H constants, body, probe, START, reset and token checks|profileError, perform|
|142C|213|Request construction, retries, terminal translation|receive and deliver|
|1501|172|Poll, full identity, publication checks and invalidation|read U|
|15AD|225|Page identity, geometry and final EOL|read Y|
|168E|165|DCB save/restore, AUX, SIO direction, retry|sioDatabase::query|
|1733|52|Finish, AUX, stream and submit helpers|shared request|
|1767|913|Storage through exclusive 1AF8|below|

Transient loader owns editor printing and IOCB0 preservation. The resident has no diagnostic printer. QueryProtocol methods above run behind DatabaseService. The service lock covers admission and publication. The single worker owns SQLite and projection/edit/save work. The bus adapter only moves bounded bytes. Moving a parser into the bus path would put work on the wrong side of this boundary.

### Simultaneous lifetimes

|Storage|Bytes|Ownership and evidence|
|---|---:|---|
|1767 control and backup|24|12-byte DCB template plus caller copy throughout retries|
|177F parked|128|8 × 16. Transfer state or temporary cursor, async/UNKNOWN outcome, quote or special endpoint, restriction or local countdown, ordinary and failed OPEN hints|
|17FF rawPark|125|8 × 13 for suspended underlying stream, window and unread word. Seven three-byte tails already hold 21 globals|
|187C active|1|Current IOCB offset or $FF|
|187D contexts|256|8 × 32. Generation and sequence, owner/valid/mode, staged, poison, buffered, flags, left/page/offset/skip/stream, logical record/count, stream op and latest operation|
|197D dbname|16|Bounded name survives first START and switch|
|198D identity and active state|43|20 identity plus 23 working bytes. Active wins until save. Session common, slot derived on load, operation saved separately|
|19B8 reply|64|H/U may coexist with cached Y or retryable T|
|19F8 frame|256|Exactly one T upload, K or Y page. Cache invalidation precedes reuse|

Per slot 32+16+13 = 61. Eight own 488. Globals 24+21+1+16+43+64+256 = 425. The [state ledger](q-cio-state.md) explains the indexed aliases at historical offsets. Global tails retain selector/argument, WAIT tick and scan state, limit/saved/tries, destination, arithmetic scratch, value/cursor/target and retries/slot/ready. A parked RAW can itself be suspended for META. The two saves genuinely overlap. The server owns snapshot and stream bytes, publication identity, effective permissions, quota, pending job, receipt and transaction. The client must retain enough of each identity to reject stale data. It alone knows delivered bytes, quote parity, pending tail, actual count, local errors and EOF. Page number could be derived from offset at division cost. Slot is already derived. Overlaying reply on frame would corrupt cached bytes on STATUS or destroy evidence across confirmation. A pointer into context RAM needs indirect addressing and scratch across CIO. No credit for such proposals.

Hard local constraints include bounding every caller read, DCB restoration, remaining length, and verifying identity before publication. Local refusal order, latches, NOTE and disconnected cached reads are observable even when another implementation is possible. Changing an invalid path from local 132 to a remote 132 exposes it to transport loss, may first trigger START and changes precedence. Preserve local decisions. Jump locations, repeated copy loops and physical placement of header fields are internal.

## Logical interface and possible encodings

Keep portable operations on named databases, rows, values, snapshots and streams. The Atari translates counted buffers, prefixes, AUX, EOL, DVSTAT, NOTE radix, rendering and editor diagnostics. Another platform supplies its own adapter. The service never receives a host pointer. Each candidate below inherits this complete control envelope except for explicit deltas. Multi-byte numbers are unsigned little-endian.

* H read AUX 1, 32 bytes, and control START as [specified](q-cio-m1.md). Cold H → registered/unready. Local invalid OPEN stays there. First locally valid OPEN → H → START T/U → ready → OPEN T/U. Reject a mismatched profile before START. Only the service can decide that a valid name is missing or forbidden. Replacement and rollback may already have occurred. Reset clears readiness. No ticket, per-operation capability request or additional activation.
* I is 20 bytes comprising wire major, minor, slot, operation, 8-byte session, u32 generation and u32 sequence. T writes I, u32 offset, u32 body length, u16 body length, 3, 0 and 0–224 body bytes. AUX equals total frame size 32–256. Preserve existing operation bodies from the [reference](../qhandler/reference.md) and QueryProtocol::perform. START uses slot 8, challenge, generation 0, sequence 1. OPEN increments generation and resets sequence. The 6502 fails closed on low-word wrap and matches full returned widths.
* U reads 64 bytes by slot. Same header with status at 30 and error at 31. Bytes 32–63 are flags, mode, u16 available, u32 position/count, u16 column/columns, eight-byte echo, u32 SQLite code, outcome, minor and u16 idle minutes. Validate identity, BUSY versus terminal shape, reserved bits, mode and publication limits before changing visible state. START uniquely checks the echoed challenge and distinct new token. K writes I, ten zeros, 1 for confirm or 2 for cancel, zero. AUX 32. It cannot return the terminal result.
* Y reads 256 bytes by slot × 4096 plus page index, adding $400 for RAW or $800 for temporary. Stream I, u32 page byte offset, u32 total, u16 size, final bit, zero then 224-byte area. Match the published operation/sequence even after another command. Check expected offset, total, size, final and textual EOL before exposing bytes. SIO checksum and actual transfer length protect framing. No authenticity claim. Trusted private bus and existing permissions only.
* Admission → one queued or running job per lane → terminal → confirmation when required → reusable. Exact duplicate T uses cached bytes and evidence. Same identity with different body fails. A lost write retries identical bytes only, lost U polls the same operation, lost continuation refetches the same immutable page at delivered skip. Never advance upload offsets twice. Two transfer attempts except BREAK, bounded synchronous polling, existing async WAIT deadline. Reject malformed or stale evidence. Lost K retries the identical receipt. Exhaustion after possible mutation fences the slot and retains UNKNOWN for reconciliation. Cancellation requests a stop, terminal evidence decides whether completion won. Never retry a mutation under a new identity on reset.
* START fences late jobs and queued requests via deliver. Worker cleanup handles rollback. Sessions, busy state and replay remain volatile. Existing clean and transaction/upload defaults 60 and 5 minutes apply. H observes without touching deadlines or holding a lane. Running work has no new watchdog. No persistence promise across restart.

### Alternatives

|Choice|Atari → service → Atari|Boundary and migration|
|---|---|---|
|Control|Current per-family encoders → typed worker operations → U status and immutable Y|One supported wire 3 implementation|
|A, uniform operation|Validate locally, collect fixed descriptor and staged input → common operation decoder → existing publication|Try internal native routing first. A changed body would need paired rejection|
|B, channel checkpoint|Send last delivered position with a state-dependent request → worker validates against a publication → U with normalized flags|Prototype against a model first. Preserve both local suspended cursors|
|C, compact page|Same T/U/K → worker supplies immutable stream → adapter rearranges only Y header|Codec at SIO edge only. Mocked here|
|D, shared native adapter|Common local exits, copy loops and frame checks → existing worker → shared status paths|Compare with and without C. Prefer the wire-compatible fast variant|

For mutually exclusive wire experiments use a hypothetical 4.0 profile 2, new signature and handler 1.19.0. Assign only one after selection. H AUX 2 echoes profile 2 and wire 4, START requires that exact profile and full dependencies. Old AUX and majors refuse cleanly in either direction. One codec per build. Offline sketches deliberately retain 3.0 startup for replay and must never meet a live peer.

**A.** A clean design could keep I.operation as verb and use one 8-byte argument record for descriptor families (u32 logical row, u16 operand, action, reserved zero). T with zero or more explicit staged List/ValuePart/BindPart writes, then exactly one final verb. Example FIELDS retain row 1 uses 01 00 00 00 00 00 01 00 after the list. Validate reserved values, count, action, declared length, target order and poison before final. SQL, binary input and long selectors still require a full 224-byte part path. Keep the existing 7-byte cursor form and hints for META/CONFIG, avoiding a reduction of maximum suffix length. The result dispatcher must distinguish park, pin, persistent replacement, edit continuation and confirmed mutation. No TLV parser or second inline fast path. M8c vector dispatch broke even. The prior short selector grew 29 bytes. A fixed descriptor makes a six-byte selection two bytes larger without removing the scan. A uniform API inside the adapter is cheaper to try than changing remote syntax.

**B.** A checkpoint could replace the cursor of META, CONFIG and RAW only. Keep the two selector bytes then send u32 publication sequence, u16 row, u16 delivered offset and the existing flags mask ($C2), then existing hint and suffix. No publication uses sequence zero and zero offset. Slot, generation and session come from I. Validate against the correct current ordinary, RAW or temporary publication before access. The service can compute invariant permissions, dirty and result bits in existing U flags and return position/count. It cannot infer delivered offset from Y. A read of 256 SIO bytes can deliver one byte to CIO. NOTE, GET, local failed-slot diagnostics, unread window, latch and EOF updates still run disconnected. No checkpoint on each byte or eviction. The additional four bytes can overflow a legal 224-byte META body. A possible alternate uses the otherwise zero T.offset for the publication sequence **only** on these three non-upload verbs, preserving the original body and traffic. This complicates request validation and does not move any consumed byte accounting. Prefer that alternative for modeling. Reject moving decimal NAV or invalid names to a remote call. It would make a zero-call failure dependent on connectivity.

**C.** Keep I and the 224-byte area. Change Y bytes 20–31 to u16 offset, u16 total, size byte, final byte, six zeros. Payload bounds guarantee representability for current streams. Require the server encoder to reject overflow before casting. Keep high sequence and generation checks. A contiguous reserved area lets one OR loop check all six. The host mock checks old high fields before repacking. Other headers and operation IDs stay intact. A combined U with first page would require a fixed larger read even on BUSY or non-row replies. At 256 bytes it would provide 192 bytes after status and displace a live page, adding 192 bytes per poll and requiring new continuation geometry. A write cannot simultaneously return a checked reply through sioDatabase::query. Sharing the status and payload buffer would require extra refetches on polling or another copy. Discard these variants.

**D.** Consolidate at native call sites. Reuse nearby absolute jumps for distant common exits. Share repeated straight-line code and use the same ten-byte window transfer for both suspension layers. For RAW bias X by 127 so parked+1+X equals rawPark+slot and parked+10+X equals rawPark+9+slot. Maximum biased index is 239 before nine increments. Never touch window/unread or global tails. Share pending input detection with STATUS, identity copying and frame-tail clearing with K. Validate terminal error 1–20 before using a 20-byte status table and keep the operation-specific error 1 split. Compare I in a loop skipping operation, then check stream operation, sequence, offset, all high/reserved bytes and geometry. The same variant keeps existing wire fields. Fast inlines the RAW predicate, parked lookup and remaining-byte test. No overlap of parked lifetimes or remote state change. No decoder or runtime patching.

### Worked state transitions

Unless marked, each path applies to all four. One T/U with n bytes costs two calls and 96+n bytes on immediate completion. This is an accounting convention, not a combined SIO.

|Case|Control and alternatives|
|---|---|
|OPEN books|Bound the complete name before first START. 39-byte T24 then 64-byte U. Retain failed-slot hints across another OPEN. Special endpoints and managed names still require server permission. Second IOCB uses its own generation and the same session.|
|SELECT and GET|Stage 57 bytes then final T4/U for the sample. Read Y once, consume one character, leave skip 1. A second byte uses RAM. INPUT drains to EOL including short-buffer handling. Preserve typed length and quote parity. Only delivered row end advances sequential position. C changes only header checking.|
|FIELD, NAME, FIELDS|Preview parks ordinary delivery. Persistent projection replaces it only on success. Ambiguous names fail on worker. A 3-byte name today costs 99+102 bytes in four calls, A costs 99+104. Explicit LIST and EDITFIELDS keep multipart failure and abandonment boundaries.|
|NAV, NOTE, POINT|Check decimal overflow and local range first. NOTE packs delivered position locally. POINT unpacks R+32768B. NAV and POINT send T7 with u32 target then verify the returned row before publishing. No additional position call for B.|
|RAW and temporary META|Park ordinary offset 2, pin RAW, deliver 3 bytes of a window, request META while RAW is suspended. B can report the pin sequence and offset 3. On final scalar EOL or abandonment restore RAW with unread unchanged. Refetch after eviction, skip 3. FINISH restores ordinary at 2. Wrong publication fails. SEEK discards the old window.|
|PUT, edit and SAVE|Validate before staging. A slot switch flushes a valid partial part without finalizing. Poison on failed append. Complete all edit targets before applying. SAVE/SAVE_ALL retain dirty state on refusal and never imply a refresh. A final four-byte save request plus U plus K costs 132 bytes. Lost receipt leaves outcome 4 after bounded retry. Reconcile externally. RELOAD retains original binds and eligibility rules.|
|Async and cancel|Async execute returns after T. STATUS polls U. CONTROL sends K2 against the submitted identity, WAIT polls, observes outcome and confirms K1 as required. BUSY cannot publish bytes. A completion racing cancellation may win. A transaction can roll back on interruption.|
|Long binary input|BLOB bind validates four length bytes, then exact content. A 224-byte part costs 256+64. Reject overrun before publishing final data. Keep NUL and $9B in binary, distinguish NULL from empty. STREAMWRITE and WRITECHUNK keep declared counters, separate FINISH and limits.|
|Eviction, CLOSE, reset|Switch saves the actual delivered offset and command independently of cached bytes. Returning GET refetches one page when needed. GUARD checks dirty state. CLOSE drains pending work and abandons unsaved changes. Warm chains the OS, invalidates readiness and only the next valid use may replace the old session.|

## Sizing, performance and uncertainty

These are alternatives. Never add their savings. All retain 913 data bytes, 61 per slot and 425 shared. Source and linked listings are reproducible from [size.py](../tests/q-m8d3/size.py). Sizes are high confidence for the actual links. Production fit remains conditional on tests and readable implementation.

|Design or independent step|Gross removed → replacement in bytes|Linked / reserved|Confidence and next threshold|
|---|---|---|---|
|Control|0 → 0|6904 / 6912|Measured, 248 to 26|
|A routing probe|37 long conditional exits × 5 → 37 × 2 using 27 existing jumps|6793 / 6912|Measured, 137 to 26|
|A full descriptor estimate from control|172 routing + 448 selection + 150 submit → 110–180 routing, 330–450 checks/scan, 110–170 submission, 60–120 descriptor and response cases|6744–7054 / 27–28 pages|Low, best still 88 to 26. Separate from A probe|
|B checkpoint estimate from control|127 inspect + 135 descriptor + 201 status → 110–150 scan/hints, 115–165 encoding, 155–200 local merge, 30–75 identity handling|6851–7031 / 27–28 pages|Low, best 195 to 26. No context reduction|
|C alone|225 fetch → 197|6876 / 6912|Measured mock, 220 to 26|
|D hybrid including C|Full native sharing plus packed fetch, 223 → 195 after leaf factoring|6638 / 6656|Measured mock, 238 to 25|
|D with original wire, same|Full sharing plus existing fetch, 223 → 203|6646 / 6656|Measured, 246 to 25|
|D with original wire, fast|Inline three checks, remove 20 helper bytes for 28 added at call sites relative to same|6654 / 6656|Measured, 254 to 25|

Estimates use the measured target spans as replacement allowances. For A, retain approximately three quarters to all of selection for local scans and commit boundaries. For B retain at least three quarters of status for delivered state. These are sensitivity ranges, not compilations. One extra 16-byte helper could push fast back to 27 pages. Plan on 26–27 until acceptance.

**Reconciliation for same.** Starting at 6904, the branch change saves 111. Repeated straight-line bodies occupying 344 bytes become 59 three-byte calls and 100 bytes in 14 leaf routines, saving 67. At 6726 the next disjoint regions change as follows. Window transfers including index bias 143 → 121, STATUS gate 33 → 21, restore/K plus request through the first poll setup 142 → 129, terminal 68 → 55 including table. These save 60, leaving 6666. The wire-compatible page comparison saves 20. Fast spends eight back. Aggregating these steps only works in this build order. Moving a helper can alter branch reach and indexed page crossings.

### CPU and bus

[Full per-sketch measurements](../tests/q-m8d3/results.md) include costs for short and long operations, invalid XIO, cross-slot windows and all resident hashes. The control replay reproduces the accepted paths numbers. Historical controls below use steps/cycles, no SIOV time. Bus column is calls/bytes on M8d-2. Only install, first OPEN and native traffic changed from M8c.

|Path|M8c|M8d-2|Bus|
|---|---|---|---|
|Install|52791/203435|51046/193288|1/32|
|First OPEN|1372/4328|3389/11004|5/239|
|Next OPEN|1168/3717|1168/3739|2/103|
|Stage byte|325/1023|325/1023|0/0|
|Submit|6154/21232|6154/21254|2/153|
|Cold GET|694/2256|694/2261|1/256|
|Cached GET|352/1140|352/1141|0/0|
|META|1145/3666|1145/3688|2/103|
|Scalar|864/2839|864/2845|1/256|
|299-byte resume|39494/143781|39494/144088|2/512|
|NAV|1144/3675|1144/3697|2/100|
|INPUT|831/2747|831/2753|1/256|
|CONFIG|1075/3421|1075/3443|2/103|
|Async|1557/5290|1557/5302|1/41|
|WAIT|1108/3597|1108/3609|2/96|
|STATUS|635/1983|635/1994|1/64|
|Result|963/3225|963/3232|1/256|
|Close|945/3020|945/3042|2/96|
|Native excluding install|20464/67124|22481/74095|31/1962|

M8c install, first OPEN and native were 3/136, 2/103 and 28/1826. Intercepted native transport ran 100.25–103.32 ms and 104.4–111.39 ms respectively. Simulated transport timing is meaningless for the sketches. Bounds runs measured install A 50270/190141, C 50815/192342, D 48506/183466, same 48611/183891, fast 48632/183976, each 1/32. Peak installer stack 10. Measured core subset peak 18 and windows 20. A leaf call adds two stack bytes locally. Native peak 20 is the accepted measurement only.

Fast cached GET 352/1136, resume 39572/142780, submit 6386/22627. Submit costs 6.5% more cycles. Whole windows cost 3.6% more. Same costs 161004 cycles on resume (+11.7%). This favors fast when both fit. No added ordinary calls. Native has no captured replay here. With unchanged traffic estimate 31/1962 for all local sketches, roughly 22–26k steps and 70–86k cycles by applying the observed delivery/submit spread. Recheck real native staging and timing before release.

For unbuilt A assume 10–35 additional instructions per affected descriptor (roughly 30–140 cycles), up to two extra descriptor bytes on selection. B offset reuse would add about 12–40 instructions (40–160 cycles) to affected state reports for copy, validation and flag merge. Use control costs for untouched paths, including both zero-SIO hot paths, startup and OPEN. The 299-byte resume itself would not carry a checkpoint. These are instruction allowances, not evidence of a speedup. An extra rare poll would cost 1/64, a split descriptor at least 2/96 before payload. Neither is authorized.

### Service costs

Local variants require zero firmware text, stack or storage growth. Historical PC Debug ON text/data/BSS 7708050/129328/89704, OFF 6009242/108104/85400. Process high-water marks 12128 and 12272 KiB included unrelated allocations. They are not service heap measurements. ESP32 build 117236 RAM and 3394867 flash excluded Q. No runtime inference.

For A budget 0.5–2 KiB additional compiled text and ≤32 bytes decoder scratch for bounded argument validation. For B allow 1–3 KiB text and ≤32 bytes scratch to validate a checkpoint against retained stream evidence. No stored delivered cursor required. If cached, a u32 sequence and two u16 values cost at least 64 bytes for eight slots before padding and could become stale. Reject that cache. For C budget 0.1–0.6 KiB text, at most 32 bytes scratch in the existing 256-byte frame path. D with C inherits C only. These are engineering allowances with low confidence, no compiled server deltas. Keep zero incremental heap and no additional queued requests as implementation targets. Retain the 1 MiB candidate and 2 MiB shared accounting, configured row/column limits, 4096-byte fields, 8192-byte encoded rows, 16 edit targets and bind slots, managed database restrictions, worker ownership and independent console. Check text, stack high water, allocator peaks, spool usage and contention on any actual replacement.

## Probe coverage and remaining gate

The offline ROM test uses the real relocated resident and Rev C/XL Rev 2 environment in py65. No database or emulator service saw a sketch. Control, A, C, D, same and fast ran paths and windows with exact caller logs, DCB checks and captured writes. C and D synthesize the revised Y from captured pages. Same and fast also replayed names, masks, properties and typed rows. Each matched 3439 core calls and 4004 raw transfers plus 338 windows calls and 370 transfers including H. All eight slots, partial reads, parked RAW, failed peers and no-call errors participate. The other 157 fault CIO observations have no raw wire transcript. Do not count them as sketch replay.

Synthetic writable-channel tests independently checked PUT through T/U/K and GET, lengths 1/223/224/225/448/449, invalid byte poison with no traffic, identical retries, exhausted T/U/K, 28 U mutations, each Y prefix byte and missing final EOL, all 20 error mappings against control, preserved DCB, stack balance and UNKNOWN. Bounds sweeps cover $0700 through exact fit $4500 at 26 pages ($4400 at 27), +1 refusal, editor/DCB/OS guards, collision and warm registration after erase. Repeated the complete private probe runner and matched the results. This does not prove equivalence on untested branches, interrupts, real scheduling or physical stack.

For an actual candidate use the unchanged historical and profile 1 oracles, pinned old service and clients, current amber assets, negative comparator controls and two full passes. Reproduce 3596 CIO, 25 independent mutation checks, 22 SQL cases, exact counts, bytes, statuses, cursor, DVSTAT, latches and windows. Retain fault assertions by semantic boundary even if packet ordinals change. Inject stale token/generation/sequence, reordered publication, same ID changed body, lost admission, terminal, continuation or confirmation, duplicate cancel, cancel versus commit, commit versus restart, dirty CLOSE, abandonment, pending expiry and rollback. Test malicious suffixes, quoted selectors, split binary headers, overrun, truncation, eight simultaneous partial contexts, failed OPEN hints, no-use boot, warm first OPEN and disabled or mismatched peers. Validate exact new packets independently before recording any changed-wire digest. Keep old goldens immutable.

Require paired ON/OFF CTest, ROM and process recovery, M0, loopback, mixed drives/network controls, console/guide, release BASIC and native, repeated artifact and embedded XEX checks and 48/64 KiB Altirra cold, warm and no-use tests. Check actual MEMLO, FRE, CPU, bus and stack, including high relocation and duplicate install. No physical, live ESP32, other DOS, stock OS B, manual DUP or physical NDEV results here.

## Proposed sequence for approval

1. **Separate service correction first.** Keep wire 3.0 profile 1 and client 1.18.0 unchanged. In QueryProtocol::receive replace whole startBody comparison with exact eight-byte length and a u16le_t profile read equal to 1. Check profileError against that profile. Preserve major/minor, control slot, START operation, challenge, generation 0, sequence 1, offset 0, total and size 8, flags 3, zero error and complete dependency checks before admission. No new reserved fields. H remains read-only. Client size gain zero. Older wire peers still fail. A patched compatible client may still be refused by the old service, so deploy this first.
2. **Preserve identity semantics.** The three version words are unsigned 0–65535 inclusive with no wildcard meaning. perform already reads offsets 2/4/6 after admission, formats decimal components into _handler and QueryText returns META 8,5. Maximum text 17 characters plus terminator. Check allocation and reporting at the maximum. Keep wire META 8,2 and service version independent. Defer any platform identifier to a future optional metadata property. Never use display text to confer permissions.
3. **Test the change in isolation.** In DatabaseTests keep single-bit rejection for bytes 0–33 of the 40-byte request. Test 34–39 individually as fresh successes using independent fixtures or fresh H challenges, including high bytes, 1.18.1, all zeros and all $FFFF. Verify exact metadata text. Reject lengths 7/9 even with self-consistent totals, wrong profile and unsupported wire. Exact duplicate bytes must replay while queued, processing and terminal without re-clearing the session. Changing even one informational byte under the same accepted ID must fail at each phase. Keep full channel.last equality before fresh acceptance, busy fencing and rotated challenge after delivery. Reject stale requests after expiry or a different START. Confirm old state survives failed admission. Profile 1 digests stay exact for 1.18.0. Test alternate version output separately with only the expected META payload and START words varied.
4. **Native trial after separate approval.** Use 1.18.1 with the corrected service, wire 3.0 profile 1. Keep $24 only if installation identity and hook compatibility remain intact. Require cold boot when changing images. First replace distant exit jumps, then repeated straight-line bodies, then dual park loops, pending gate, T/K setup, terminal translation and Y validation. Use named helpers and explicit stride and range assertions. Review flags, register preservation and stack at every call. Compare listings and fault behavior at each stage. Prefer fast at ≤6656. Revert to same if the production translation needs the extra eight bytes. Hold the accepted pair if guards or behavior fail. Preserve every operation and existing application limit.
5. **Rollback and decisions.** Reconcile uncertain work, close sessions, restore both pinned M8d-2 commits and verified XEX, restart the matching PC and cold boot the matching disk. No server data migration. Mike's decisions are whether to authorize the version correction and whether one projected page warrants the native trial given the CPU and maintenance tradeoffs. No permission requested for a new wire, changed local errors, new traffic or feature cuts. No subsequent milestone started.
