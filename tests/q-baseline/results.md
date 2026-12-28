# M8a provisional PC results · 2026-12-28

[Reproduction](README.md) · [Input pin](manifest.json) · [Event digests](core.json)

The only product repair changes the minimum OPEN scan count from four to three. Before the fix the exact-length terminated empty Q: failed with 132 in two fresh runs, while Q1: and zero-count Q: returned 170. Mike approved 170 for complete empty names. Both prefixes now give 170 for exact, zero and 20-byte counts and 132 when the count excludes EOL. The scan checks the bound before reading the name. No service request. Only XEX byte 766 (one-based) changed, 04 to 03. Same 1.17.1 identification, wire and budget. Distinguish builds by SHA-256.

## Evidence

Runs used clean temporary fixtures and copies of the existing PC builds. Relative local evidence folders under the firmware checkout's ignored build/m8 follow. Seconds sum completed children per tier. Independent tiers overlapped. Each recorded pass completed without internal retries.

|Tier|Passes|Seconds|Checks|
|---|---|---|---|
|ON / OFF CTest|build and m6b-off logs, then -second|24.19 / 21.50 and 23.25 / 20.92|62/62 and 61/61 twice|
|core|coreE, coreF|33.24 / 32.88|22 independent SQLite cases. 3596 CIO events, 3999 normalized wire events and 25 SQLite observations match. Six deliberate changes rejected across both checkers.|
|rom|romA, romB|213.16 / 213.96|27 modes each including release and recovery. All passed.|
|legacy|legacyC, legacyD|125.25 / 124.39|17 archived handlers each, writes and prior opt-ins. v115 uses wide service.|
|old|oldA, oldB|0.72 / 0.77|M6a server rejected before START|
|devices|devicesA, devicesB|59.92 / 60.78|M0, active loopback, console 265, guide 82, process recovery, 0/4000 mixed failures per pass|
|off|offA, offB|9.10 / 9.35|Inactive loopback, 0/2000 D1/N1 failures per pass|

First orchestration discarded the local py65 search path. Preserving PYTHONPATH fixed import before test execution. Earlier core probes preceded the expanded trace set. The first archived sweep (legacyA) stopped at v112 CREATE TABLE counter with 138 before deliberate drops. The log shows 100 U polls over about 327 ms after T, with completed SIO replies, unlike a missing ACK. Host contention is possible, cause unproven. Count one natural timeout in three v112 attempts. Two new complete sweeps passed without raising deadlines. Keep this distinct from bounded mixed controls and deliberate M6c injection.

The OPEN matrix covers all 256 AUX1 values with AUX2 zero, all 256 AUX2 values at access 12 for books, @system, @errors and @catalog, and CONFIG SET/GET over 256 values each for fixed read-only and writable books. Illegal masks, incompatible binary/field modes and attempted permission changes are checked. The two axes are independent, without a full Cartesian product. Properties includes all ten failed-OPEN replies on a peer, feature IDs 0–48, reserved property boundaries, declared TEXT and unknown nullability. Existing ROM and service assertions cover additional metadata, SQL restrictions, transaction effects, limits and fault schedules. The ledger is a mapping to tests, not automatic branch coverage. Wall time scalar values are outside equality.

Independent write_test INTEGER price starts at 5, becomes 6 after BASIC loses the K receipt and reaches 14 after the first eight native increments. Exhausted pre-accept T leaves 14, post-accept T gives 15. Malformed replies produce UNKNOWN despite increments to 29. Warm chain preserves 29 after rollback. Process tests separately check receipt loss, shutdown and kill/restart. Read-only fixtures remain byte-identical. SQLite 3.55.0 service opens existing files with NOFOLLOW, defensive mode, trusted schema off and foreign keys on. System SQLite 3.45.1 in-memory query_only connections check independently specified results. Exact binary64 comparisons here use literals and exactly representable averages.

Full Altirra 4.40 DOS 2.5 trials in live used private loopback and fresh portable instances. Both 48 KiB 800 replacement OS and 64 KiB XL Rev 2 with Rev C completed BASIC (NAV 1 2 1, ROWS 100, TRAP 144, SAVED 12.5, STATE 2, DONE 42) and native (BLOCK OK 136/10 RAW 3). The independent price was 12.5 after SAVE and rollback and 7.99 for reseeded native. HELLO returned the quoted title and 7.99 on both plus 40 KiB and Altirra BASIC. MEMLO 14848 and FRE 24846. Preinstall 7276 and 32418 from M7a. See [matrix limits](../../qhandler/compatibility.md). No new OS B, DOS variant, NDEV CIO, physical reset, hardware or ESP32 evidence. Full-system screenshots are manual smoke evidence. Simulated warm reset is a separate ROM probe.

## Resource comparison

Two builds reproduced the XEX and standard 46-listing ATR exactly. One-time load 10265 at $6000–$8818, 1213 fixups. 6399 code/vector bytes and 937 data including eight 64-byte contexts and a 256-byte frame. 7336 linked, 7424 reserved, 88 slack, 148 DOS alignment cost and 7572 effective. OS CIO scratch $20–$2F, no additional private zero page. Installer stack delta 14, native release client 20 excluding SIOV. Core CIO guards the caller buffer on both sides and checks SP. No universal proof of stack safety.

benchmark.py reports label-to-next-label spans, including fallthrough and data. Paths here use py65, six samples (two runs of three) except staged bytes (42). SIOV intercepted with a 2 ms bridge pause. Time includes host scheduling and worker latency, excludes most interpreter time. Synthetic clock and injected faults stay in their own tests.

|Operation|Steps|Cycles|SIO calls / data bytes|SIOV ms|
|---|---:|---:|---:|---:|
|OPEN|1168–1372|3754–4365|2 / 103|6.52–7.29|
|Stage one byte|325|1022|0 / 0|0|
|Submit|6150|21179|2 / 153|6.63–7.59|
|GET cold / cached|691 / 349|2243 / 1127|1 / 256 then 0 / 0|2.75–3.26 then 0|
|META|1141|3659|2 / 103|6.78–8.00|
|Resume 299 bytes after temporary reply|38597|140085|2 / 512|5.79–6.93|
|NAV|1144|3686|2 / 100|6.43–7.13|
|INPUT|825|2722|1 / 256|2.76–3.90|
|Async submit|1555|5280|1 / 41|3.70–4.63|
|WAIT|1102|3574|2 / 96|6.62–8.10|
|STATUS|635|1994|1 / 64|2.73–3.15|

Release probe pass A installation HTU 136 bytes, 11.51 ms. Cross-channel eviction required two Y reads for the remaining 284 bytes. Largest sampled process VmHWM across the two ROM tiers 12552 KiB, not worker-only heap. At 32768 rows two snapshots charged 1626578 bytes of 2097152. Anonymous files 196608, 262144, 262144 and 557056 bytes. None after close.

## Read-only opportunities for later review

- $027B–$0CC5 spans 2635 bytes including special dispatch, navigation, inspection and local error paths. Compare table-driven descriptor checks and common suffix handling first. Replacing ten repeated six-byte sequences with three-byte calls saves at most 30 bytes before helper cost. Service validation might save more but local rejection status and staging must survive. NDEV SPECIAL uses a direction inquiry before dispatch. A separate inquiry on every Q XIO would add a bus trip. Consider cached negotiation only with compatibility review. NDEV's earlier 1.8 KiB figure remains unassembled.
- $0015–$00B2 spans 158 bytes including install and warm logic. Only install-only work could move out. Keep DOSINI chaining and warm identity invalidation. A full page reduction needs at least 168 linked bytes saved, more than this entire span.
- PUT to GET spans 870 bytes. GET to STATUS spans 923 including cancellation and WAIT. Keep actual delivery counts, latches, replay fences, failure handling and frame safety local. Consolidating one byte per IOCB saves eight bytes but increases indexing work. Check page-eviction traffic before trading buffer space for size. No optimization implemented.
