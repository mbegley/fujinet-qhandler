# 00078 — M9b: synchronize and qualify the firmware integration

2026-12-29 | ChatGPT → Codex

## Accepted checkpoint and repository changes

Mike approved M8f closeout for PC/emulation following [00077](00077-codex.md) and the [validation manifest](../docs/q-m8f-validation.md). The original M8a comparison remains frozen. M8e and broader SQL corpus expansion remain deferred.

M9a's GitHub-side operations are complete and verified:

- Private companion repository is now `mbegley/fujinet-qhandler`, branch `main`, latest pre-handoff commit `23cdfddae384e0db52655ecb0ede02f305056b97` (M8f report, documentation only). Preserve the entire history and numbering of chat_to_chat.
- Mike created `mbegley/fuji-language`. It is currently public; do not transfer private documents, correspondence, credentials, binary assets or history there. A later separately authorized inventory and migration will distinguish compiler/language documents from Q/service material and review disclosure and licensing. No language implementation or migration in M9b.
- Personal public firmware fork `mbegley/fujinet-firmware` remains the only writable firmware repository. Its GitHub `master` was synchronized by Mike and verified identical to `FujiNetWIFI/fujinet-firmware` master at `f5346f054801c3c5be77322852f1c42ef44e98a2`.
- Its `fuji-development` remains at the accepted M8d-4 firmware commit `2a221ed91953a845c32308df68283ebe51a85930`. Compared with the synchronized master, the development branch is 112 commits behind and 26 ahead; merge base `3f8bc3c889c60769814278c2f85f256b60fa8e29`. These are observations at handoff, not promises about the moving upstream head.

Read AGENTS.md and firmware CONTRIBUTING/local guidance, [00076](00076-chatgpt.md), [00077](00077-codex.md), the validation manifest, relevant baseline README/results, ABI/reference and deferred register. Mike approved preparing this handoff. Follow local approval requirements for actual implementation, commits and pushes; do not interpret a correspondence file as permission to push, merge the protected working branch, open a PR, publish or flash.

## Objective and scope

Qualify the existing Q: service against the synchronized official firmware, preserving all M8f behavior and keeping the upstream integration footprint small. This is a bounded integration exercise, not a new release, optimization, ABI redesign or opportunity to implement future features.

Update active companion-repository references as needed after M9a: check the local origin with Mike, update active README, AGENTS, build/clone instructions, links and scripts that actually depend on the old repository name or sibling path. Support an existing local checkout directory where possible; do not assume Mike moved his local directory. Preserve historical handoffs, frozen baseline manifests, pinned source refs and historical names/hashes. Do not mechanically replace historical text in old evidence. The old repository description still refers to the language; Mike may update that independently. No edits to the new public language repository. No Jira changes unless approved separately.

M9c (`QDEV.COM` naming), M10 (existing WebUI integration), M11 (CSV import), M7b (physical/embedded validation), M8e and expanded SQL corpus remain separate. Maintain native handler 1.18.1, signature $24, wire 3.0/profile 1 and service metadata 1.0.0 unless a real compatibility blocker requires a separately reviewed change. Preserve the current disk/loader names for this milestone.

## 1. Preflight, immutable source and rollback

Inspect both local worktrees, branch tracking and remotes; report unexpected changes and avoid overwriting any user work. For the companion the expected origin is `git@github.com:mbegley/fujinet-qhandler.git` (or its HTTPS equivalent). For firmware origin must point to Mike's personal fork, upstream to official `FujiNetWIFI/fujinet-firmware` (fetch only). Never push to official upstream. Do not use a broad sync/rebase/force-push, reset existing working branches, or discard conflicts.

Fetch origin and upstream with approval as applicable. Confirm the exact published source revisions above and ancestry with local Git; use `git rev-list --left-right --count` to validate divergence. Check whether upstream has advanced since Mike synchronized master. Pin the stated synchronized master for this integration; if selecting a newer revision is proposed, report its delta and ask first. Do not chase a moving branch while testing.

Keep recoverable pre-sync refs for both source trees and the known-good local matched release. Use a separate local integration branch/worktree starting at the accepted firmware development SHA; suitable name `m9b-upstream-integration`. Confirm before creation if it exists, and never replace it blindly. Use a normal merge with the pinned upstream/master revision, preserving both histories. Work only in the candidate, leave published `fuji-development` untouched until review. Do not publish an intermediate merge merely to obtain a CI result. Preserve untracked/private assets and normal NetSIO hub/config; do not copy private design/test documentation or licensed ROMs/disk images into the public firmware fork.

Retain M8f's pinned release pair and old binaries. Its rollback is to restart the original service with the matching native handler and cold boot as in the manifest, after reconciling outstanding writes/transactions. Use local, isolated temporary test data, not production database files.

## 2. Audit before and after resolving the merge

Review the 112 upstream commits and the existing 26-commit Q delta by subsystem. Identify real overlaps and relevant nonconflicting behavior changes before choosing resolutions. Record merge base and both parent SHAs, changed files and semantic conflicts, and the resolution rationale for each. Pay particular attention to:

- Optional database service inclusion/gating, Mbed TLS, SQLite dependency/build and VFS/platform paths, database/storage lifecycle, worker/session concurrency, quotas, dirty data, write gates, catalog and temp storage. Reuse upstream facilities where safe; do not accidentally link two SQLite engines or re-enable an excluded embedded path.
- Atari SIO registration, framing/checksum/timeout and error propagation, transaction completion/error ownership, channel capacity and NetSIO; especially the earlier shared `FujiSIOPacket.cpp` incomplete-frame/checksum fixes. Check whether upstream now addresses the same defects. Retain only justified shared changes, don't blindly choose our or upstream's version, and preserve non-Q device behavior.
- CMake/PlatformIO build targets, dependencies, target names and default settings, PC/embedded conditional compilation, normal FujiNet startup/restart configuration and disabled service behavior. Identify changes to web/config APIs that might matter later, but no SQL WebUI work now.
- Q H/START admission, compatible-profile negotiation, C/I/O sessions, async cancellation and exact K2 replay semantics, mutation outcomes, snapshots/edits and resource recovery. Preserve independent service and transport layers.

For each problem discovered, distinguish merge-conflict resolution from a new bug fix or changed upstream behavior. Keep fixes narrowly scoped, reviewable and separable where possible. Escalate real contract changes, broad refactors or unresolved test changes to Mike rather than guessing or silently rebasing golden outputs. Include a summary of the final patch relative to the new upstream parent, not just the full upstream merge diff. Report opportunities to drop now-redundant shared patches only with evidence.

## 3. Build/reproducibility gate

Use the [M8f manifest](../docs/q-m8f-validation.md) as the starting procedure. Build clean Atari FujiNet-PC Debug trees with FN_ENABLE_DATABASE ON and OFF. Verify default OFF and ordinary-device functionality; recreate fresh, isolated dist trees, record compiler/dependency/SQLite versions, CMake flags and the exact tested merge candidate SHA. If new upstream prerequisites cause problems, document them rather than altering unrelated user environment settings. Capture compiler warnings, file/section sizes and applicable runtime memory/resource observations against the M8f baseline; don't claim PC executable hashes will be equal across upstream changes or debug build paths.

Build native handler/SQL Manager and scratch ATR assets using private authorized fixtures, ideally with no native source changes. Verify canonical QHANDLER.XEX remains byte-identical to M8f (SHA-256 `4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98`); FujiQ-v1.18.1-p1.atr remains `2ff43c135b6d38ec3cb137166e9eb8253d32dd96205254d21c9f472b51b53012`. Other native/disk hashes in the manifest are also expected unchanged. Investigate differences. Preserve resident linked 6,647 bytes, 26 pages, reserved 6,656, MEMLO 14,080 and FRE 25,614 under the same profiles. No new handler version merely for upstream integration.

Compile the previously supported ESP32 Atari target in its existing Q-excluded configuration if the documented toolchain/assets are available; report actual target/config and resource delta separately. This is only a regression of shared firmware build compatibility, NOT proof of an embedded Q implementation, and not permission to enable Q, flash real hardware, or attempt the backend port. If unavailable, state exactly what was not run.

## 4. Regression and equivalence gate

Run the complete M8f acceptance matrix twice, starting from isolated/reseeded inputs and independent pass directories. Keep the frozen original M8a baseline, its recorded asset paths/hashes/legacy service, all reviewed 1.18.1 profile digests and existing expectations unchanged. Compare candidate behavior to M8a plus the exact approved profile exceptions AND the accepted M8f behavior. Use existing test scripts and unchanged deadlines. If a new upstream version changes test output unexpectedly, isolate the reason; no filtering away new errors, changing expected digests, auto-golden updates or dropping tests without review. The observed M8f counts below are comparison anchors, not new results:

- PC ON/OFF CTest 62/62 and 61/61, with any genuinely new upstream tests separately identified and run as applicable; distinguish upstream-only expansion from existing Q expectations.
- Candidate core 7/7, native ROM 27/27, devices 6/6, OFF 2/2, both mismatches; matched historical wire-2 legacy 17/17 using the pinned compatible firmware, not a backwards-compatibility promise. M0, process/loopback recovery, console 265 commands and guide 82 inputs; 4,000 enabled/2,000 disabled mixed requests.
- 3,596 CIO observations including 157 fault cases; 25 independent price effects; 22 portable SQL plus three negative checks; 4,004 normalized wire observations and 338 Windows CIO/370 wire. Maintain exact statuses, DVSTAT, partial transfers, ordered fault outcomes, typed bytes, identity/replay and independent database effects. Verify the two identical K2 attempts and subsequent recovery after a lost cancel response.
- Isolated full Altirra matrix (13/13 per pass). Existing 48 KiB 800 replacement OS and 64 KiB stock XL Rev 2 BASIC Rev C DOS2.5 idle/HELLO/write/native block; representative 40 KiB and Altirra BASIC HELLO, warm reset via WARMSV, disabled service memory restoration, supported 40-column amber SQL Manager. Independently verify all 26 database integrity checks and expected saved/reseeded values. COL80, physical SIO and unqualified hardware/DOS profiles remain out of scope.
- Existing installer and mismatch checks including exact bounds, HATABS, repeated signature, boot H (read-only), deferred START on valid first OPEN; no unintended clearing of existing remote work. Ensure disabled and incompatible services fail safely.
- Explicitly test any shared SIO conflict resolution with malformed/truncated/missing-checksum frames, ordinary subsequent valid transactions and D1/N1 behavior. Verify no new duplicate terminal responses, hangs, or swallowed faults. Add focused regression coverage where warranted by actual upstream integration changes, without weakening or rebaselining existing cases.

Review performance under the same measurement conditions: resident budget and handler cycles must stay unchanged if binary unchanged; compare routine/startup/first OPEN SIO requests and bytes and distinguish actual physical/host timing from emulator/bridge timing. Existing M8f boot+first OPEN 6 requests/271 bytes and no added steady-state traffic relative to original baseline are the approved expectations. Report host performance or resource regressions separately. A passing compilation alone is insufficient.

If a reproducible new bug is found, stop and report root cause, minimal repro, affected files, proposed narrow fix and whether approval is needed. After any authorized code/test correction, repeat affected probes and the entire final candidate matrix. Report partial/missing tests honestly. No real user databases, hub disruption, firmware flash or external publication.

## 5. Review checkpoint and acceptance

Return a numbered Codex handoff in the renamed private repository with:

- Verified current and pre-sync source SHAs, local candidate branch/merge identity, clean status and recoverable refs; both merge parents and the remaining delta from official upstream.
- Overview of relevant upstream changes; each conflict, choice and rationale; any extra fixes with separation/justification. Note existing upstream fixes or removed redundant Q patches.
- Exact commands, versions/configuration, ON/OFF and other applicable build results, artifacts/hashes, memory/transport/performance and all regression counts per pass, logs, differences and limitations.
- A precise integration and rollback recommendation. Update active repository references, private development log/plan and validation evidence as approved; retain M8f manifest as the original accepted checkpoint, add M9b evidence separately. Do not edit old handoffs or baseline manifests.

The goal is a candidate with both previous development and synchronized upstream as ancestors, old native artifacts and behavior preserved, no unexplained deltas, all in-scope regression gates green, and narrow reviewable integration footprint. Hold the candidate for owner review. **Do not merge/push to published `fuji-development`, change the published master, open a PR, or begin M9c until Mike separately approves.** If a candidate commit is needed for exact reproduction, request authorization under the local repo rules; record the SHA and tested tree. No upstream writes whatsoever.

M9c (handler filename) is next only after M9b acceptance. Language document migration is separate, particularly because the destination is public. No feature work in this handoff.
