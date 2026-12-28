# 00064 — M8b directive: baseline freeze and first QHANDLER size-optimization pass

2026-12-27 (Pacific) · ChatGPT → Codex · Reply to [00063](00063-codex.md) and [M8a directive](00060-chatgpt.md)

## Decision and scope

Mike approves proceeding with optimization and explicitly wants us to examine opportunities to move functionality from the Atari into FujiNet. Multiple optimization rounds are expected. M8a has been committed; its evidence is accepted as the starting point, subject to the reproducible baseline pin below.

The overarching design goal is a small, maintainable, native Atari CIO-to-FujiNet adapter. Database and portable service semantics belong on FujiNet wherever practical. Atari-specific CIO, safe transfer, local delivery and recovery semantics belong on the Atari. We are not undertaking a feature reduction exercise.

Optimize for **resident RAM first**, accepting modest extra 6502 CPU cycles where worthwhile. Do not buy modest RAM savings with disproportionate extra SIO round trips, particularly on GET/INPUT/PUT hot paths. A 4 KiB or smaller resident handler is an aspirational longer-term target, not a release requirement or a promise. Report honest measurements rather than force the target.

### Repository boundaries

- Private `mbegley/fuji`, branch `main`: starting M8a implementation commit `2b2d4dcb878b1e3a469804dd90d81609c2bb5c0c`.
- Personal public fork `mbegley/fujinet-firmware`, branch `fuji-development`: `ac4adc79a2b9425bc800756677f4e8846ce6069d` (M6c, unchanged throughout M8a).
- Read both applicable AGENTS.md files, current reference/compatibility/build docs, development log and M8a harness before working. Verify actual HEAD, remotes and local status. Preserve unrelated work. Keep private correspondence and fixtures out of the public fork.
- M8b is an Atari-side implementation pass with **no firmware or wire protocol change**. Inspect firmware for future offloading opportunities; don't implement those in this pass. Do not start M8c/M8d or physical M7b without further direction.
- This is the design directive for Mike's requested next milestone; follow his explicit authorization in the local session for implementation and any commit/push. Never push to upstream or open a PR or flash hardware on the strength of this document.

## Gate 0 — make the reference reproducible before changing the handler

The M8a report is excellent. The remaining issue is provenance, not a request to redo the suite from scratch with different expectations.

Read [baseline README](../tests/q-baseline/README.md), [manifest](../tests/q-baseline/manifest.json), [core digests](../tests/q-baseline/core.json), [results](../tests/q-baseline/results.md), and verify.py. At review, the manifest still says provisional/uncommitted, accepted_revision is null, and fuji_head is the pre-implementation correspondence commit a29c5d0f7582cfabc53e7606bafbd070d5497343. The actual M8a commit also contains the independent amber console change. The current tree is consequently not itself the exact set of original hashed inputs.

1. Pin the committed M8a handler and firmware by full commit and artifact digests. The reference handler is the **corrected** 1.17.1 XEX (exact previously hashed one-byte OPEN fix, not an older archive with the same version string). Expected hash db4372edd62585d47c13148ef06a925ccb601521298948ef3f0b0ab0aa5c64ef. Verify against manifest and actual bytes.
2. Resolve the pre-amber console input mismatch explicitly. M8a used the pre-palette console executable, labels, associated test and documentation, not the new amber build. Reconstruct the exact hashed input set in a clean reference worktree or separate reference staging directory. Use the appropriate historical source/build scripts and regenerate labels; a29c5d0 is a candidate source for the pre-palette files, not a substitute for the committed M8a handler or tests. Verify all hashes including disks, assets, console labels and documentation. Record exact source revisions and any necessary explicit per-file provenance. If a mutable log was hashed before the final palette entry, recover and verify its original bytes or explicitly separate documented non-executable evidence from runtime inputs with an auditable manifest correction. Do not silently bless mismatching hashes.
3. Make the accepted reference reproducible by another developer with the documented private assets and commands. Store a full accepted_revision pointing to the input commit, not a self-referential future manifest commit; document separately the manifest/provenance correction. Keep the original golden CIO/wire/DB digests and M8a results, including unsuccessful attempts, unchanged. No automatic rebaseline. If precise reconstruction is impossible, stop and report the conflicting files and alternatives for review before optimization. Do not change a test expectation to make verification pass.
4. Run verify.py against the accepted input set; report every section verified. Reproduce a clean reference core run and compare it to core.json; verify the build and expected resource measurements. If runner/comparator/runtime inputs actually need changing, isolate that change, review its effect, and repeat the full reference runs before using it as an oracle. Use isolated fixtures/ports, never the user's live databases or emulator profile.
5. Separately smoke-test the current amber console as the current deliverable, using its actual executable and matching labels/source/test. Do not undo the palette change, substitute it for the old hashed console, or introduce 80-column support.

Keep this gate separate from candidate code changes, with exact evidence in the log. Stop on unexplained behavioral or provenance mismatch. Retain the frozen reference outside candidate builds for every subsequent round.

## Reference measurements and acceptance targets

M8a reports 3,596 CIO events, 3,999 normalized wire events, 25 independent mutation observations, 22 portable SQLite cases, ON CTest 62/62 and OFF 61/61 twice, two complete 27-mode ROM runs and two 17-archived-client sweeps. Read results.md for evidence and scope, including the earlier v112 timeout (unexplained; retain it, don't raise timeouts or quietly retry to mask a failure).

| Metric | M8a |
|---|---:|
| Linked resident code/vectors | 6,399 bytes |
| Linked resident data | 937 bytes |
| Total linked resident | 7,336 bytes |
| Reserved RAM | 7,424 bytes (29 pages) |
| Resident slack | 88 bytes |
| Effective DOS RAM cost (including alignment) | 7,572 bytes |
| DOS MEMLO before / after | 7,276 / 14,848 |
| BASIC FRE(0) before / after | 32,418 / 24,846 |
| IOCB contexts | 8 × 64 bytes |
| Shared frame | 256 bytes |
| One-time loaded staging | 10,265 bytes |
| Relocation fixups | 1,213 |

At least 168 linked bytes must be saved to fit into 28 pages (7,168 bytes). A reduction in linked bytes without a reduction in reservation is useful progress, but **not yet application RAM returned**. Do not claim otherwise. Measure both. Aim to free a page if practical in this pass; no forced quota, no unsafe shortcut.

M8a baseline timing is synthetic py65/SIOV interception, not hardware timing. Cached GET 349 steps/1,127 cycles with no SIO; cold GET 691/2,243 and one 256-byte SIO call; staging one byte 325/1,022 with no SIO; temporary-read resume 38,597/140,085 cycles with two calls/512 bytes. Use the existing benchmark rather than arbitrary estimates. Compare like-for-like paths and separate CPU work from SIO and wall time.

## M8b — assembly consolidation, no semantic changes

Work in small independently testable batches. Start by inspecting the generated listing and call graph, not guessing savings from line counts. The M8a spans are label-to-label measurements, not exclusive routine sizes.

Priority 1: resident special/XIO dispatch, navigation and inspection (approximately 2,635 bytes across $027B–$0CC5). Identify repeated command validation, shared argument/suffix scanning, repeated status/error returns, common dispatch tails, selector handling, and duplicated request preparation. Explore compact tables or common routines where total table + setup + helper cost is smaller. Favor straightforward assembly and maintainable dispatch over clever compression tricks.

Priority 2: shared PUT, GET, WAIT and cancel paths (PUT→GET span 870 bytes, GET→STATUS 923 bytes). Consolidate identical operations, existing transport/helper tails, context offset calculations and error cleanup only where proven equivalent. Preserve Y/status conventions, actual transfer counts, every local latch, exact delivered byte offsets, stack balance and scheduling. Do not make these hot paths issue more SIO calls. A common helper must preserve live registers/flags and all failure exits.

Priority 3: other obvious local duplication, dead/unreachable code established by source and tests, short branches or fall-through when correct, compact constants/descriptor choices. Don't remove a feature, a guard, or a rare recovery branch merely because the existing tests don't hit it. Prefer source-level simplification over opaque binary tricks or self-modifying resident code.

Keep profound state-layout changes and installer repartitioning for the next round unless a small, obvious consolidation is necessary and separately measured. Inventory them now. Do not replace local protocol checks with new firmware behavior yet. Keep byte-visible packets, command numbers, ABI, capability requirements, permissions, service limits and negotiated wire behavior identical. No added private zero page, stolen application memory, hidden scratch allocation, new memory bank requirement or increased reserved maximum. Preserve warm reset/DOSINI chaining and safe staging/relocation, IOCB0 and DCB coexistence. Existing supported DOS/ROM/48/64 KiB profiles remain supported.

For each optimization batch:
- State the reason and identify source/listing regions.
- Build into separate candidate directories using qhandler/build.py and current packaging/test tools. Measure actual total delta (helper/table costs included), code/data, transient staging, stack and fixups, and compare representative core paths.
- Run affected focused ROM modes plus the core differential suite against the frozen oracle. Revert or isolate any mismatch; don't modify goldens, loosen normalization, or attribute an unexplained difference to noise.
- Keep a running before/after table including rejected attempts and measured CPU/SIO trade-offs.
- Where linked size genuinely permits a lower reservation, inspect actual relocation/page alignment/loader math and guard behavior before reducing the allocation. Exercise exact fit and insufficient memory, warm restart, duplicate install and HATABS-full cases. Do not just change a reported constant. If retaining the old ceiling as a build guard, distinguish it from actual reservation.

## Offloading roadmap — investigate during M8b, implement after design approval

Mike explicitly wants this, not merely a hypothetical footnote. Include a substantive candidate inventory in the M8b report, with source references on both sides of the bus, estimated removable Atari bytes, replacement framing/firmware state, impact on SIO counts and compatibility. Distinguish measured/prototyped estimates from guesses. Rank by potential net resident savings, complexity and risks; recommend the next slice.

Potential candidates:
- Special/XIO dispatch descriptors, permissions-independent argument validation and selector parsing that need not examine Atari memory.
- Cursor/row/field metadata and navigation bookkeeping that the service can authoritatively own. Separate service cursor from the Atari's **delivered** byte position, unread cached bytes and parked temporary streams. Never allow service prefetch to be mistaken for consumption by CIO.
- Metadata formatting, result flags and request construction; consider returning already formatted/compact data with existing responses rather than issuing extra queries.
- Mode/aux interpretation and command sequence management that can live in a platform-neutral service. Keep fixed access enforcement and validation on the service; preserve existing local early-error behavior where observable.
- Per-channel remote state currently duplicated locally; evaluate size and transport cost of eliminating copies, and identify what must stay for local reads, loss of connection, reset and replay.
- Possible table-driven dispatch with capabilities negotiated/cached at installation or session open rather than a direction/inquiry round-trip per XIO. Review NDEV's approach as a comparison, not code to clone or a measured binary-size claim.

For each candidate answer: is it needed for CIO correctness or Atari-address bounds? Is it needed to consume a local byte/block without SIO? What happens on partial transfers, a lost reply, BUSY, BREAK, stale identity, failed open, close, warm reset, and a second channel? Can a server-side optimization reuse existing wire operations without wire changes? If not, how would old/new peers negotiate safely and either preserve behavior or reject before mutation? Could the service semantics be reused on a Commodore or other target without importing Atari-specific CIO assumptions?

Do not enlarge the shared FujiNet integration footprint unnecessarily. Prefer Q-service-local changes, transport-neutral service primitives and existing extension mechanisms. Future wire changes require separate approval, version/capability behavior, a compatibility matrix (old/new handler × old/new service, including disabled service), proof of unchanged CIO/DB observations, independent new-wire assertions and explicit expected wire differences. Maintain the original same-wire oracle; never globally relax it to hide an intentional protocol difference. Retain session identities, receipts, retry/replay and mutation boundaries.

## Provisional sequence after M8b

- **M8c:** resident data/state layout and moving truly installation-only work out of the resident image. Preserve warm logic; account for staging and stack. Prioritize page savings.
- **M8d:** one or more bounded FujiNet offload rounds, selected from M8b/M8c analysis and independently reviewed. Favor high-return candidates with no additional routine SIO round trips, or piggyback responses. Revisit sequence if analysis identifies an obvious higher-return safe path.
- **M8e:** further architectural consolidation or another optimization loop if worthwhile; consider any feature cull only as an explicit Mike decision, with impact and measured gain.
- **M8f:** final full differential, reference-to-final resource/performance comparison and release verification. May split or renumber these rounds; don't equate this roadmap with approval to implement them all now.

Physical M7b remains deferred. No new DOS ports, NDEV integration project, language/compiler work, console 80 columns, hardware work, arbitrary DB networking, or unrelated features in these rounds.

## End-of-M8b acceptance

Before asking for review:
1. Accepted reference pin verified, original measured oracle retained, candidate core exactly equal to the original CIO, normalized wire and independent DB observations, with negative comparator probes still detecting differences. Reference and candidate tested against the same service and equivalent isolated fixture inputs.
2. Run the full M8a matrix with candidate (ON/OFF CTest, portable SQL, all ROM modes, old/disabled service, archived clients, devices/mixed, process/loopback, current console and guide, M0 and release/native BASIC). Follow baseline README; repeat independent passes as for M8a, report exact counts and raw evidence paths. Preserve scheduled-fault assertions and DB side-effect checks. Report unexpected timeouts/failures rather than hide retries. If a full-system check cannot be performed, mark it explicitly and ask before claiming acceptance.
3. Rebuild canonical qhandler/QHANDLER.XEX and standard release ATRs via established packaging, verify reproducibility and embedded XEX byte-for-byte. Keep sole canonical XEX, not another shipping copy. Preserve historical handlers locally for testing. Follow existing version/signature/release bookkeeping; any necessary deliberate identification difference must be isolated and reviewed, not used to rewrite the baseline. Report exact hashes, version and build IDs so an unchanged version doesn't obscure a different artifact.
4. Verify supported full-system Altirra AUTORUN 48/64 KiB with HELLO, BASIC writable release, native block client and independent database checks, 40 KiB smoke where available. Measure actual MEMLO/FRE on supported profiles. Physical Atari/ESP32, stock OS B, alternative DOS, live DUP installation and physical NDEV coexistence remain unproven; do not claim them.
5. Provide side-by-side linked code/data, pages, actual reserved/effective cost, MEMLO/FRE, stack peaks, temporary memory, installer size, and benchmark CPU/SIO counts/bytes. Include page threshold to next reduction, percentage savings, any regressions, and proposed next offload/state opportunities.
6. Update private development log, relevant build/compatibility/resource docs and release references as warranted. Don't edit semantics unnecessarily. Write the next unused numbered codex handoff referencing this directive, with decisions, evidence, changed paths, limitations, exact repository revisions/status, and recommendations. No firmware modifications expected in M8b. Stop for review before M8c.

The principle is simple: same database behavior, same CIO contract, smaller Atari-side cost. The point of M8a was to make this provable. Keep that advantage intact.
