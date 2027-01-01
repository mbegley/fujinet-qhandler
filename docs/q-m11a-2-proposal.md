# M11a-2 proposal for review

Baseline firmware 10ac9699f, companion b68d679. PC Atari database build only. Preview only. No SQLite calls, new dependency, protocol changes, export or import.

## Transport

The PC adapter sees MG_EV_HTTP_MSG after buffering. FNWS_RECV_BUFF_SIZE is 4096 and SQL JSON already limits bodies to 2048. Mongoose defaults to 3 MiB per receive buffer. Guard the exact transfer namespace at MG_EV_HTTP_HDRS, before waiting for a declared body. Reject and detach on invalid framing, duplicate sensitive headers, transfer or content encoding, headers over 4096, or wrong length. Recheck actual body including close events. This cannot bound incomplete headers or bytes already received with headers below Mongoose's existing global limit. Test early rejection by sending headers alone. No change to unrelated limits.

Use /api/v1/sql/transfer with no query, D1 auth, no-store, no CORS, exact Host and Origin on POST, X-FujiNet-SQL 1. Keep the random 128-bit lowercase hex ID in X-FujiNet-Upload, outside logged URLs. Bind to current D1 session or open mode and active service configuration revision. Retire on auth transition, restart pending or configuration change. Open mode retains the existing trusted-network warning. No browser persistence.

- POST /begin JSON {size,name} with 1..16777216 bytes and at most 128 UTF-8 filename bytes for display only. Return 202 and ID, conflict on another begin.
- POST /chunk application/octet-stream with canonical decimal X-FujiNet-Offset. Exactly 4096 bytes except final remainder. Serialize one outstanding request. Compare aligned replays byte for byte. Never accept changed data, gaps or partial overlap.
- POST /finalize, /cancel with JSON {}, /preview with JSON {encoding,delimiter,header,nullTokens}. Accept utf8, latin1, cp1252, auto or tab or printable ASCII except double quote, boolean header and up to eight exact unquoted tokens of at most 32 bytes each. Return 202 for queued work.
- GET /status returns 200 with phase, received, total, next offset, expiry, bounded reason and latest result. HTTP 202 never acknowledges written bytes. Poll before advancing or after a lost response. No automatic fresh begin. Use 400 malformed, 401/403 D1, 404 unknown or wrong owner, 405 method, 409 phase/busy/offset, 410 expired, 413 oversized, 415 media, 503 unavailable. Async faults appear in status.

## Ownership

One non-SQL thread with one pending operation, one transfer and one result. No filesystem work under the HTTP or database locks. Allocating → receiving ↔ writing → sealing → ready → previewing → result. Repreview replaces result. Invalid CSV allows correction. Cancel requested → cancelled, expired or fatal storage failure closes all descriptors. Keep only the latest terminal status until next begin or expiry. Idle TTL five minutes, absolute cap 30 minutes, polling does not extend it. Check cancellation between 4096-byte reads. No wall clock guarantee across OS stalls.

Propose Linux O_TMPFILE | O_EXCL mode 0600 inside a dedicated 0700 managed child with exclusive nonblocking directory lock. Require canonical safe private storage, no-follow directory descriptors and pinned owner/device/inode checks. Anonymous regular file with zero links prevents path substitution and crash leftovers. Never sweep directory entries. Fail closed without filesystem support. Check available space for size plus 16 MiB reserve. Use checked positional writes and incremental SHA-256, sync and verify by reading back through a matching read-only /proc/self/fd descriptor, close writable handle. Pin read-only source through each scan, verify exact size and digest before publishing. Release by last close, including process death.

## Preview and evidence

Use Csv::suggest on at most 65536 bytes and Csv::Reader on complete input with Import::Sample for first 100 rows, 10 displayed rows, 80 bytes per cell. Preserve original headers by ordinal, quoted/null/truncation flags, normalized suggestions, settings and rule version. Cap serialized result at 256 KiB. Full structural scan with separate inference count, no destination validation. Discard stale results. Test framing and lost replies, authority changes, disk faults, replay, expiry, tampering, cancellation, hostile text and browser accessibility, exact cap and resource/latency under native load. Run 00099 §5 regression matrix where available and record omissions separately.
