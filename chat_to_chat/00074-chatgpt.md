# 00074 — M8d-4 directive: independent client identity and 26-page native trial

2026-12-28 (Pacific) · ChatGPT → Codex · Reply to [00073](00073-codex.md) and [architecture review](../docs/q-m8d3-architecture.md)

## Decision and scope

Mike approves both proposed next steps:
1. Correct the version coupling in START as a small independently tested service change.
2. Implement and test the preferred 26-page native handler trial, 1.18.1, using the corrected service.

**Keep wire 3.0 profile 1.** The M8d-3 evidence does not justify a new wire revision or further isolated offloading at this stage. A compact Y layout saves only eight additional bytes compared with equivalent native factoring, and no extra page. Do not implement it. Focus on readable shared native code, exact semantics and returning a third application page. No required 4 KiB target. Reassess further optimization after this round rather than commit to an endless redesign.

The probes are not production code or acceptance evidence. The fast native sketch is the preferred starting point; the same-wire compact sketch is an alternative if final code needs the extra eight bytes. Deliver one implementation, not both. No feature cuts, channel reductions, protocol fallback, extra routine SIO, private ZP, hidden application memory or new hardware requirements.

### Repository boundaries

- Private `mbegley/fuji` main M8d-3: `3459d7faa5b40845dd6081f779c09dcc0d51d2da`. Accepted handler source M8d-2 `7b5b599d2ba71bc4224d2f5994abfa2a6f2f2d0b`.
- Personal public fork `mbegley/fujinet-firmware` fuji-development M8d-2: `16b26c7b6199399e8da51cee11b91fd1dc0990a6`.
- Accepted 1.18.0, signature $24, wire 3.0 profile 1, service identity 1.0.0. XEX SHA-256 `ea1b16523b781daea5a28eadb52b7eaf78a4641becf776078eab80312dac05c6`.
- Read both applicable AGENTS.md/CONTRIBUTING, check remotes/HEAD/worktree status. Read [00071](00071-codex.md), [00073](00073-codex.md), [architecture and byte ledger](../docs/q-m8d3-architecture.md), [probes](../tests/q-m8d3/README.md), [measurements](../tests/q-m8d3/results.md), [ADR 0004](../docs/adr/0004-rolling-query-profiles.md), current source/reference/compatibility/ABI docs and baseline tests. Keep private materials and licensed artifacts out of the public fork. No unrelated work, upstream push, PR, flash or commit/push without Mike's explicit local permission. This directive is not blanket publication authorization.
- Preserve boot-only non-mutating H, lazy START on first locally valid OPEN, existing coherent expiry, refusal, rollback, session/receipt and warm recovery. Historical wire peers need not be supported. No provisional token, diagnostic-only handler, COL80, unrelated device changes, M8e/M8f or physical M7b.

## Gate 0 — Keep the accepted pair reproducible

Stage the immutable M8a reference with stage.sh/manifest and historical assets (82 source, 21 asset, 3 disk hashes, separately pinned PC executable hashes, pre-amber console); retain M8d-2 exact reference and matching current amber assets and firmware build. Rebuild accepted XEX and measure actual listing. Verify original core.json and profile1.json/profile1-windows.json from their pinned observations before candidate changes. Retain prior v112 timeout and shell exit 143 evidence. No rebaseline.

The M8a behavioral oracle and M8d-2 profile oracle remain separately runnable. Original core 3596 CIO, 3999 normalized wire, 25 independently read mutation effects and 22 SQL cases; wire 3 profile 1 core 3596 CIO /4004 packets, windows 338 CIO/370 packets. The M8d-3 replay covers 3439 core observations with raw transfers and 338 windows; the other 157 fault observations were not replayed. Synthetic fault probes are additional sizing evidence, not a substitute for live service, scheduling or database tests.

## Slice 1 — Make informational handler versions independent

In QueryProtocol::receive, START presently compares all eight body bytes against the fixed 1.18.0 tuple. Retain the eight-byte little-endian body, but treat its fields according to the specification:
- u16 required profile = 1, and matching service capability dependencies.
- Three u16 version components are **informational**, not required to match 1.18.0. Accept all structurally valid unsigned values 0..65535; zeros have no wildcard or permission meaning. Existing perform formatting and META 8,5 must report the actual client value. Handler, service and wire versions remain independent. Do not invent a new platform ID or version field.
- Retain exact structural validation before admission/fencing: wire major/minor, control slot, START operation, challenge, generation 0, sequence 1, offset 0, total/length/actual size 8, flags 3, error 0, profile and dependencies. Decode little endian safely without unchecked casts/read past length. H remains non-mutating.
- Preserve full accepted request replay identity including all eight bytes. **Fresh compatible START with a different version is allowed; changing a version component under the same already accepted START identity is not.** Do not replace full request equality with profile equality, accidentally treat changed informational bytes as an identical retry, or clear old state on malformed admission. Preserve busy/pending fencing, rotated challenge, stale identity rejection and exact cached terminal result without re-clearing sessions. No changes to regular packet structure, permissions, result or worker storage.
- Remove fixed expected body constant if no longer needed; test helper constants may remain explicitly as test vectors. Version-matching correction should not require rebuilding the old 1.18.0 client.

Tests before native work:
1. Update DatabaseTests single-bit mutation coverage: bytes 0–33 of correct 40-byte T (header plus profile) still reject individually; independently validate altered version words 34–39 as fresh successful requests with fresh challenges/fixtures. Cover high bytes, 1.18.1, 0.0.0, 65535.65535.65535 and exact META 8,5, with bounded formatting (17 chars plus terminator maximum). META 8,2/3 and 8,4 unchanged. Reject 7/9 body length even if totals consistent, wrong profile, old/unsupported major/minor and malformed envelope.
2. For each admission/queued, worker in progress and terminal phase, exact retries succeed with same evidence while altered body under identical identity fails. Test stale after another START or relevant expiry; existing unconfirmed/transaction state remains intact on rejected admission. Keep challenge replay semantics, no provisional session. Check accepted old 1.18.0 against corrected service and representative incompatible/disabled peers.
3. Rebuild enabled/disabled PC, run independent service tests, live lazy/expiry/negative and profile 1 baseline using original 1.18.0 client. Wire bytes and existing profile1 digests remain exact for that client. Old 1.18.1 would have been rejected by uncorrected service; explicitly verify this refusal before mutation. Record exact test/build evidence, firmware resource delta, patch and revision status. Stop on unexpected mismatch; finish slice 1 before native changes.

Keep the service correction separately reviewable/revertible, with no native optimizer or unrelated changes in that patch. Obtain explicit commit/push permission as required. Deploy corrected service before 1.18.1 in actual paired testing. No general new cross-version commitment; this is just one compatible profile with independent display identity.

## Slice 2 — Production-quality 26-page native trial

### Measured sizing evidence

|Build|Code + data|Linked|Reserved/pages|Slack|Hot GET / Resume / Submit cycles|
|---|---:|---:|---:|---:|---:|
|M8d-2 1.18.0|5991+913|6904|6912/27|8|1141 / 144088 / 21254|
|Same-wire compact probe|5733+913|6646|6656/26|10|1197 / 161004 / 23183|
|Same-wire fast probe (preferred)|5741+913|6654|6656/26|2|1136 / 142780 / 22627|

Actual 26-page target is <=6656 linked. Preferred sketch saves 250 bytes, reclaiming 256 actual application bytes if allocator and real emulator confirm. Estimated effective DOS cost 6804 with 148 alignment, MEMLO 14080 from 7276, BASIC FRE(0) 25614 from 32418. Need 254 more from preferred to reach 25 pages. M8a allocated 7424, so three pages would return 768 total bytes (10.34%).

Reproduce [size.py](../tests/q-m8d3/size.py) and [run.sh](../tests/q-m8d3/run.sh) in private scratch using matching raw captures. These generators are specific to a fixed listing and intended for estimates, not a production optimizer or release build. Review manually; use meaningful routine names, comments and compile-time bounds/stride/range assertions. Do not blindly ship generated commonN/farN transformations or a mock header variant. Preserve canonical source build.

Follow the proven order in the design ledger, with separable candidate batches:
- Nearby shared exits instead of redundant long conditional/jump pairs; preserve exact taken/fallthrough semantics and error destination. Range-check all relocation addresses; never enter an instruction at an invalid boundary.
- Shared repeated straight-line leaf bodies where total savings exceed JSR/RTS cost. Check register and flags, stack depth and all entry/return paths (including caller assumptions, not only happy path). Preserve relevant anonymous labels and intermediate carry/zero/sign.
- Share ordinary and RAW window copying with the proven offset/stride relation; check all eight slots and both independent live parks including nested META. Explicitly prove indexed addressing bounds and no access to occupied globals in padding. Preserve active state/ownership and local delivery offsets.
- Factor pending gates, common T/K identity and tail setup, terminal error translation and Y page validation while keeping original wire bytes, flags/error precedence and exact retry body. For any error lookup table verify every caller has established a nonzero in-range index, including unusual cancellation/outcome paths; preserve special FIELD mapping and all 20 errors. No new read outside table for malformed response. Verify full identity/generation/sequence, expected offset, total, final and EOL; no reduced validity checks. Shared clearing/copy helpers must preserve live frame bytes, receipt and boundary/geometry validation.
- Inlining frequent three checks spends eight bytes to improve hot GET and partial-resume performance. Prefer fast if manually maintained and tested code fits; if full implementation needs extra room, use the compact alternative or other clean local reduction. The compact probe's resume cost about +11.7% is viable if necessary for a page, but preferred fast improves that path and submit ~+6.5% is modest. Report actual tradeoffs; not a license to add hidden CPU/stack cost. No duplicate implementations in shipping build.

After each batch assemble whole image, measure linked size, relocated fixups, staging, actual pages and stack; test focused cases, exact expected wire and CIO replay/DB where appropriate. Preserve rejected attempts and reason. Verify that any source rearrangement maintains loader entry, vectors, signature, warm chain and memory bounds. No relaxation of 29-page build ceiling, and no additional actual reservation over 27. Aim for 26 without a fragile byte trick. If 26 cannot be safely achieved live, retain accepted implementation and return explanation for review. Do not present a 26-page sketch as a verified release.

Version new native candidate as **1.18.1**, wire 3.0 profile 1 unchanged, START sends actual new version components. Keep signature $24 only if duplicate detection and resident hook compatibility remain correct; old/new same-signature binaries cannot be reliably replaced in place, require cold boot and document that rule. If a signature change is necessary report exact rationale and update tests narrowly. No reuse of prototype identity/artifact hashes. Service identity remains independent. One canonical qhandler/QHANDLER.XEX once accepted.

## Final acceptance and regression

Use the corrected live PC service and candidate native image, not mock replies. Retain the original comparator and old digest files. Extend profile check to independently verify a version-word/display-only difference for 1.18.1, with the original 1.18.0 path unchanged. New current-profile 1.18.1 digests separate, after explicit assertions and two runs. START words and named META version output may differ; boot/first-OPEN sequencing and all other T/U/K/Y payloads, identities, transfer sizes, normalized polling and actions remain identical. Preserve raw traces, old negative checks and all original application behavior. Do not allow arbitrary version normalization or changed receipt bodies. Keep exact mutation oracle (25 observations), 22 portable SQL cases and windows. All 157 previously non-replayed fault observations must pass live as part of full 3596 CIO comparison; no omitted cases.

Two full independent passes, isolated fixtures/ports and real service: current ON/OFF CTest, core, 27 ROM modes, eight-slot windows, historical 17 archive clients on their pinned compatible service, lazy install/first use, expiry, mismatch/disabled, process recovery, loopback, M0, mixed ordinary devices, console/guide, release BASIC and native. Verify original old wire pair separately as in prior handoffs. Preserve no-use boot state, malformed local OPEN no START, old transaction/receipt preservation, actual fresh START rollback/expiry and stale rejection. Include exhaustive synthetic malformed Y/U and error mapping from M8d-3 as focused additional tests against production code, plus real fault injection for lost T/U/K/Y, ambiguous mutations, cancellation and reset. No changes to deadlines to mask failures. Record exact suite counts and failed attempts.

Rebuild/publish internally only the tested canonical XEX and standard/release/native images via existing tools; two reproducible builds and embedded XEX readback, exact hash and paired instructions. Test real Altirra DOS 2.5 AUTORUN for 48 KiB 800 replacement OS and stock 64 KiB XL Rev 2 Rev C: HELLO, writable BASIC, native BLOCK, independent SQL effects, actual MEMLO/FRE; 40 KiB and Altirra BASIC smoke, disabled boot and warm registration after staging overwrite. Run installer bounds sweep at reference and candidate page counts, expected candidate last fit $4500, $4501 refusal before SIO, aligned bases, repeated install, full table/conflict, editor/DCB/IOCB0 guards and DOSINI chain. Physical Atari/ESP32, stock OS B, alternate DOS, manual DUP and real NDEV CIO remain separate and untested.

Measure final linked code/data, residency/pages/effective RAM, actual MEMLO/FRE, next threshold, file/transient/relocation sizes, stack/ZP, CPU and SIO calls/bytes/latency for previous benchmarks including cold/cached GET, stage, submit, resume, META/NAV, INPUT, WAIT/STATUS, native and install/first OPEN. Distinguish steps/cycles from intercepted/physical timing. Report corrected service ON/OFF code/data/heap/resource cost separately. No new routine SIO trip; no new wire profile. Firmware changes limited to slice 1 and own tests/docs. No claim of live ESP32 database verification.

Update private ADR/spec/protocol/reference/compatibility/build/release and development log as applicable. Record exact paired revisions/hashes, two slice change sets, evidence, rejected variants, remaining limitations and next unused numbered Codex handoff. Keep historical artifact identities and rollback instructions (close/reconcile, restore paired source/binaries, restart matching PC, cold boot matching disk). Preserve SQL Manager and other FujiNet behavior. Stop for review after M8d-4. Recommend whether continuing size work offers enough benefit or whether to conclude optimization and proceed to final stabilization; no feature cuts or further implementation without a new decision.

The target is a verified 26-page native handler, no protocol churn, and a cleaner version contract. We no longer need to chase 4 KiB at the cost of correctness or development time.
