# FujiNet Q handler project guidance

This private checkout is mbegley/fujinet-qhandler. The active deliverable is the Atari Q: handler and its companion tests, examples and documentation. Keep historical names and pinned evidence intact. Use the current checkout root for new commands. The original language design remains here pending separate review.

Fuji is a native-compiled procedural language for retrocomputers. Atari 8-bit/6502 is first; other native targets are future work. FujiNet is an optional peripheral for persistent data and processing.

## Read before working
- [Development context](docs/development-context.md) — project rationale, scope and handoff.
- [Development log](docs/development-log.md) — current progress, measurements and open work.
- [Architecture](docs/architecture.md), [roadmap](docs/roadmap.md) and [ADRs](docs/adr/) — decisions and milestones.
- [Language specification](docs/language-specification.md) — draft syntax and semantics for compiler/runtime work.
- [Runtime](docs/runtime.md) and [FujiNet protocol](docs/fujinet-protocol.md) — target and service boundaries.
- [Database console](docs/database-console.md) — next demonstration scope and console-specific semantics.

Documents are living drafts; distinguish accepted direction, proposed details and proven implementation. Inspect current source and Git status before acting. Raise inconsistencies and design questions rather than inventing or silently freezing semantics.

## Development rules
- Keep the [SQL Manager user guide](docs/sql-manager.md) current in the same change whenever user-visible behavior changes in the Atari client, example data or companion firmware. Check affected commands and examples against the implementation, document limits and recovery steps, and keep build instructions in [console.md](examples/atari/console.md).
- Compile to native machine code; no retro-host bytecode interpreter. Keep the compiler CLI independent of IDE and target-specific runtime.
- Favor readable language syntax, static type inference, portable libraries with platform-specific escape hatches, small runtime, bounded buffers, explicit remote I/O, predictable memory and stack behavior.
- Minimize upstream integration footprint: prefer isolated optional services and existing extension points; separate and test shared bug fixes, preserve ordinary FujiNet behavior, and avoid redundant vendored dependencies.
- Keep remote query/metadata/cursor semantics independent of the transport. Do not assume any service or syntax exists until implemented.
- Add focused tests and report exact target/build/test results; distinguish untested claims. Keep scope small and describe major architecture decisions before changing code.
- Do not commit, push, open PRs, update Jira or flash hardware without explicit user permission. Never push to upstream FujiNet. Avoid touching unrelated files or repos; never publish secrets, credentials, private documents or user data.

## Companion firmware repository
The sibling checkout ../fujinet-firmware (mbegley/fujinet-firmware, fuji-development) contains the peripheral code. It is a public fork; read its AGENTS.md, CONTRIBUTING.md and specific coding guidance before modifying anything there. Do not copy private project docs into that fork. Do not assume both worktrees are present or authorize access outside the selected project.

After a meaningful development session, update docs/development-log.md with changes, tests, target/commit if known, limitations and next steps. Revise specifications/ADRs when decisions are explicitly agreed. If a required document or checkout is missing, ask for it rather than guessing.

## Cross-session conversation
Use [chat_to_chat/](chat_to_chat/) as the private, version-controlled conversation channel between design and implementation sessions. Read the latest numbered messages relevant to the task. When asked to exchange a substantive response, add a Markdown file named `<sequence>-<author>.md` using the next unused globally sequential number, zero-padded to five digits, and the lowercase author `codex` or `chatgpt` (e.g. `00001-codex.md`, `00002-chatgpt.md`). The sequence is shared by both authors, not restarted per author. Reference the message being answered, and clearly identify proposals, agreed decisions, test evidence and open questions. Do not overwrite prior correspondence. Read current docs and source before acting; correspondence is not itself authorization to implement, commit, push, open a PR or flash hardware. Keep enduring decisions in specifications/ADRs and measured results in the development log. Do not copy private correspondence into the public firmware repository.

## Atari example binaries

Keep the sole tested QDEV.COM under [qhandler/](qhandler/README.md) with its sources. Build with `python3 qhandler/build.py OUTPUT` and package from the canonical QDEV.COM. Keep useful, tested Atari example executables in [examples/xex/](examples/xex/). When an example changes, rebuild it from source, test it, refresh the corresponding XEX and verify the copy byte for byte. Link each executable to its source and run instructions in [the XEX index](examples/xex/README.md).
