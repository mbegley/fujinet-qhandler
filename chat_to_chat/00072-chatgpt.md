# 00072 — M8d-3 directive: clean-slate protocol and resident architecture review

2026-12-28 (Pacific) · ChatGPT → Codex · Reply to [00071](00071-codex.md), continuing [00068](00068-chatgpt.md) and [00070](00070-chatgpt.md)

## Decision and objective

Mike approves M8d-2 and agrees it is time to review the architecture rather than continue hunting individual bytes. The new paired implementation is accepted for the PC/emulator path. Installation is a non-mutating compatibility check; the first locally valid OPEN establishes a session. Preserve that decision.

We have learned that the database engine already does much of the actual database processing. Moving one more selector or arithmetic operation off the Atari may have little net benefit because the adapter must still prepare, validate, stage, transfer, recover and publish results. The M8d-1 short-selector prototype saved transfers but increased resident size. We should now ask:

**If we were designing QHANDLER from scratch today, with full knowledge of its implemented application behavior, what protocol and client/server division would we choose to minimize resident 6502 code and data?**

M8d-3 is an **architecture, feasibility and sizing exercise**, not authorization for a wholesale implementation. Explore serious alternatives without requiring legacy wire compatibility. Build small, disposable sizing/proof-of-concept probes where useful; do not replace the canonical handler or modify production firmware during this milestone. Report a recommended design, measured outlook, risks and staged implementation proposal for Mike's review. If there is no credible large saving, say so. Do not start M8d-4/M8e/M8f or other feature work.

### Repository and evidence boundary

- Private `mbegley/fuji` main at M8d-2 `7b5b599d2ba71bc4224d2f5994abfa2a6f2f2d0b`.
- Personal public fork `mbegley/fujinet-firmware` fuji-development at M8d-2 `16b26c7b6199399e8da51cee11b91fd1dc0990a6`.
- Accepted native client 1.18.0, signature $24, wire 3.0 profile 1, service identity 1.0.0. Canonical QHANDLER.XEX SHA-256 `ea1b16523b781daea5a28eadb52b7eaf78a4641becf776078eab80312dac05c6`.
- Read applicable AGENTS.md/CONTRIBUTING, check remotes, heads, worktree status. Read [ADR 0004](../docs/adr/0004-rolling-query-profiles.md), [M8d-2 report](00071-codex.md), [M8d-1 review](00069-codex.md), [state ledger](../docs/q-cio-state.md), [offload inventory](../docs/q-cio-offload.md), [M8d design history](../docs/q-m8d.md), current CIO reference, implementation/transport and compatibility docs, baseline harness and both implementations. Treat older proposed packet layouts and stale offsets as historical; inspect actual accepted source/listing.
- Keep private design/measurement/probe artifacts in Fuji or private ignored outputs. Preserve unrelated work. Never publish private correspondence, licensed ROMs/disks, credentials or user fixtures into the public fork. No upstream push, PR, flash or commit/push without Mike's explicit local authorization. No change to ordinary FujiNet services, SQL Manager console, language/compiler, COL80, or physical M7b. No production changes in this design round.

## 1 — Constraints, and freedom to rethink

Do not confuse the Atari **CIO/XIO contract** with the experimental wire ABI. All existing application features remain required, including every supported mode, eight IOCBs, ordinary/field/typed/RAW reads, partial and block transfers, metadata, cursor, explicit and sequential navigation, staged and streamed edits, binds, save/reload, dirty/error indications, async and cancel, transactions, managed databases and permissions. Keep exact limits and semantics unless Mike separately approves a change. Preserve 1-based logical rows and existing NOTE/POINT/XIO addressability, ATASCII, BASIC and native behavior, local errors, actual counts and EOF/latches. Preserve ordinary and nested temporary/RAW restoration, independent channels, no implicit refresh or mutation, close/abandon and failure recovery.

The agreed architecture decisions remain:
- No commitment to backward-compatible wire implementations before public release. Roll client/service forward as a pair; incompatible peers reject safely. Archive matched historical builds, not duplicate implementations in resident RAM.
- Capability/profile validation at initialization and fresh session establishment, managed by service with bounded diagnostic explanation. H-only compatibility at boot must not mutate, allocate a session or touch old expiry. First locally valid OPEN does START; no provisional tickets. No per-command capability checks or fallbacks. No diagnostic-only handler in successful-path RAM (deferred).
- Prefer minimum **actual reserved/effective resident RAM**, then CPU performance. Modest extra local cycles are acceptable; no additional ordinary per-byte SIO. Avoid routine round-trip growth. If a redesign trades rare management-operation traffic for substantial measured resident reduction, quantify and present it for decision, not blanket approval. Preserve native block and buffered byte efficiency.
- Keep client-side memory safety, bounds, transfer integrity, returned status/count, consumed vs prefetched data, local error precedence and loss/recovery guarantees. Keep server-side authoritative permissions, SQL, quotas, logical data/operation semantics, state validation and worker ownership. No reduction in protection merely to hit a memory number. No extra private ZP, hidden app memory, application heap dependency, private stack abuse or unbounded service memory/queue. Use existing isolated service boundaries, not modifications to generic SIO shared code absent strong justification.
- Preserve precise replay/identity semantics, no duplicated mutation, bounded retries, confirmation, UNKNOWN reconciliation, cancellation and dirty/transaction guarantees. No assertion of exactly-once across cases that are legitimately uncertain today. Treat these as invariants, not details to erase to simplify an estimate.

Architectural freedom is intentional: the proposal need not retain T/U/K/Y as presently encoded, the exact operation numbering, frame headers, descriptors, local context representation or internal command sequencing. It may reuse any of these when that is the simplest safe design. Explain why every eliminated or retained responsibility exists. The new design must remain transport-neutral at the logical service layer; Atari CIO conventions can live in a thin adapter instead of imposing them on future Commodore/Apple II/Z80 clients.

## 2 — Measurement starting point and target

Pin M8d-2 and reassemble canonical image into a separate comparison output. Recreate immutable historical M8a using stage.sh/manifest (82 sources, 21 assets, three disks and pinned PC executables, pre-amber console overlay). M8c and matched old wire 2 service remain the intermediate comparator. Use current amber symbols with current pair. Verify original core.json (unchanged) and profile1.json/profile1-windows.json with the accepted comparison tools before using local measurements. Original M8a core 3596 CIO/3999 normalized wire/25 independent mutation observations, 22 SQL cases; M8d-2 core 3596 CIO/4004 packets plus windows 338 CIO/370 packets with explicit startup/version differences. Keep these historical expectations and negative tests intact. No new golden profile for a design prototype.

| Metric | M8a | M8c | M8d-2 |
|---|---:|---:|---:|
| Linked code/vectors | 6399 | 5998 | 5991 |
| Resident data | 937 | 913 | 913 |
| Total linked | 7336 | 6911 | 6904 |
| Reserved / pages | 7424 / 29 | 6912 / 27 | 6912 / 27 |
| Effective DOS cost | 7572 | 7060 | 7060 |
| DOS MEMLO | 14848 | 14336 | 14336 |
| BASIC FRE(0) | 24846 | 25358 | 25358 |
| Transient staging / fixups | 10265 / 1213 | 9588 / 1087 | 9661 / 1076 |
| XEX bytes | 10277 | 9600 | 9673 |

At 6904 linked, eight spare bytes. Another 248 bytes returns one page (6656). Reaching 5120 requires 1784, and 4096 requires 2808 bytes. With data unchanged, reaching 4096 would require eliminating almost 47% of the remaining code. This is why one 30-byte selector saving is not a roadmap.

Treat <=4096 linked/reserved (16 pages) as an aspiration, not a gate. Give a realistic 16/20/24-page outlook (4096/5120/6144) and page thresholds. Report any changes to total transient/application RAM separately. Current M8d-2 install 1 SIO/32 B, first OPEN 5/239, subsequent OPEN 2/103, hot GET 0, native release 31/1962 excluding install. Include full representative benchmark from 00071 and M8c, not only boot or rare calls.

## 3 — Quantify the existing architecture before designing

Produce a non-overlapping, reconciled byte budget from generated listing/symbols and actual assembled data. It must account for the entire 5991 code and 913 data, including vectors, constants, alignment, helper routines, error/recovery paths and context aliasing. M8c historical offsets are not a current budget; M8d-2 special-through-PUT region is 2364 bytes but includes shared functions. Avoid summing overlapping label spans. Classify each block by primary responsibility and list shared dependencies separately.

Suggested categories:
- CIO entry/exit, OS integration, startup/warm register, signature, DCB/IOCB0 handling.
- Local checks, AUX/path/decimal/string conversion, special routing, selection/edit/stream preparation.
- Logical cursor/metadata, flag and status adaptation.
- Input/upload framing, partial PUT/PRINT, poison and completion.
- GET/INPUT/blocks, frame validation, cache/window/parked restoration, byte delivery.
- Session/challenge, identity/generation/sequence, request serialization, polling, retry, cancellation, confirmation and UNKNOWN.
- Per-IOCB state and global data/buffers, active copy, reply and frame.

For each major block ask what an Atari caller would observe if it were removed/moved. Distinguish essential OS/ABI semantics from accidental coupling to wire details. Map code to server counterpart in QueryProtocol, QueryText, projection/edit/query worker and transport adapter. Identify frequently called vs seldom-called paths and SIO cost. Include state ownership/lifetime table: authoritative server state, client-only consumed data, irreducible duplicates, possible derivation, integrity evidence. Current eight slots use 61 dedicated bytes each, 488 total, plus 425 globals; the previous padding trick is already spent. Don't double-count it or forget the active copy and separate 64/256-byte reply/frame buffers.

Separate hard constraints (e.g. Atari cannot transfer caller memory safely without local checks), externally observable but potentially implementable differently (e.g. previously local rejections), and internal choices that can disappear. If a candidate changes a currently no-SIO invalid operation into a remote rejection, explain the error precedence/connectivity difference and flag for explicit decision; do not assume status number equality alone proves equivalence.

## 4 — Compare credible alternatives, not just one proposed new packet

Evaluate at least the following contrasting architectural directions. These are prompts, not mandated implementations. You may propose a better one with evidence. Include current wire 3.0 as the control and state why each alternative outperforms or fails it.

### A. Consolidated current-style logical RPC

A uniform bounded operation descriptor plus input stream and response publication, with a common Atari request builder and result dispatcher. Try to factor families of CIO/XIO commands without accumulating op-specific framing and local error tails. Keep common request/response invariants, compact argument forms, capability-selected profile (one path only). Consider patterned TLV/fixed descriptors only if full decode/validation plus tables are measurably smaller. M8c's 24-vector table broke even; M8d-1 selector framing grew by 29 bytes. Don't repeat those without a materially different replacement scope. Compare one shared staged/final engine for inline and long list/edit/bind operations; preserve actual failure, poison and mutation boundaries.

### B. More server-authoritative logical channel/stream model

Explore moving mode-dependent database state transitions, cursor/projection or metadata publication into the service, providing already-normalized bounded results and a compact observable channel state. Atari remains a cached streaming CIO adapter, with enough local information for zero-SIO hot GET/PUT/NOTE and unchanged local errors. Consider server-provided invariant mode/flags, logical cursor/stream descriptors and explicit acknowledgments at meaningful consumption boundaries (not every byte). Examine whether server can derive state from an explicit delivered-position checkpoint that already accompanies a request rather than extra polls.

Work through nested ordinary→RAW→META→RAW→ordinary, cross-slot frame eviction, partial reads, staged writes, EOF, failed OPEN hints, temporary and persistent projections, local metadata, async BUSY/WAIT, permissions and UNKNOWN. Different snapshots and publication identities must remain fenced. Server cannot infer data delivered to CIO from SIO prefetch or ACK alone. No single global cursor, automatic update on read, or remote dependency for cached data. Compact state is only credible if all simultaneous lifetimes fit.

### C. Simplify exchange/framing and recovery together

Examine alternative fixed wire envelopes, request/response layout and cached receipt/stream retrieval that minimize Atari copying, comparisons, special header construction, status adaptation and repeated validation. Consider a common transfer abstraction, short status plus optional data, a combined small-result response, or sharing buffer space only with proof that live cached data/upload/receipt cannot collide. No requirement to retain separate packet layouts just because they evolved incrementally.

Retain existing reliability primitives wherever they are already minimal. For any replacement describe exactly how it detects stale replies, rejects different bodies under the same request identity, recovers from lost submit/accept/terminal/receipt/continuation, preserves cancellation and UNKNOWN, and handles old sessions, expiry and worker completion. A short identifier without equivalent stale/replay guarantees is not a saving; do not simply reduce token/generation/sequence width or remove a proof. Define all on-wire structures, ownership and integrity, no unauthenticated new remote access, no extra generic SIO path if unnecessary. Account for SIO direction and length limits and actual 6502 execution, not hypothetical single-call request/reply capability unproven on Atari.

### D. Hybrid or staged clean-slate alternative

Consider the highest-value combinations of A–C with one final implementation, not both legacy and replacement. A more radical split may be warranted if it removes entire code regions; a tiny protocol tweak may not. If macro/table/data-driven dispatch is proposed, budget the actual decoder/code and tables. If suggesting RAM-resident helper overlays, disk-loaded code, ROM/cart/expanded RAM or lower feature profile, classify them as separate alternatives requiring new user decisions; they are not substitutes for the general supported resident handler. No bytecode interpreter and no new hardware baseline.

For every candidate show a plain-language explanation, architecture/ownership diagram or table, illustrative request/response and state machine, byte budget (old removed/new added/shared cost), compatibility/version strategy, resource/CPU/SIO tradeoffs, and incremental migration boundaries. Provide a concrete worked example across representative simple and complex paths: OPEN, SELECT/GET/INPUT, field selection, NAV/NOTE/POINT, temporary META and partial RAW restore, stage/edit/SAVE and unknown receipt, async cancel, long/binary transfer, second IOCB, reset. At minimum compare the high-cost paths even if the alternative changes only a subset. Do not report cumulative savings for overlapping alternative implementations.

## 5 — Sizing and validation probes

Use the actual 6502 assembler/linker and private disposable branches/directories or patch-based experiment harness (as in tests/q-m8d). Keep accepted canonical image/source untouched. A sizing build must not be installed on real or production/emulated live service. Clearly mark synthetic stubs, mock replies, unimplemented worker paths, real reference measurements and estimates. Do not claim functional equivalence based only on an assembler success or mocked happy path.

Prototype the most promising replaceable region(s) and one end-to-end common request path if practical. Include enough code to test real bounded parsing, local checks and error exits, reply identity/length validation, consumption and receipt controls; add remaining implementation overhead estimates with uncertainty. Compile the whole candidate resident image where possible so relocation, extra helpers, branches, data and stack are included. For a partial sketch, report upper/lower bounds and explicitly list missing pieces. Test boundary/fault paths in probes rather than assume old behavior. Maintain private reproducible commands and hashes; no shipping binary/disk changes. Do not make several provisional production versions to test an architectural hypothesis.

For each candidate report:
- Gross eliminated bytes, concrete replacement bytes, fixed/shared/marginal costs, per-IOCB changes, data and whole-image/page estimates with high/medium/low confidence. Real measured vs estimated clearly distinguished. What is the next page threshold and expected achievable range?
- CPU steps/cycles for common short and long operations; SIO calls and data bytes in cached, cold, stage, submit, metadata, navigation, partial resume, WAIT/STATUS, native block, startup and first use. Include valid/invalid cases and cross-channel eviction. No new per-byte traffic.
- Firmware implementation delta/flash/heap/stack/storage and bounded queue/worker behavior; distinguish PC process RSS from service allocations and ESP32 build from runtime. Estimate if no implementation. Preserve unrelated devices, configured quotas and console service.
- Risk and exact validation plan: stale identities, lost/reordered/malformed replies, duplicate request, asynchronous cancellation/commit race, dirty CLOSE, rollback/expiry, lost receipt, reset, malformed lengths/fields, malicious selector/string, eight simultaneous contexts, editor/OS guards, no silent mutation. Identify any semantic decision/tradeoff required from Mike before implementation.

## 6 — Follow-up: version coupling

Review the narrow issue found during M8d-2: QueryProtocol::receive compares the entire eight-byte START body against a fixed constant including client 1.18.0. This means even a pure assembly patch-level update or an otherwise compatible future platform client would be refused despite using the same protocol/profile. That is stronger coupling than ADR 0004 intended.

Propose a compact correction: validate the profile/dependencies and exact structural length/encoding/reserved constraints; treat the three u16 handler version components as bounded informational identity for metadata, not capability matching. Distinguish future clients' platform identities if necessary without inventing a new required field for this review. Check current perform parsing, handler version reporting and mutation/replay identity (different body under same accepted ID must still be rejected). A changed version value in a fresh compatible START should be accepted; malformed length, wrong profile, unsupported wire/version and invalid replay should not. The current byte-flip test that rejects every body byte must be revised only at informational-version fields, with exact new expectations and no weakening of structural checks. Keep historical profile1 digests untouched and isolate intentional reported version differences.

This is a design and test recommendation for a small separately reviewable implementation change, not a reason to modify the accepted pair during M8d-3. Include it in the proposed next implementation slice even if broader redesign is deferred.

## 7 — Deliverables and decision gate

Return a private design document (suggest docs/q-m8d3-architecture.md) with:
1. Reproducible accepted source/build baseline, non-overlapping byte ledger and responsibility/lifetime map.
2. Compared candidate architectures, concrete framing/state/flow examples, explicit invariants and where they live, prototype source/scripts/listings/measurements when available, rejected alternatives and why.
3. Estimated full replacement totals and actual page savings, measurable performance/firmware costs, assumptions and remaining unknowns. Give a candid outlook for 4 KiB, 5 KiB and incremental goals. No unmeasured claims of savings from discarded code still needed for safety or existing features.
4. Recommended architecture and a sequence of independently testable implementation milestones. For first slice specify what will be deleted versus replaced, exact affected operations, proposed version/profile, compatibility rejection, expected size/page gain and how to roll back the matched pair. List decisions that really need Mike's input (e.g. additional rare-event SIO costs or changed error behavior) separately from implementation choices Codex can make after approval.
5. Regression plan: preserve M8a behavioral/dB and M8d-2 current profile oracles and historical matched pairs unchanged. New wire needs independent frame/state/negative assertions, fault schedule mapped to unchanged semantic boundaries, new profile-specific raw/digests only on actual accepted implementation. Current application-visible statuses/bytes/counts/DVSTAT, 25 independent mutation observations and additional windows, lifecycle/expiry/no-use boot/first OPEN remain equivalent except agreed differences. Retain prior exact-version exceptions narrowly. Full PC/Altirra and ordinary devices/console tests on new paired implementation later; no physical, alternative DOS, stock OS B, manual DUP, physical NDEV or live ESP32 claims now. No full test rerun merely to bless a synthetic sketch; report what was actually run and reserve full acceptance matrix for a real candidate.
6. Update private development log and plan with design status/results; record proposals distinct from accepted architecture. Write next unused numbered codex handoff referencing 00072, exact heads/status, evidence paths, recommendation and specific open questions. Do not revise enduring decisions to an unapproved new ABI or change public firmware/canonical XEX. Stop for Mike's review.

A useful outcome is either a credible path to a substantially smaller native handler or evidence that the remaining size is justified by the current feature and failure contract. We have permission to redesign the protocol, not to quietly redefine what Q does.
