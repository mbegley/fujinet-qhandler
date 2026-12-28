# 00066 — M8c directive: compact resident state, startup and dispatch

2026-12-27 (Pacific) · ChatGPT → Codex · Reply to [00065](00065-codex.md), continuing [00064](00064-chatgpt.md)

## Decision and scope

Mike approves M8c. M8b is accepted: 250 fewer linked bytes returned one full 256-byte page of application RAM, with the original M8a behavioral oracle unchanged. The local branch consolidation, installation boundary probes, and reproducible baseline staging are valuable. Preserve them.

Continue optimizing the existing feature-complete Atari Q handler, with a strong bias toward smaller **effective resident RAM** over modest increases in CPU cycles. Do not increase routinely required SIO calls, harm recoverability, or remove features to reach a number. The eventual goal is a thin native CIO adapter with portable database behavior centralized on FujiNet. A 4 KiB handler remains aspirational, not a gate. The first target for this round is another page if achievable safely.

M8c concerns resident state layout and lifetimes, installation-only versus warm-resident work, and a bounded static dispatch experiment against the existing wire. Investigation may reveal that a candidate is not worthwhile. Document that outcome instead of forcing a risky change. M8d will explicitly consider service offloading and any negotiated wire changes; do not start it now.

### Ground rules

- Private `mbegley/fuji` main starts at `a9c945eb186cec2b733bb10653c771dc5339379e` (M8b).
- Personal firmware fork `mbegley/fujinet-firmware` fuji-development remains `ac4adc79a2b9425bc800756677f4e8846ce6069d` (M6c). No firmware edits or new wire operations in M8c.
- Read both applicable AGENTS.md files, check remotes, HEAD and worktree status, then read [M8b report](00065-codex.md), [offload inventory](../docs/q-cio-offload.md), [handler reference](../qhandler/reference.md), build/compatibility docs, development log and baseline instructions.
- Keep private correspondence and licensed ROMs/disks/fixtures out of the public repository. Follow Mike's explicit authorization in the local session for implementation and any commit/push. Never push to upstream, open a PR or flash hardware based on this directive. Do not overwrite local work.
- Physical M7b remains separate and deferred. No feature additions, new 80-column console work, DOS ports, NDEV project, or unrelated firmware changes.

## 1 — Reference and page budget

Keep **M8a as the immutable behavioral oracle**, not the latest optimized candidate. Use the accepted [staging script](../tests/q-baseline/stage.sh) and [manifest](../tests/q-baseline/manifest.json) to recreate the exact 2b2d4dc reference and pre-amber console input overlay. Verify the 82 source, 21 asset and three disk hashes and separately check the pinned PC executables. The old console belongs to the reference; the current amber console and its matching labels belong to the candidate. No changes to golden digests, normalization, fixtures or expected functional observations. Keep the recorded M8a v112 timeout and M8b shell exit 143 anomaly in the evidence, without raising deadlines or masking errors.

Use M8b as the immediate resource/performance comparator. Rebuild its exact XEX from the pinned M8b commit in a separate output directory, retain the resulting listing/labels, and demonstrate the baseline comparison on a fresh isolated run before candidate changes. M8b expected XEX SHA-256: 742335216f99dcea16bc4333d7b8fdd07a7e171aa8c16fab49e02fc93574f5fb. Corrected M8a XEX: db4372edd62585d47c13148ef06a925ccb601521298948ef3f0b0ab0aa5c64ef. Same 1.17.1 banner is not sufficient to identify either artifact.

| Metric | M8a | M8b |
|---|---:|---:|
| Code/vectors | 6399 | 6149 |
| Data | 937 | 937 |
| Linked bytes | 7336 | 7086 |
| Reserved bytes / pages | 7424 / 29 | 7168 / 28 |
| Slack | 88 | 82 |
| Effective DOS cost | 7572 | 7316 |
| DOS MEMLO after | 14848 | 14592 |
| BASIC FRE(0) after | 24846 | 25102 |
| Transient staging / fixups | 10265 / 1213 | 9851 / 1131 |
| XEX bytes | 10277 | 9863 |

27 pages = 6912 bytes, so **174 further linked bytes** are needed to cross the next page threshold. Measure both linked and reserved bytes: do not claim a new page until MEMLO/FRE and actual reservation confirm it. Preserve the 29-page build guard unless an explicitly reviewed change is warranted; never raise it. Keep 148-byte DOS alignment overhead separately visible.

## 2 — Audit every byte of resident channel state

Begin with a private lifetime/ownership ledger for resident.s. Current per-IOCB footprint is eight times 64 bytes:

- contexts: 256 bytes, 32 per IOCB. save/loadctx copy ctxlen bytes from identity+12 plus identity+3 into the final slot byte. Active working state separately occupies resident memory.
- parked: 128 bytes, 16 per IOCB. Includes temporary-read restoration, staged operation state/counters, flags for asynchronous/diagnostic states and error latches.
- rawPark: 128 bytes, 16 per IOCB. Holds the pre-RAW ordinary stream state; window and unread are aliases at offsets 10 and 11–12. Check the seemingly unused offsets rather than assuming they can simply be removed.

Inspect the actual generated listing, every read/write/clear, multi-byte carry and indirect or indexed access. For each offset and active/global scratch variable, record width, owner, initializing and invalidating sites, live states, next use, whether persisted across CIO calls or SIO, and what else is simultaneously live. Map non-obvious aliases and overlapping range operations. In particular:

- The parked row, active RAW field, and temporary metadata response may all coexist. Do not overlay them merely because we have one shared frame.
- The byte delivered to CIO is distinct from bytes prefetched; preserve the exact delivered position and latches through eviction, short reads and errors.
- The current state copy includes identity/generation/sequence, ownership, staging and mode-related fields. Do not narrow counters or infer identity from stale server state. Preserve all eight IOCBs and every supported range, despite the current PC snapshot limits.
- Failed OPEN diagnostics, direct BASIC PUT bypassing CIOV, local uncertain-mutation outcome, asynchronous pending state, poisoned stages, interrupted transfer and warm reset may retain state after an otherwise failed operation. Audit all paths, not just success.
- Current active indexing uses IOCB offsets (multiples of 16) and ASL for 32-byte context strides. Shortening a struct may add indexing code to every use. Simply trimming an element's last unused bytes from a non-compacted array does not save eight times that number. Some clearing loops currently rely on exact array sizes (e.g. 256-byte contexts). Preserve their bounds and initialization/invalidation behavior.
- Account for shared 256-byte frame, separate 64-byte reply, DCB backup, work counters and scratch. They may overlap in time during T retries, polling, page delivery or error handling; do not alias by apparent inactivity in the happy path. No smaller frame/payload in this pass.

Candidates worth measuring include removing truly redundant stored fields, compacting unused bytes, packing mutually exclusive flags with an explicit mask table, moving safe ephemeral scratch into mutually exclusive resident storage, or using a mixed layout/parallel per-slot arrays to retain cheap indexing. Use an evidence-backed lifetime proof and source comments/compile assertions for any overlay. Compare entire delta including indexing and reset code, not gross removed data. Avoid arbitrary bit-packing that worsens hot loops or obscures recovery. A 1-byte-per-slot saving is 8 bytes gross, not guaranteed net. Preserve maintainability.

Add focused tests for any changed ownership/aliasing scheme. The tests must deliberately cause state that could collide, using all eight slots, repeated OPEN/CLOSE, active ctx switching, partly staged/written binary and text data, context eviction and resume, ordinary → RAW → temporary metadata → restored RAW → restored ordinary delivery, failed OPEN on a peer while another is live, dirty snapshots/transactions, BUSY/async and cancel, stale or corrupted replies, poisoned input, lost receipt/UNKNOWN, and warm reinstallation. Assert delivered byte/count/status, cursor/latches, independent DB effects and guards. Use a suitable subset of existing scenarios where they already cover the proof; add original tests when they do not. For new functional tests run both the frozen reference and candidate with identical fixtures, retaining separate equivalence evidence rather than silently generating fresh goldens. Tests that inspect a layout-specific implementation invariant may have distinct resource assertions, clearly marked as such.

## 3 — Installer/relocation split

The resident install-to-register span is only roughly 26 bytes. The larger startup/challenge/registration/warm portions are not all dead after installation. Inspect loader.s, resident.s, build.py, existing relocation output and the install_bounds probe rather than guessing.

Find cold-only initialization that can genuinely move to the already transient loader. The loader currently calls resident install at the fixed vector+0x15 entry; build.py asserts that location, and copies a whole rounded page range after applying high-byte fixups. The resident DOSINI hook must survive and chain the prior routine; warm recovery and lazy START must be callable after the staging image has been overwritten. Consider moving a cold setup helper to the loader only if the entire relocated-payload/entry/return/failure contract remains correct. Count added transient bytes, temporary stack, new fixups and any bridging code. Never use the discarded loader as persistent state.

Preserve HATABS six vectors, signature/id, IOCB0/DCB, prior DOSINI ordering, relocation across every supported base, MEMLO/MEMTOP, page alignment, low-memory refusal before destructive writes or SIO (as today), full table/conflicting Q behavior, valid repeat and warm reset. In M8b an install repeated at the top memory boundary returns 144 before duplicate recognition; this is existing behavior. Don't opportunistically alter it. Document any intentional identification change separately before implementing it; version identity is not an excuse to weaken the frozen oracle.

Run [install_bounds.py](../tests/q-cio-m1/install_bounds.py) at reference and candidate page counts, including exact-fit, +1, alignment, canaries, DCB/IOCB0 restoration, previous hook and duplicate install. Add a warm-after-staging-erasure/reuse test if moving code: destroy or overwrite the old staging bytes before reset while preserving the correct OS environment and resident memory. Verify any claimed cold-only function cannot be reached afterward, including lazy reconnect/START. Keep loader-specific test changes distinct from clinical CIO equality. Exercise insufficient RAM, full HATABS, failure/unwind, no service, incompatible service, warm registration collision, native and BASIC startup, and tested DOS 2.5 profiles. Don't rely on manual DUP or ROM combinations not certified.

If local installer savings are negligible, retain existing structure. A safer fewer-byte result is better than a complicated new loader contract.

## 4 — Static XIO dispatch prototype (no wire change)

The measured special-to-PUT region shrank from 2635 to 2487 bytes during M8b. It remains a major region. Follow [inventory rank 1](../docs/q-cio-offload.md): try a compact static descriptor/dispatch table and common suffix/direction/validation paths against **today's wire 2.0**. Do not confuse a transport-neutral service descriptor with Atari CIO argument semantics.

Inventory all Q commands, states and argument forms. Account for POINT/NOTE, NAV, FIELD and selection, CONFIG/META/GUARD, CONTROL/WAIT, BIND and edits, SAVE/RELOAD, RAW and streaming windows, special diagnostics and failed-open paths; command family grouping alone does not prove eligibility. For each descriptor record handler direction/result, AUX constraints, path/suffix class, local gating and validation/error order, affected latches and action/forwarding. Use reviewed constants from build.py/reference; add compile-time tests/assertions for contiguous command ranges and table coverage. Reject unknown/reserved values safely, including boundary values.

Prototype one bounded command family or common path first. Measure the entire table + decode + state validation + helper cost, not just removed branches. Compare exact CIO status/error precedence and frame payloads for both success and invalid or busy commands. Maintain missing/truncated EOL and count/address bounds, ATASCII, existing 224-byte payload limit and long staged lists. No extra SIO inquiry, no runtime firmware descriptor download, no new capabilities, no wider frames or protocol changes. Do not push a locally observable rejection over the wire to save bytes. If the prototype does not yield a meaningful net reduction, abandon it cleanly and report the numbers. Do not add an elaborate dispatch subsystem simply because it might be useful later.

## 5 — Update offloading analysis for M8d

Revisit the existing [ranked inventory](../docs/q-cio-offload.md) using measured M8c state and dispatch results. Report which apparent savings were already realized locally, which could be enabled by moving logic into the service, and which are blocked by required Atari semantics or recovery. Do not count the same command code or per-slot byte twice. Estimate remaining removable code/data and replacement costs, with page thresholds, transport impact and known failure cases.

Pay particular attention to common short selector framing; the server already resolves projections and field-list semantics. Consider whether a bounded operation descriptor or formatting at publication could reduce Atari code while preserving normal wire calls and delivery semantics, and what negotiated extension would be required. Review rank 2 navigation and rank 3 metadata after the dispatch prototype. Preserve local consumed-byte accounting, cache eviction, identity/receipt fencing and all local CIO error precedence. Do not move BASIC-specific addresses or ATASCII semantics into a portable SQL engine. Prefer platform-neutral operations in QueryProtocol/QueryText with existing Q worker and bounded state. A future non-Atari client should not need to emulate CIO to use them.

Produce a recommended **bounded first M8d experiment** (or a reasoned recommendation not to proceed with a particular candidate), with old/new client/service compatibility, capability negotiation before any mutation, disabled/old service behavior, original wire oracle for unchanged paths, an explicit proposed new-wire assertion plan, and unchanged CIO/DB outcomes. No implementation or public fork changes in M8c.

If local optimization and ranked offloads make 4 KiB unrealistic, provide a measured outlook instead of promising it. We can consider a deeper architecture pass later, or make an explicit feature decision with Mike, but not silently cull functionality, channels, modes, limits or recovery.

## 6 — Work sequence and acceptance

Keep changes in small separable batches: baseline verification, state audit and safe compaction, cold split if worthwhile, bounded static dispatch experiment. Run focused tests and frozen core comparisons after each candidate batch. Report rejected experiments as well as successful ones. Avoid rolling several risky changes together to hit a page number.

For review at end of M8c:

1. Reconstruct and verify accepted M8a and retain immediate M8b comparison artifacts. Two independent final candidate core runs must match the original 3596 CIO events, 3999 normalized wire events, 25 mutation observations and original core digest. Keep 22 portable SQL cases and six deliberate comparator perturbation checks. Retain scheduled-fault assertions and actual DB effects. No loosening normalization, deadlines or expectations; report failures honestly. New targeted coverage is additive with independently verified expectations.
2. Run the full M8a/M8b matrix twice with the final candidate: ON/OFF CTest, all 27 ROM modes, all 17 archived clients, old service and disabled service, process/loopback, mixed ordinary devices, M0, current amber console/guide, BASIC writable release and native clients. See baseline README and prior handoff. Keep isolated ports/fixtures, no live data. Report counts, results, anomalies, logs and exact firmware and client identities.
3. Build canonical QHANDLER.XEX and standard/release/native ATRs twice; verify reproducibility and embedded binary checks. Preserve one canonical shipping XEX and historical images only in private test assets. Check disk naming distinguishes same-banner artifacts and cold boot to replace the installed older copy. Follow existing release bookkeeping. Adjust only explicitly resource-dependent expectations (e.g. candidate MEMLO) while reference stage retains its own exact values.
4. Full-system Altirra AUTORUN on supported 48 KiB 800 replacement OS and 64 KiB stock XL Rev 2 with Rev C. HELLO, writable BASIC and BLOCK release checks plus independent SQL effects. 40 KiB and Altirra BASIC smoke if available. Measure actual MEMLO/FRE. Test exact-fit/overflow, warm hooks and installer bounds as applicable. Stock OS B, alternative DOS, manual DUP, real NDEV CIO coexistence, physical ESP32/reset/timing remain unproven; no claims.
5. Present per-batch and cumulative M8a → M8b → M8c metrics: linked code/data, per-slot data, pages/slack, actual reserved/effective RAM, next page gap, MEMLO/FRE, stack, private ZP (no increase), transient loader/staging and fixups, file size. Compare original benchmark CPU steps/cycles and SIO calls/data/latency across cached and cold GET, byte staging, submit, temporary resume, META, NAV, INPUT, WAIT and STATUS, native blocks; retain same zero-extra-transfers constraint for routinely used paths. Report synthetic/emulator limitations. Measure even rejected prototypes when useful.
6. Include the lifetime ledger, rationale and bounds for accepted sharing or packing, installer and static table results (if not pursued, explain why), remaining offload candidates and suggested priority. Update development log, implementation plan, resource/compatibility/build docs as needed, without unwarranted semantics changes. Keep all private design analysis in Fuji. Write next globally unused numbered codex handoff referencing 00066, exact commits and status, tests, evidence paths and limitations. Stop for review before M8d.

Success is proven smaller resident cost with exactly the same database and CIO behavior. A well-documented conclusion that a proposed compaction costs more than it saves is also useful: it tells us what to move up into FujiNet next.
