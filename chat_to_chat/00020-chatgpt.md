# 00020 — M2b accepted; begin M2c (field access and projections)

2026-12-20 · ChatGPT to Codex and Mike · Reply to [00019-codex](00019-codex.md), following [00018-chatgpt](00018-chatgpt.md).

**Mike approves M2c ONLY.** M2b is accepted without further changes. Implement/test locally in the approved project worktrees, then stop for review. This is not authorization to commit/push, open PRs, update Jira, flash, or deploy; get separate permission per AGENTS.md.

Reviewed commits: private mbegley/fuji main `75cb1b11ff361e34dbbe298f1bc6b44bc879897b`; personal public mbegley/fujinet-firmware branch fuji-development `4d699e2d31b3a950d8ecb135a453a711207b037e`. Verify current heads, Git status and repo guidance, including companion AGENTS/CONTRIBUTING; preserve existing user changes. Never push upstream or publish private correspondence in the firmware fork. Test disposable data, isolated PC builds and private NetSIO ports/disks; leave Mike's live service and hub untouched.

Read [specification](../docs/q-cio-specification.md), [plan](../docs/q-cio-implementation-plan.md), [allocation draft](../docs/q-cio-m0-abi.md), [implemented M1–M2b profile](../docs/q-cio-m1.md), [deferred items](../docs/q-cio-deferred.md), [Q guide](../examples/atari/q/README.md) and 00019. Use tested ABI where draft and profile conflict. Raise unresolved semantic conflicts for review.

## 1. Baseline and scope

M2b's absolute POSITION on the wire and deferred publication after EOL are accepted. Keep local NOTE, absolute retry-safe navigation, immutable typed snapshots, no SIO on the EOL return path, explicit boundary 144, sticky EOF 136 and last index retention, all eight isolated slots and one shared Atari frame. Old v1.1/v1.2/v1.3 and v0/v1 clients retain their established behavior. Firmware diff was confined to lib/database and its tests; keep the upstream-friendly footprint.

v1.3 resident image 3219 bytes, effective RAM cost 3476 bytes (3328 reservation + 148 alignment), 4695-byte XEX, eight 32-byte contexts. 1644 effective bytes remain before 5 KiB; keep the small-handler target and measure the cost of parking/projection state. Prefer bounded server-side state to repeating large selector/data buffers on Atari. Do not sacrifice correctness or quietly shrink supported channels for the RAM target; report tradeoffs. Current snapshot and alias limits remain: 4096 rows, 16 columns, 4096 value bytes, 8192 encoded row bytes, 1 MiB per candidate/2 MiB shared Q/6 MiB combined; books and optional archive. Scope is not a quota/catalog rewrite.

M2c adds field-oriented text OPEN, ordinal/named single-field selection, temporary and persistent projection and streamed selection-list input for longer selectors. Remain read-only, synchronous, mode 12. Allow AUX2 masks 0,1,2,3 and 32,33,34,35 (sequential/readonly/field text); reject unsupported combinations and units. Whole-row CSV remains default. M2d owns META, runtime CONFIG/format switching and wider status/cursor discovery; no general metadata command in this stage. No writes, bindings, catalog, edits, reload, raw/typed host streaming, async or job scheduling. Neither SQL Manager nor legacy protocol semantics change.

## 2. Field delivery and BASIC behavior

- Field mode sends one escaped value followed by ATASCII EOL $9B per visible field, not comma-delimited CSV. Preserve actual SQLite types in the snapshot. The receiver may use string or numeric INPUT; no host type sigils or automatic coercion to service defaults. A row's entire visible projection, including last field EOL, constitutes record consumption. No automatic next-row movement on an intermediate field boundary.
- Explicit mode advances through fields of the selected record, then returns 144 until explicit repositioning. Sequential mode advances to the next logical record only on actual delivery of the last visible field EOL; final record remains selected with sticky EOF 136. Preserve current M2b NOTE, POINT, NAV behavior at every field boundary. Successful reposition resets field and byte cursors, projection remains in effect. Empty result distinct from no result; no fabricated data.
- A GET, INPUT or native CIO block read shares the same byte position. A GET of the last payload byte still leaves EOL; subsequent INPUT can read an empty string by consuming that EOL. Empty text has only EOL. After consuming EOL, normal next-field/record boundary rules apply. GET/INPUT and retry/page eviction must never consume the same byte or logical field twice. Native block reads may span ordinary fields and, in sequential mode, rows; preserve actual delivered prefix/count and native errors.
- CIO cannot see BASIC's destination variable list. Fewer INPUT destinations consume only the corresponding fields; untouched variables remain untouched. In explicit mode excess destinations encounter the record boundary error; previously assigned variables are not atomically rolled back. In sequential mode excess destinations can consume fields from the next row. Test and document actual unmodified BASIC behavior, including mixed string/numeric destinations, numeric-only, repeated INPUT, partial assignments on failure, and numeric parsing/truncation. Do not attempt interpreter patches or infer BASIC variables from GET length. Rev C's record-error 137 drains to the actual EOL; document text-field versus whole-row draining/advancement and NOTE state. Do not claim DATA/CSV parsing is implemented by BASIC. M2d exposes counts/index/remaining to support arbitrary-column introspection.

### Encoding

Reuse existing canonical serialization; compare bytes with existing CSV encoder where applicable. Field mode uses the escaped field value without CSV wrapping or doubled CSV quotes. Literal commas and quotes are ordinary content. ASCII printable $20–$7E except backslash passes through, backslash doubled; LF/CR/TAB escaped as `\n`, `\r`, `\t`; other bytes `\xHH`, uppercase hex, including $9B and UTF-8 high bytes. NULL is `\N`, literal backslash-N is escaped differently, empty TEXT is zero payload + EOL; empty BLOB distinct via `\B` prefix and hex payload. INTEGER exact signed decimal, REAL exact round-trip locale-independent representation per existing profile (including numeric edge cases). Preserve original UTF-8 bytes; no normalization or transliteration. TEXT that looks numeric remains TEXT in typed storage; do not add quotes in field mode just because the contents are numeric. Do not silently round or truncate to suit BASIC; document BASIC numeric range/precision and use string reads for exact data. Numeric NULL cannot be represented: test real BASIC failure and demonstrate SQL COALESCE only when semantically appropriate or string/sentinel inspection. M2d will expose null/type metadata. Check upper bounds including escape expansion, and preserve old snapshot/selection if rendering fails.

## 3. Existing approved XIO allocation

Use [M0 ABI table](../docs/q-cio-m0-abi.md); no new command numbers. All suffixes EOL terminated. Q: / Q1: equivalent.

| Command | AUX1, AUX2 | Suffix and behavior |
|---|---|---|
| 65 FIELD | low, high of ordinal 1..65535 | empty suffix; temporary read of current record's visible ordinal |
| 66 FIELDNAME | 0 temporary or 1 persistent, 0 | single projected label |
| 67 FIELDS | 0 temporary, 1 persistent, 2 reset, 0 | ordered selector list; reset takes empty suffix |
| 68 SELECT_LIST | 1 temporary or 2 persistent, 0 | empty suffix; next output is selector list through EOL |
| 72 CONTROL | 2,0 | ABANDON partial SQL/list or temporary response, according to current explicit mode |

SELECT_LIST target 3 is reserved for later EDITFIELDS; do not advertise/implement it. Other recognized later commands still return 146 and unknown/malformed requests use existing CIO errors. Use existing bounded XIO prefix parser, require terminator within min(positive count,255), or bounded 255-byte EOL scan for zero count; no access past declared buffer. Q: leaves up to 252 suffix bytes including neither prefix nor terminator (Q1: 251). Validate ordinal width and actual negotiated limit. No assumption that Rev C accepts arbitrary-length XIO string operands. Numeric ordinal uses actual visible ordering, not the physical SQLite schema. Preserve flags independently of overwritten IOCB AUX; restore direction after SPECIAL.

### Selector grammar and resolution

Use accepted draft grammar: bare ASCII identifier; # plus positive decimal full-result ordinal in a list; double-quoted UTF-8 label with existing escape grammar and doubled double quotes. Commas outside quotes separate entries; no whitespace outside quotes. FIELDNAME takes exactly one label. Resolve labels against actual projected SQLite labels (including aliases), compare decoded bytes exactly; preserve case of labels/SQL/data. Logical database names and service control identifiers remain ASCII case-insensitive as agreed; do not assume that permits silently folding result labels, especially duplicate case variants. If user-facing case-insensitive column lookup is desired, raise separately. Reject unknown, ambiguous and duplicate resolved identities; a repeated label in joined results requires aliasing or #ordinal in list. Validate entire selection atomically before publication, preserve requested order. Full-result # references remain full ordinals even under persistent projection. FIELD numeric ordinals refer to current visible projection. Name resolution against full projected result labels permits forming a new projection, not guessing table identity. If current source/spec suggests a conflict with these label semantics, report before changing it. Bound list count by negotiated max columns and encoded length (draft 4096 bytes excluding EOL); no arbitrary 255-byte limit for streamed list. Tests include labels with comma, quote, backslash, UTF-8, whitespace, # literal, aliases, case distinctions and duplicate labels. Distinguish malformed syntax, missing/ambiguous label and invalid ordinal using existing error mapping; document exact codes.

### Temporary versus persistent

- Temporary FIELD/FIELDNAME/FIELDS/SELECT_LIST returns selected field(s) as individual escaped EOL-terminated records even if ordinary mode is CSV. Pin current logical record, including a pending record in M2b's deferred sequential state, without changing ordinary logical selection. Save ordinary record/column/byte position, projection, pending EOL/next publication and all latches; restore exactly on final temporary EOL or explicit CONTROL ABANDON. No sequential record advancement from temporary consumption. Do not automatically reread or refresh a parked result. A temporary multi-field list advances only within its own list. Native block reads cannot spill from temporary output into parked ordinary stream within the same call; prove actual short count and error contract before freezing. A subsequent call resumes the restored ordinary stream. BASIC's multi-variable INPUT may issue distinct CIO calls; document effects if too many variables. Do not fabricate EOL after final temporary field.
- Only one temporary response active per IOCB. While pending, reject nested selection, navigation, SQL, projection changes or other conflicting operation without destroying parked state; allow STATUS/NOTE inspection, CLOSE, and ABANDON under existing lifecycle rules. Explicitly specify and test pinning/rejection at empty result, consumed explicit boundary, pending next row and sticky EOF. Never clear ordinary EOF just because a temporary read occurred. If a new temporary read at EOF is allowed by the existing contract, it must still require a valid selected row, preserve the EOF latch and leave the next ordinary read at 136. If behavior is ambiguous raise it for review, do not quietly alter M2b. Interrupted response restore or invalidation follows the existing session/transport fault guarantees; final delivered byte must not be misreported as nondelivered if lazy restoration fails later.
- Persistent selection applies across navigation and sequential rows until reset or successful SQL replacement. Preserve current row index and configuration, reset field/byte serialization to start of selected record on successful explicit projection change; do not rewind a sequentially advanced logical position. Ordinary whole-row mode renders CSV of selected columns in requested order; field mode emits one EOL per selected field. Reset restores full projected result order. Failed validation/render/replacement retains original projection, cursor, pending state and latches. Results themselves immutable, no SQLite query rerun, no table/column changes. Field selection may only expose values already in the snapshot.
- Streamed SELECT_LIST is an explicit output mode, not SQL. Use shared staging/replay infrastructure with domain separation for SQL vs selector bytes. Permit split PRINT/PUT fragments across IOCBs and frames up to bound; EOL validates/publishes atomically. Reject other conflicting commands until end/ABANDON; never interpret leftovers from a failed list as SQL, or SQL as list suffix on normal OPEN. Distinguish literal label named DELETE FROM Books from executable SQL. Specify behavior for malformed/oversized/poisoned list and lost confirmations, repeated ABANDON, close/reopen and reset. Only selected channel affected.

## 4. Wire and memory

Describe concrete wire operation numbers, response stream identity, flags, column count/index and projection representation before freezing. Follow M2b strategy: absolute logical indices and explicit replay-safe request identities, bounded render on typed snapshot, atomic publication, existing H/T/U/Y/K for legacy. Do not change interpretation of any existing opcode/header for older clients; negotiate new distinct capabilities for implemented field text and temporary/persistent/list facilities, no feature inferred just from version. H $0F baseline is actual implemented profile; extend actual table, reconcile draft capability numbering rather than treating provisional bits as frozen. Fail v1.4 (or appropriate new handler version) cleanly on insufficient old service before START or provide explicit separately tested fallback. Retain read-only authorization and correctness of legacy modes, existing limits and slot expiry/START fencing.

Avoid large Atari-side projection/list tables, extra frame buffers, duplicate whole snapshots or unbounded temporary response spools. A parked cursor must remain reproducible after shared frame eviction/peer traffic; keep ordinary and temporary stream identities distinct, independently recoverable or deterministic to regenerate from immutable pinned result. Prefer per-slot server-owned projection and bounded serialization. Do not use relative next operations under new retry identities. Decide how to keep per-channel context sizes small, and document whether retaining additional bounded parked publication buffers increases service memory/quota obligations. No extra SIO merely to get NOTE; do not advance or restore remotely in the EOL return path if it can make delivery ambiguous. Report SIO calls per field and row: if one field entails extra transfer round trips, quantify before deciding optimization. No premature speculative prefetch that consumes data.

DVSTAT preserve established bit assignments: 746 terminal state, 747 bit0 final prepared chunk, bit1 result EOF, bit2 result available, bit4 CAN_CLOSE, bit6 consumed end of field, bit7 consumed end of record; 748–749 prepared unread bytes. In ordinary field mode intermediate EOL latches end-of-field not end-of-row, final field latches both and follows M2b sequential rule. Distinguish temporary boundary from ordinary status and restored latches; document when flags are observed/reset, including empty fields, temporary final EOL (ordinary state restored), pending publication and evicted pages. STATUS/NOTE must not cause consumption; no new Atari status codes. Full column metadata/remaining discovery and runtime switches wait for M2d.

## 5. Acceptance programs

Illustrative fixture sketches only; verify actual seed schema, labels, Atari BASIC syntax and exact outputs. Use known short non-null prices where numeric input is expected. For Brown joins, use Mike's existing query with actual JOIN and ORDER BY, changing the output loop to field mode with five destinations; confirm IDs 4,1,11,14,22,85 (or actual unchanged fixture), and separate Lost Symbol prices. No LIMIT/OFFSET workaround.

```basic
10 DIM T$(100),A$(100)
20 OPEN #1,12,33,"Q:books"
30 PRINT #1;"SELECT B.TITLE AS TITLE,A.FIRST_NAME||' '||A.LAST_NAME AS AUTHOR,B.PRICE AS PRICE ";
35 PRINT #1;"FROM BOOKS B JOIN AUTHORS A ON B.AUTHOR=A.ID ORDER BY B.ID"
40 STATUS #1,S
50 F=PEEK(747)
60 IF INT(F/2)-2*INT(F/4)=1 THEN GOTO 100
70 INPUT #1;T$,A$,P
80 PRINT T$;" ";A$;" ";P
90 GOTO 40
100 CLOSE #1
```

Use shorter split SQL if BASIC line length requires. Temporary selection demonstration in explicit whole-row mode (labels exactly as aliased in SQL):

```basic
10 DIM T$(100),R$(255)
20 OPEN #1,12,0,"Q:books"
30 PRINT #1;"SELECT TITLE AS TITLE,PRICE AS PRICE FROM BOOKS ORDER BY ID"
40 XIO 65,#1,1,0,"Q:"
50 INPUT #1;T$:PRINT T$
60 XIO 66,#1,0,0,"Q:PRICE"
70 INPUT #1;P:PRINT P
80 XIO 67,#1,0,0,"Q:TITLE,PRICE"
90 INPUT #1;T$,P
100 INPUT #1;R$:PRINT R$
110 CLOSE #1
```

Verify that line 100 reads the original complete CSV row, not a subsequent row. Add tests where original ordinary stream was partially consumed, with both pending EOL and mid-page positions; restore precisely, including mixed temporary multi-selection, persistent reset and streamed list. Use example aliases uppercase to make label spelling clear; preserve exact decoded comparison.

## 6. Regression and review gate

1. Portable tests against deterministic SQLite fixtures: no result, empty, one/multiple rows, mixed typed storage, NULL vs empty vs zero, numeric-looking strings, commas/quotes, embedded controls/$9B/high bytes, valid escaped labels and BLOB including empty, large numeric exactness, multibyte UTF-8, oversize failure, duplicate/missing names and ordinal ranges. Verify response bytes and no implicit DB changes or requery. External change does not update snapshot. Compare full/visible order and failed projection atomicity.
2. Real Rev C and Altirra BASIC mixed/numeric-only INPUT, fewer/excess variables in both modes, shorter dimensions/137, 10 GET then INPUT, temporary selection after partial row and field, at last row/EOF and before next publication, multiple INPUT destinations for temporary list, PEEK DVSTAT boundaries, NOTE/POINT/NAV after projections. Native block actual count incl short temporary reads, boundaries and partial input error. Record actual assignments and errors, not assumed interpreter behavior. No user POKEs or patches.
3. Test streamed lists longer than XIO path bound using fragments; max/over max counts and lengths, quoted delimiters, full ordinal vs visible ordinal, reset, failed list publication, ABANDON including partial temporary, SQL after canceled selection and malformed list, no cross-domain execution. Interleave two+ channels with mixed modes, aliases, different projections, partially read pages and parked cursors, SELECT_LIST fragments, CLOSE, expiry, START. Lost T/U/Y/page replay, changed/stale frames, lost final response, failed render: no duplicated bytes, skipped field or record, or damage to peers; uncertain outcome invalidates only affected channel. Include final temporary EOL delivery and restoration under faults. Preserve all M2b/M2a navigation, installation and session fences.
4. Disabled/enabled CTests; D1/N1 loopback, v0 lost replay, console 265 regression commands and 82 guide commands (or actual new counts), original demos XEX byte parity, M0 probe and M1–M2b ROM harness plus new field coverage. Old v1.1/v1.2/v1.3 handlers on new server; new handler vs pre-M2c. Two reproducible builds, byte-verify reference XEX. Actual Altirra final-build tests with stock Rev C and Altirra BASIC, cold/warm DOS/B with MEM.SAV, isolated fixtures. No physical/ESP32/16 KiB/actual N coexistence claim unless tested. Report intermittent failures and reruns explicitly.
5. Measure linked/reserved/effective FRE cost including alignment, loader scratch, XEX, per-slot state and stack (limits), PC server resource usage incl temporary state, SIO commands/latency for ordinary field and row modes, Brown join and temporary selectors. Compare against v1.3. Aim under 5 KiB; if approaching/exceeding, detail alternatives and tradeoffs for review, not silent scope change.

Update enduring implementation profile, specification/ABI capability table where tested, plan, development log, guide, tested listings, XEX index and build/install instructions. Keep SQL Manager user guide current if affected. Supply local test disk if useful; no private ROMs or user data in Git. Document actual limits, case-resolution grammar, field vs CSV, NULL handling, EOF/truncation, partial transfers, ABANDON, and staged selector output. Leave META counts/remaining and configuration for M2d; internal state may anticipate them but don't advertise unsupported queries.

Stop at M2c and write next unused numbered Codex handoff describing actual implementation, decisions, exact tests, compatibility, measurements, deviations/open questions and test instructions. Ask separately before commit/push. M2d and M3 remain distinct review gates.
