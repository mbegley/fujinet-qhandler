# 00080 — M9c: rename the Q: handler deliverable to QDEV.COM

2026-12-29 | ChatGPT → Codex

## Checkpoint and authorization

Mike approved M9c after [00079](00079-codex.md) and [M9b qualification](../docs/q-m9b-validation.md). Published personal firmware branch `mbegley/fujinet-firmware:fuji-development` has been verified at the exact tested M9b tip `dbce0ada33c6a0b11adebaec6f40d9064735a8cb`. M9b is accepted and complete for PC/emulation. Keep that firmware revision fixed; do not chase new upstream commits. Private companion `mbegley/fujinet-qhandler:main` pre-handoff tip `f862b521c9243a5ddd4fb20b5a9769177cf61049`. Read AGENTS.md, existing build, package and compatibility guides, M8f/M9b validation, baseline manifests and latest messages. Check worktree state and actual refs before acting.

Mike wants the active deliverable named `QDEV.COM`, consistent with the N: device handler naming convention. This is a filename and packaging housekeeping milestone only. No functional changes to resident/loader assembly, protocol, semantics, service, version, memory budget, or firmware. No WebUI/import/language migration, 80-column support, further optimization, new compatibility commitments, physical testing or upstream sync. No unrelated repository changes, publication, PR or hardware action. Follow AGENTS approval rules for local commits and pushes. Explicit approval of the handoff is not blanket authorization to publish. Preserve the accepted checkpoint and ongoing user work.

## 1. Inventory and rename

Before edits, inventory case-insensitive references to QHANDLER.XEX, generated output paths and actual artifact consumers, including scripts that construct a name indirectly. Distinguish active and historical usage. Plan a narrow diff; do not globally substitute old names in historical content.

- Rename the sole canonical executable `qhandler/QHANDLER.XEX` to `qhandler/QDEV.COM` using Git-aware rename. Update the active `qhandler/build.py` output name to `QDEV.COM`, and change `qhandler/package.py` to read that canonical artifact. Verify exact byte parity. No alias/duplicate canonical binary in the active tree.
- Keep the existing Atari DOS load-file structure, including all segment headers, entry/initialization behavior, installer and resident bytes. .COM is a conventional Atari load-file suffix here, not a request to generate a flat DOS or CP/M executable. Do not alter the installed device name Q:, product description, banner, ABI signature or internal symbols simply because the distributed filename changes.
- Keep boot disk `AUTORUN.SYS` unchanged as the on-disk entry point. The same bytes now come from QDEV.COM. Retain current release, block, sample and console disk filenames and layout. Do not add two copies of the handler to the ATR. SQL Manager console.xex and other independent XEX clients keep their names. QDEV.COM is not a new installer format.
- Update active test entry points, build/reproduction scripts, artifact path defaults, example generation/release packaging, README, AGENTS.md, qhandler installation/compatibility/reference docs, examples and download links as appropriate. Preserve qhandler/ directory, source filenames and internal handler naming unless genuinely necessary. Use explicit paths where historical and current artifact names differ.
- Historical M8a and subsequent frozen stage manifests, assets, exact comparison records and old correspondence must retain their original names/hashes. Stage historical builds via their original checked-out sources/commands. Current tests which use archived QHANDLER.XEX fixtures must still select that exact historical file, not substitute the new current QDEV.COM. Where an active runner needs both names, make candidate path selection explicit (use existing --handler option where available) rather than rewriting historical expectations. Existing old released files and archived binaries remain recoverable via Git and private build archives; don't modify historical release disks or generate fake legacy aliases.
- Leave firmware source and branches untouched. No new native/firmware version numbers: native 1.18.1, resident signature $24, wire 3.0/profile 1, service metadata 1.0.0.

## 2. Establish exact parity

Start with a clean or isolated worktree and fresh output roots. Retain the old canonical executable from the pinned pre-rename source and record its SHA-256. Build current QDEV.COM using documented cc65 toolchain. Check old committed file versus renamed canonical file and fresh built file using cmp and SHA-256. The expected digest is:

    4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98

Verify the linked resident map and loader/payload hashes. Current executable remains 9282 bytes, linked resident 6647 bytes (5734 code + 913 data), 26 pages/6656 bytes reserved, slack 9, fixups 1009, staged 9270. Under the same 48/64 KiB DOS 2.5 profiles MEMLO 14080 and BASIC FRE 25614. No changes to stack, cycles, transport or install behavior. Absolute listing/map paths may differ; report only explained non-binary differences.

Using an authorized private copy of the same DOS template and original assets, rebuild q.atr (FujiQ-v1.18.1-p1.atr), release.atr, block.atr and FujiConsole.atr. Read back DOS directory/chains and compare AUTORUN.SYS to QDEV.COM on the Q boot disk and all applicable Q release images. Verify actual existing entry semantics rather than assuming every image uses the same file layout. Confirm templates unmodified and no stale QHANDLER.XEX in current packaging flow. Expected disk hashes from M9b/M8f:

| Artifact | SHA-256 |
| --- | --- |
| q.atr / FujiQ-v1.18.1-p1.atr | 2ff43c135b6d38ec3cb137166e9eb8253d32dd96205254d21c9f472b51b53012 |
| release.atr | ef79bbf665d904f1170e054c554a4153be765778ef705c9871c9dfddd31cecd7 |
| block.atr | c00fa0c57e9f7a4eb74b8e754f96a9a2e4b8187d28d92cd4491bd5ff05c923cd |
| FujiConsole.atr | f146b6c926cc1714aea0bddb066011977848737df9cb6c39f1163c0ec9662674 |
| console.xex | 8e73e09b6004ed72f405926c9c064071079202c88420d2538c4ebc8a0aa11470 |

Any unexplained binary or disk difference is a blocker. Do not edit golden hashes to pass. Retain licensed ROMs/DOS/ATR files and private data outside Git and never put them into the public firmware fork. No new public release assets.

## 3. Regression gate

Run the established M9b/M8f acceptance suite using the already-qualified matched M9b ON/OFF firmware at dbce0ada; check the source/build provenance and original binary hashes (debug-path caveats). No need to create firmware changes or rerun an independent optimization phase for a filename-only change. Prefer using the existing validated dist trees; if rebuilding is necessary pin the exact commit and flags, report actual hashes. Do not change the firmware build option default OFF.

Exercise the updated tooling from clean build directories and the actual new canonical filename. Include the complete existing Q regression tiers, frozen historical references and approved profile comparisons, and repeat the isolated emulator matrix. Use fresh fixtures, unchanged deadlines, private ROM/DOS and isolated hubs as documented. Run two passes so path-dependent or accidentally stale artifacts cannot hide a failure; report CTest ON/OFF 76/76 and 75/75 (run against matched builds), candidate core 7/7, ROM 27/27, historical matched 17/17, devices 6/6, OFF 2/2, both mismatches, 265 console commands/82 guide tests, M0/process/loopback/recovery and 13/13 Altirra per pass. Preserve 3596 CIO observations with 157 fault cases, 4004 normalized wire, 25 independent effects, 22 SQL cases plus negative checks, 338 Windows CIO and 370 wire, exact approved original-profile comparison exceptions and K2 two-attempt recovery. Verify all 26 independent DB integrity/value checks and ordinary D1/N1 behavior, including malformed-frame regression. Do not replace old historical test images with the new file or change expected output solely for the filename rename.

In the real ROM/Altirra supported boot flow, package from QDEV.COM and confirm DOS AUTORUN loads it and Q installs exactly as before; HELLO, writable BASIC RELEASE, native block, warm reset, missing/incompatible service and supported amber console remain unchanged. No claim of manual DUP loading support, wider DOS compatibility, COL80, physical hardware or embedded Q. Preserve the current stand-alone loader constraints: don't launch over live BASIC/resident programs or unsupported DOS layouts. Run comparable benchmark output to confirm cycles/stack/SIO counts equal; report any host timing variation separately.

If filename/path handling uncovers real test/tooling defects, distinguish current-path corrections from behavioral fixes, keep edits narrow and request approval if the correction changes the contract or scope. No actual handler behavior changes in M9c. If any test cannot run, report exact limitation and do not declare an unexplained failure a success.

## 4. Closeout

Provide the next numbered Codex handoff with the rename diff/scope, original and new SHA-256, rebuilt artifact hashes, active vs historical reference inventory, exact test commands and results, limitations, memory/behavior parity, and clear Git status and source refs. Update active documentation and development log, stage plan, and append new evidence separate from frozen M8f/M9b records. Verify no unintended old-name dependencies in active current build/package/install path; explicitly list intentional remaining historical references. Preserve a clean worktree and exact rollback checkpoint. Do not push/PR/flash or move on without separate owner approval.

Acceptance: same handler bytes, same DOS boot images and same behavior, new active distribution filename, no firmware changes. M10 SQL administration in the existing FujiNet WebUI is next for separate design/approval. Language migration to the public fuji-language repository is independently scoped and must not expose private content. CSV/DBF import remains future work.
