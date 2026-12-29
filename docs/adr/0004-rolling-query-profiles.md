# 0004 — Paired experimental Q profiles

Accepted 2026-12-28. Applies to Q between a native client and the optional query service. SQL Manager's separate console interface and the application CIO contract are unchanged.

1. Roll the experimental client and service forward together. No general cross-version compatibility promise. Preserve exact matched revisions, build inputs, traces and artifact hashes for rollback. On an incompatible change, old and new peers must refuse cleanly in either direction.
2. Specify one protocol version and complete required profile per client. FujiNet evaluates dependencies and supplies a bounded explanation. The client validates the envelope, enforces acceptance and repeats it on each fresh session, including warm reconnect. No per-command inquiry or fallback. Handler, wire and service identities are independent.
3. On failed installation, transient code prints a bounded safe diagnostic through the editor, restores state and continues boot without registering Q or requiring a key. Preserve existing installations. Defer a minimal diagnostic-only registration to a later decision with zero resident cost on successful installs.
4. Keep one active implementation. Remove replaced wire operations when changing profiles. Keep authoritative SQL, permission, quota and projection logic portable on the service. Keep CIO memory safety, encoding, local error precedence, delivery, identity and recovery on the client.

Acceptance compares application observations and independently verified database effects to the frozen reference. Preserve historical matched wire traces and exact comparison. A revised profile needs separately specified packet assertions and negative tests before recording its own digests. Explicitly account for every changed field, operation and fault edge. Preserve the original token mapping and restricted polling rules. Never normalize away status or payload differences. Run archived clients against pinned matching services. Document any exact version-reporting exception. No production compatibility promise follows from this decision.

## Activation decision, 2026-12-28

[00070](../../chat_to_chat/00070-chatgpt.md) resolves the [transition question](../q-m8d.md). Installation observes compatibility with H only. It leaves session readiness clear. An idle installation, a failed probe and locally rejected OPENs leave previous work subject to its original expiry. The first locally valid OPEN after install or warm reset probes again and requests START. A remote refusal can therefore follow rollback of previous work. Loss of the START result cannot undo replacement. Reuse the established session across slots.

The challenge is an observation. There is no provisional session, ticket or extra activation exchange. Revisit that design only by separate decision. See the [paired candidate](../q-cio-m1.md).

## Informational versions

[00074](../../chat_to_chat/00074-chatgpt.md) confirms that profile dependencies govern compatibility. A fresh START carries three independently bounded unsigned 16-bit display components. Zero has no special meaning. Keep those bytes in full replay equality. A different version under the same accepted request identity is a conflict. Neither the display value nor its format grants permissions. The corrected service must precede client upgrades.
