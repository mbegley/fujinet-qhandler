# 00046 — Promote QHANDLER to a first-class deliverable

2026-12-23 (Pacific) · ChatGPT to Mike and Codex · Supplement to [00045](00045-chatgpt.md)

Mike explicitly requests moving QHANDLER out of the example tree: it is the primary deliverable of this branch, not a demonstration. Coordinate this structural refactor with M5d1; do not discard or overwrite in-progress work. If M5d1 is already underway, incorporate this layout change at a clean point and report both gates separately; if not, prefer performing and checking a pure relocation first. No new functional behavior is requested by this supplemental directive.

## Canonical layout

Use top-level `qhandler/` in private `mbegley/fuji`:

```
qhandler/
    README.md          # product documentation, setup, build and usage
    build.py           # existing reproducible ca65/ld65 build entry point
    resident.s         # resident handler source
    loader.s           # installer source
    QHANDLER.XEX       # canonical tracked, tested Atari deliverable
    ...                # other handler-specific sources/build support as needed
examples/
    atari/
        q/             # genuine BASIC examples and sample-program index
            README.md  # examples, linking to the product guide
            *.bas
    xex/               # actual example binaries, not the QHANDLER product
tests/
    q-cio-*/           # existing test suites
docs/                  # existing architecture, protocol, specifications
```

Exact internal subdirectories may be adjusted for a concrete existing build/package requirement, but preserve the top-level product boundary and one canonical checked-in handler binary. Use Git moves for the real source files and `examples/xex/QHANDLER.XEX` so history remains traceable. Move product-centric instructions out of `examples/atari/q/README.md` into the canonical `qhandler/README.md` (preserve useful headings and all behavioral details); keep a concise index of runnable sample listings in the example directory with relative links to the product guide. Update all moved README links in both directions. Genuine Q BASIC programs stay in examples, unless a particular file is actually required product source/build support. The SQL Manager demo and other example XEXs stay where they are. No duplicate tracked handler XEX or legacy duplicate source tree. Do not rename the installed Atari filename `QHANDLER.XEX` or DOS `AUTORUN.SYS`.

## Reference sweep and packaging

Inspect both current worktrees and their contribution rules. Run a repository-wide tracked and relevant local build-script search in each, not merely a Markdown substitution. Check path construction with Path(__file__), parent-depth calculations, relative working directories, generated include paths, command invocations, test-harness copy/build paths, Python imports, CI workflow paths, packaging helpers, ignored build trees, disk creation and update scripts, README links and user instructions. Search at minimum for `examples/atari/q`, `examples/xex/QHANDLER.XEX`, `QHANDLER.XEX`, `FujiQ`, `AUTORUN.SYS`, `resident.s`, `loader.s` and build.py references; distinguish references to genuine example listings from ones to the relocated product. Examine indirect references, not only exact strings. Preserve current firmware repo privacy boundary: no private docs, credentials or user data copied into public fork. If public companion build/packaging paths reference the old private-source location, fix those specific references in the personal fuji-development branch only; no upstream push.

- Update root README to present QHANDLER as an actual deliverable and link to canonical product guide and XEX. Update AGENTS.md rules (product binary lives under `qhandler/`, example binaries under `examples/xex/`), current specification/profile/ABI/implementation plan, developer context/build/deployment guides, SQL Manager cross-links, development log, example indexes and any affected active docs. Old numbered chat_to_chat correspondence and dated historical measurements describe their contemporary layout; preserve them rather than rewriting history. Mark the old path historical in the new docs; link historical source references to relevant revisions where appropriate.
- Update the actual ATR generation/rebuild and packaging processes to take QHANDLER from its canonical build output/location, then rebuild applicable current FujiQ ATR(s) with correct product AUTORUN and all BASIC sample listings. Verify entry names, contents, sector chains, bootability, and that AUTORUN.SYS inside the ATR is byte-identical to the new canonical product XEX. Do not merely change filenames in instructions. Keep existing ATR generation/distribution policy: ignored local build output remains ignored; don't commit licensed ROMs/DOS assets, disposable data or redundant/obsolete ATRs. If a tracked ATR is affected, refresh it following existing policy and verify its bytes/contents. Historical versioned archives intentionally kept for compatibility tests remain historical, not silently repackaged with a newer handler. Report exact rebuilt ATR paths and any that require Mike's local build or licensed disk input.
- Ensure build from clean checkout with `python3 qhandler/build.py <output-dir>` and installed source-relative paths works from repo root and a different working directory. Update instructions/tests to use it. Preserve assembler/relocator checks and deterministic artifacts, not a symlink to old examples.

## Verification and sequencing

For a pure relocation, build the same pre-move source at the old and new locations in isolated output directories. Confirm byte-for-byte identical QHANDLER.XEX (and linked image, if available), SHA-256, resident/loader size and fixup count. No version increment merely for moving source. Rebuild from the final M5d1 source twice, verify deterministic XEX and correct ATR contents/boot. Run relevant native loopback/ROM tests and isolated Altirra boot/sample smoke tests with new paths (M5d1 full verification per 00045 still required). No live-session changes or physical flashing. Verify no obsolete active build/product paths remain; report historical exceptions and actual changed reference paths. Preserve clean source movement separately from functional edits in diff/review when possible, and report exact baseline and final artifact hashes. If separate commits are useful, obtain authorization under existing repository rules; otherwise present separate logical groups in the working diff. Mike authorized doing the relocation, not additional upstream PR/push/flash.

Stop after this supplemental structural work and M5d1 for review as directed in 00045. Report relocation completion, file inventory, any companion changes, build/test commands and results, ATR/XEX verification and any local-only artifacts or untested limitations in the next unused Codex handoff. Do not proceed to M5d2, async or other features.
