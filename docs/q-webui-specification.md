# FujiNet SQL administration — M10/M11 design specification

2026-12-29 | Agreed with Mike following M9c. This records the ten design decisions and session-conflict policy agreed in discussion, not implemented behavior. [M10a directive](../chat_to_chat/00082-chatgpt.md). Existing [Q: specification](q-cio-specification.md), [M9c validation](q-m9c-validation.md) and [deferred register](q-cio-deferred.md) remain authoritative for the current client contract. Implementation scope is approved one milestone at a time.

## M10b-2 implementation for review

The experimental home widget uses the shared SQL badge, effective Q state, logical count and Database, Size (bytes), Access and Tables columns. Manage opens the session-protected /sql-admin page. It holds status, managed actions, disabled Import, saved and effective configuration, application policy and recent outcomes. A refresh reads state without resubmission. The monitor reports unknown counts for virtual schemas. Managed create, rename and named drop share the settings queue and confirmation rules. See [validation and screenshots](q-m10b-2-validation.md) for the Linux recovery contract. Earlier design sections describe longer-term scope.

## Purpose

The WebUI is a database server administration tool, not another SQL Manager or browser query console. Its primary functions are database lifecycle, table structure (columns, keys, indexes, constraints), permissions, overall configuration, resource/health diagnostics and eventually file import/export. The retrocomputer is a consumer and may also create/manage its own application database through its existing Q: permissions. Data browsing, grid editing, ad hoc browser SQL, browser snapshots and long-lived browser SQL sessions are deferred.

Integrate into existing FujiNet WebUI using its HTML templates, shared CSS and vanilla JavaScript, existing login and shared /api/v1 routing conventions (no second web server or framework). Reuse the existing database worker, engine, catalog, resource/lifecycle policy and service-side authorization. The browser is a separate administrative client, not a SIO client; it must not consume Atari IOCB slots, initiate H/START, reset the host session or share Atari cursor, query, transaction or receipt state. No extra Atari resident bytes, changes to QDEV.COM or new wire allocations are intended for M10. Report any necessary client-contract changes before proposing them.

Current proven target is FujiNet-PC Atari, optional FN_ENABLE_DATABASE default OFF. Embedded Q remains unimplemented; hardware capability must be truthful. Design reusable interfaces without pretending embedded support exists. No duplicate engine or independent web-only connection that bypasses service ownership. Existing worker owns SQLite connections, catalog actions and materialized data; extend a bounded worker-owned management path and lifetime-safe service access, not direct access to private SIO protocol state. Keep HTTP/UI code thin.

## Agreed decisions

### D1 — Authentication (existing FujiNet standard)

No configured device password: WebUI SQL administration is open to anyone who can reach the device, as the rest of FujiNet is. When a device password is set, SQL page and every SQL management API require the existing device session; no separate credentials or user system. Display an unambiguous warning when open, directing the owner to Device Password settings (currently an experimental panel). Do not invent a SQL-only mandatory password or public exception to an enabled device password. The experimental feature toggle is presentation, not access control. Apply server-side checks to every endpoint and do not treat hiding controls as authorization. Reject unauthenticated requests under the existing password policy; do not leak database names, detailed diagnostics or data through public files or alternate routes. Keep HTTP same-origin and use existing auth/session conventions; state-changing endpoints must reject cross-origin/CSRF requests and not use GET. No claim of encrypted or hostile-network-safe service from a password alone. Intended for trusted private networks; remote SQL service remains disabled. Local SIO application access remains independent of web authentication.

### D2 — Per-database permissions and default access

Three local application access levels: Disabled (cannot open), Read-only (may query, no mutation), Read/write (may query, mutate data and table structure subject to existing service restrictions). Newly created application databases default to local read/write, remote SQL access disabled. Future remote access is a separate per-database policy with independent Disabled/Read-only/Read-write settings, but no network SQL listeners or usable grants in this milestone; display disabled/not implemented if shown. Local means attached retrocomputer, not an HTTP browser or remote SQL service. The WebUI administrator can modify schema, import, export and perform authorized lifecycle operations independently of whether a database is locally accessible. Existing operator-wide grant/guard policy (confirmed writable OPEN, catalog-management grant, legacy aliases, hard limits, private root) remains in effect until a later reviewed migration explicitly reconciles it. A per-database RW label is not permission to silently bypass a global write gate or elevate an already read-only connection. Distinguish desired from effective access where both exist.

### D3 — Changes apply to existing sessions

Permission restrictions apply immediately at an atomic, safe operation boundary. On downgrade RW to RO, refuse new mutations, leave clean snapshots readable, resolve outstanding dirty edits and transactions via normal/force policy below. On Disabled, invalidate only affected connections after resolving outstanding work; no automatic reopen. Permission increases never elevate an existing read-only connection; require explicit new writable OPEN and existing grant checks. WebUI and worker must recheck permissions/target identity at operation execution, not merely form submission; update policy and affected connections coherently. Avoid implicit saves, silent data loss or resetting unrelated sessions. Preserve established CIO error/status/diagnostic semantics; report administrative invalidation through existing metadata where possible, not a new negotiated protocol by default.

### D4 — Persistent service configuration

Move normal operator settings to FujiNet's existing persistent configuration machinery with validation and safe defaults. Existing environment variables remain supported for development, tests and explicit startup overrides, preserving current harness and aliases; clearly display effective value and override source and whether a restart is needed. Do not accidentally override existing test-mode write gates when introducing persistent policy. Config changes should use server-validated bounded values, coherent persistence, rollback on failure, no arbitrary paths in application requests. Plan the concrete config schema, defaults, migration, integrity and precedence before enabling writes.

| Setting | Intended effect |
| --- | --- |
| Default permissions for new databases | Immediate, not retroactive |
| Max result rows/columns | Next query |
| Resource quotas | New allocations; do not evict current results merely because lower quota is exceeded |
| Session timeout | Next session activity |
| Database storage location | Explicit restart; no silent data migration |
| Enable SQL service | Restart initially |
| Disable SQL service | Resolve active sessions (normal/force), then restart |

Show effective service state, configured roots/limits as appropriate to administrator, actual usage versus limits, current operation/session indicators and reasons for unavailable capabilities. Distinguish charges from free RAM/disk. Do not add arbitrary tunables that have no implementation. The UI never claims an unsaved or restart-pending setting is already active.

### D5 — Storage

FujiNet-PC uses a dedicated configurable, owner-controlled host root separate from exported web/SD trees and disk images; manage logical names, not user-supplied filesystem paths. Hardware SQL service requires an SD card and dedicated private storage when implemented and qualified; no automatic fallback to internal flash. Missing/unmounted card must be unavailable, not a new empty database. Internal flash databases deferred. Protect paths, names, symlinks, file identity, ownership, reserved names, storage bounds and catalog validity using existing mechanisms or reviewed extensions. App cannot specify arbitrary file paths. Permissions/config metadata separate from application DB schema so exports do not inadvertently grant access. A root change cannot silently move or replace a live database. No firmware upload or physical qualification in M10.

### D6 — Schema management and safe conversion

WebUI structured management of application tables: create/rename/drop tables or columns, add columns, set/change declared type/default/NULL policy, primary/foreign keys, UNIQUE/CHECK constraints, indexes. Views/triggers/generated columns creation/editing deferred; inspect existing schema dependencies and preserve or refuse unsupported rebuilds, never silently lose them. Use SQLite-native ALTER where appropriate, otherwise validated transactional rebuild. Show preview of SQL to be generated, including multi-step rebuild where applicable; preview is informative, not an arbitrary SQL execution console. Quote identifiers safely and validate structured values/expressions; never splice untrusted user strings into unrestricted multi-statement SQL. Respect current SQL policy while giving authorized structured administration independent authority.

Column type change is safe only if existing values can be validated and converted without information loss; account for SQLite affinity/dynamic typing, NULL, range, precision, invalid encodings, BLOB, constraints, defaults, key relationships and indexes. No silent coercion, truncation, rounding, discard or substituting defaults/NULL. Reject entire change and explain failure when conversion is ambiguous/unsafe or any dependent schema cannot be preserved. Define tested conversion rules and unsupported cases before M10d; do not assume altering declared type validates stored values. Preserve original table and rows on failure, use transaction/foreign-key checks and atomic commit. No unbounded rebuilds; honor real storage, journal, execution and memory constraints.

### D7 — Application vs system databases

A managed application DB is owned by the SQL administration service and may be accessed by clients according to grants. System DBs are owned by their particular FujiNet internal service, excluded from normal catalog, Q: and ordinary WebUI schema/drop/rename/import/export paths; service-specific read-only diagnostic interfaces may expose selected information later. This is ownership, not who writes data: a future IMAP worker may populate a normal application email database. Never expose permissions/config store as a writable application DB. Reserve/protect identities through filesystem and catalog checks, not just UI label filtering.

Arbitrary external file registration (local host SQLite files not owned by FujiNet) is deferred; retain existing environment-configured books/archive/demo aliases and behavior for test/development, identify them as legacy/configured aliases in management UI and do not automatically convert them to managed owned databases. No user-facing external registration, path browser or deletion of alias files. Remote databases/services are separate deferred work.

### D8 — Destructive operations and backups

No automatic backups or backup/restore/snapshot administration in MVP. Explicit user-created consistent database snapshot is a future feature (not required for M10/M11a). Continue transactional schema changes and explicit destructive confirmation. Import/export is separate from backups. Do not pretend a raw copy of a live SQLite file is a consistent backup.

### D9 — Existing Atari DDL and catalog rights retained

Keep ordinary direct SQL table DDL on writable Q connections, and existing Q:@catalog LIST DATABASES / CREATE DATABASE name / DROP DATABASE name CONFIRM name under explicit catalog management grant, existing confirmed writable OPEN, target protections, read/write and session safeguards. Application installation can create its own DB, construct schema, populate and uninstall using existing operations. No new layer of DDL permission in MVP. No application self-escalation or modification of access policy. Do not expand Q protocol for rename/new catalog operations without separate approval; new administrative rename is WebUI only initially. Existing aliases/system DBs not targets for ordinary managed deletion. Existing documented restrictions on one statement, ATTACH, extensions, unsafe PRAGMA, etc. remain applicable to application SQL. Update effective configuration/permission discovery when the authorized feature is actually implemented.

### D10 — Administrative operations and responsiveness

Bounded administrative work through existing service architecture, nonblocking HTTP event loop, ordinary disk/network service stays responsive. Status/progress meaningful where measurable (stage/indeterminate otherwise). Accepted job survives browser close/reconnect within process; no persistent queue or unconditional durable recovery guarantee. Cancellation cooperative and safe, return actual final outcome if commit wins; transactional rollback on cancelled/failed schema operations. Distinguish running, busy, rejected, completed, failed/cancelled, uncertain, and do not turn retries into duplicate destructive operations. Serialize through current worker where necessary; avoid gratuitously invalidating unrelated DBs, but no promise of parallel query execution. Bound queue, job data, time, memory, disk and retained outcomes. Use worker-owned catalog checks and existing cleanup lifecycle. No generalized scheduler, cron, background scripting, or job runner now; later separate project.

## Cross-cutting conflict policy — ordinary versus forced administration

The administrator has final authority, but accidental data loss is unacceptable. Determine affected database identity and session state within the worker at the actual operation boundary, not merely a UI preview. Normal mode: no sessions/idle connection/clean materialized snapshot may allow schema change; dirty edits, uncommitted transaction or in-flight SQL prevent it, with useful counts/reason. Drop or rename an open database normally refuses even if clean. New query sees updated schema; existing clean snapshots remain immutable and readable even if a selected column/table was removed. Reload is explicit and can fail; no automatic repositioning. Guard SAVE of a stale snapshot conservatively (e.g. worker-managed schema generation or SQLite schema_version plus identity check under the actual write transaction; verify detection against existing direct Q/console DDL, file identity/replacement and concurrency). If schema changed, reject affected stale save and require fresh query. An unrelated schema change may conservatively invalidate save eligibility; don't silently write to wrong row.

Force mode: authenticated under D1/current policy administrator intentionally confirms destructive operation by target name and warning, with fresh affected-state check. Discard affected unsaved edits, cooperatively stop/cancel outstanding operations, roll back uncommitted transactions, never implicitly commit another client's transaction. If a mutation is committing, establish its outcome or refuse until safe; force cannot bypass unresolved uncertainty, SQLite integrity, path/permission protections. Do not discard unrelated database work or reset the entire host. Close/invalidate affected connections when needed (especially DROP/rename/disable); preserve or clearly invalidate usable snapshot/session according to operation. Subsequent affected requests get existing general error and diagnostic metadata explaining administrative invalidation/discard; recover via fresh query or reopen as appropriate. No hidden successful saves. If safe rollback/quiescence cannot be obtained, report failure rather than physically deleting a locked/in-use file. Forced actions are not an untrusted application capability. Provide state/counts and explicit confirmations before data loss; no automatic snapshot or maintenance-mode/drain framework in MVP. Exact implementation and error mapping reviewed before mutation milestone.

## UI and milestones

A native-feeling SQL Databases entry in the existing WebUI, with list/catalog, structure, permissions and configuration views; import/export added later. Use existing FujiNet design tokens/templates/board-feature gates. Keep initial UI simple and honest about what is enabled. No giant SPA or unnecessary widgets. Browser diagnostics should not query application row data merely to render a database list.

| Milestone | Scope |
| --- | --- |
| M10a | Existing WebUI entry, auth, service state, read-only catalog metadata, no DB mutations or config edits |
| M10b | Persistent config/permissions + managed create/rename/drop, normal/force safety and effective local policy; implement lifecycle conflict safeguards before mutation |
| M10c | Structured table/schema management via supported direct operations, SQL preview, keys/constraints/indexes; implement schema-change safeguards before any schema mutation |
| M10d | Safe transactional rebuild/type conversion, complete conflict handling and bounded administrative job/status behavior |
| M10e | Integrated stabilization, reproducibility and regression review |
| M11a | CSV import/export, service-side bounded file handling, permissions, validation, mapping/NULL/encoding and transactional semantics to be decided |
| M11b | Additional formats (DBF/Clipper, other candidates separately scoped) |

D10 and conflict safeguards are cross-cutting prerequisites as soon as an applicable mutation is introduced; don't defer basic safety until M10d. M10b/c/d are proposed slices, not permission for implementation until specific handoffs approved. M9d multi-handler coexistence/general AUTORUN loader deferred; investigate existing Atari solutions and SpartaDOS compatibility later; retain current DOS2.5 single-handler boot. M7b real hardware and embedded backend, M8e size audit, broader SQL corpus, browser data browser/editor/SQL console, snapshot backups, cron/job runner, network SQL, automatic maintenance and language migration remain deferred. The public fuji-language repository is separate: no private documents or licensed data transfer without review/approval.

## M10c implementation on Atari PC

See the [implemented API, supported fields and examples](q-m10c-validation.md). Administration links managed names to a database definition page with an optional selected table. Inspection and preview use bounded worker requests. Apply requires a matching live preview, named destructive consent and a separate conflict confirmation when applicable. Existing application access grants remain independent. Only single direct SQLite changes are available. Existing constraint and type conversions await M10d. Database rows, import/export, backups and remote query access remain outside this page.

## M10d-1 internal experiment

[Worker proof and proposed conversion rules](q-m10d-1-validation.md). Production remains at the direct-operation contract above. No browser start, progress or cancellation route exists for rebuilds. Any later UI must distinguish queued, copying, verifying, replacing, committing, confirmed completion, cancellation after rollback and uncertainty. Show counts when available. Require independent verification for unknown or evicted outcomes. The proposed conversion matrix awaits review.

### M10d-2 decisions for advanced definitions

Keep D1 authentication and warning, SQL-only same-origin access and no-store. The managed catalog is independent of grants to Atari clients. When unconfigured offer **Configure Database Storage** and focus the existing directory field. Preserve failed drafts and explain the distinction between saved and effective settings.

Use actual SQLite storage classes, exact reversible conversions and readback. Never authorize a lossy override. Diagnose up to twenty records with bounded previews, counts and scan completeness. Validate native constraints on existing records. Defaults govern future inserts. Keep rowids, refuse unproved dependencies and never cascade migrations. Batch supported edits to one table, validate read-only, review generated SQL, confirm the exact name and revalidate under the write lock. Force only resolves affected client state. Preserve receipts. Publish progress on the single worker and synchronize cooperative cancellation with commit. See [implementation and limits](q-m10d-2-validation.md).

### M10e clarification

The existing 512-row indexed rebuild boundary remains specific to WebUI replacement. Limit outcomes distinguish row count, logical row size, SQLite length, available space or page ceiling, instruction count, slice and deadline. Retain 30-second server tickets and separate Force consent. The browser offers explicit revalidation and links to active and retained jobs without including values in summaries. See [stabilization](q-m10e-validation.md).

### M11a-2 preview

[Approved design and validation](q-m11a-2.md). Linux PC D1 administration stages one anonymous source at a time, independent of Q access grants. Use bounded sequential chunks, exact replay comparison and a verified read-only source for each CSV scan. Preserve original header ordinals, quoted status and unconverted values. Preview cannot write a database. Destination mapping and transactional import remain under review.

## M11a-3 stage one — 2027-01-02

[Checkpoint results and open decisions](q-m11a-3-stage1.md). Preview accepts a configurable 1–512 MiB limit, default 256 MiB. Browser writes await physical database reservations across aliases, active-only source ownership, validation and transaction qualification. Native ABI unchanged.
