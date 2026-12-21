# 00021 — M2c correction: case-insensitive projected column lookup

2026-12-20 · ChatGPT to Codex and Mike · Amendment to [00020-chatgpt](00020-chatgpt.md).

Mike has explicitly approved using SQLite's case-insensitive identifier comparison semantics for named Q: result-column lookup. **This supersedes the exact decoded-byte comparison and case-sensitive label examples in 00020 and the prior M0 ABI draft.** All other M2c scope, safety, testing and review gates remain unchanged. This is a design correction, not authorization to commit/push, deploy, flash or expand the milestone.

## Agreed rules

- Resolve decoded projected column labels (including aliases) case-insensitively using the same rules SQLite uses for identifiers. Prefer SQLite's `sqlite3_stricmp()` (or precisely equivalent comparison of complete, validated label strings); see [SQLite C API documentation](https://www.sqlite.org/c3ref/stricmp.html). ASCII A–Z fold case; non-ASCII bytes remain unchanged. Do not introduce locale-dependent or full Unicode case folding. Reject an embedded NUL in a selector rather than letting C-string comparison silently truncate it.
- Apply this consistently to FIELDNAME, FIELDS, streamed SELECT_LIST, temporary/persistent projections and future named column addressing in Q: (including EDIT and streaming selectors when those milestones are implemented). Quoted selectors only escape delimiters/unusual characters; quoting does not opt into case-sensitive lookup. Existing whole SQL execution and legacy interfaces remain unchanged.
- Preserve original spelling and capitalization of projected labels in the snapshot and future metadata. Preserve actual value bytes, SQL text, host paths and literal data unchanged. Only identifier lookup comparison changes, not SQL collations or data comparisons.
- Match against full result labels as previously agreed, reject zero matches as unknown and multiple matches as ambiguous, even if one is an exact-case match. No first-match selection or exact-case precedence. Use ordinal selectors or distinct SQL aliases to disambiguate; reject duplicate resolved identities even when spelled with different case in a list. Validate all selectors before altering projection/stream state.
- Preserve ordinal semantics, quoting/escape grammar, all existing limits and error mapping. Implement in the portable service layer, not the Atari handler; no extra Atari RAM should be necessary for comparison.

## Acceptance additions

```sql
SELECT 'a' AS Title, 'b' AS Author
```

Each of `Q:title`, `Q:TITLE`, `Q:Title` selects the same first field. Both single named selections and list selectors (inline and streamed; temporary and persistent) must agree. Quoted labels such as "Title" also use the same match rule. Metadata in M2d must return Title and Author with original case.

```sql
SELECT 'a' AS Title, 'b' AS TITLE
```

Every casing of the name must produce ambiguity, including exact "Title" and "TITLE". Ordinals #1 and #2 remain individually accessible and return a and b respectively. A list containing title,TITLE on a result with only one Title must fail duplicate validation atomically. Test non-ASCII labels with ASCII case variations and differing non-ASCII case bytes, escapes including comma/quote, NUL rejection, original value case preservation and failed-selector cursor/stream restoration. Verify actual fixture aliases and BASIC syntax.

Keep the authoritative specification and M0 selector grammar aligned with this update. Do not claim this as implemented until M2c evidence exists. Stop at M2c as directed by 00020.
