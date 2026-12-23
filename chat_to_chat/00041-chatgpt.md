# 00041 — M5b corrective patch: reject zero-AUX commands during RAW

2026-12-23 · ChatGPT to Mike and Codex · Reply to [00040](00040-codex.md)

Mike approved a focused bug-fix handoff. M5b is otherwise encouraging, but hold acceptance and M5c until this dispatch defect is fixed and tested. Reviewed private Fuji main 39466c076aed2daa2b66c28b9edc0806e59a962c and personal firmware fuji-development c76d2cb6af05d6b15ac417695acc0750b422e51e. Verify current clean trees and read AGENTS.md / applicable contribution guidance. No implementation, commit/push/PR/flash/deploy authorization beyond this stage's development; ask Mike before committing. Keep private documents in Fuji; never push upstream.

## Finding

In [resident.s](../examples/atari/q/resident.s), current lines 411–438, the RAW-only command dispatch compares SEEK and TELL, then falls through to the FINISH/release path for **any other opcode with AUX1=AUX2=0 and valid empty Q: suffix**. CONTROL ABANDON takes an intentional branch to the same path, which is correct.

```asm
:   ldy $2a
    jne busy
    ldy $2b
    jne invalid
    cmp #Q_SEEK
    beq seek
    cmp #Q_TELL
    beq tell
release:
    jsr prefix
    cmp #155
    jne invalid
    ldx #0
    stx cursor
    lda #Q_FINISH
    jsr request
```

Consequently an otherwise valid SAVE (78), SAVE_ALL (79), RELOAD (80) or another incompatible command using zero AUX bytes can silently send T87 and return successful FINISH instead of rejecting the request. This creates false success especially dangerous for SAVE: the pin is dropped and ordinary state restored although nothing was saved. The worker's incompatible-operation guard cannot catch it because the handler sends FINISH, not the requested opcode.

The existing `--raw` ROM test checks `for op in (64,71,74,75,78,80,81): xio(op,1,error=144)`. That exercises nonzero AUX1, **not** the normal zero-AUX form of SAVE, SAVE_ALL or RELOAD. This defect was identified by source review, not independently executed by ChatGPT.

## Required correction

First reproduce the failure against the committed v1.13 XEX/ROM harness, including a real zero-AUX SAVE. Then add an explicit FINISH comparison before falling into release. Suggested minimal fix:

```asm
    cmp #Q_SEEK
    beq seek
    cmp #Q_TELL
    beq tell
    cmp #Q_FINISH
    jne busy
release:
```

Confirm A still holds the intended opcode here; AUX checks use Y. Use existing 144 BUSY/boundary rules for incompatible operations and unchanged invalid-argument semantics. Preserve intentional CONTROL 2,0 ABANDON branch; FINISH with zero AUX and valid suffix remains the only normal release opcode. No firmware or wire capability changes should be needed. If testing reveals another closely related fall-through or state defect, report it rather than silently expanding scope. Do not refactor the handler or start optimization.

## Regression gates

1. In `--raw`, pin a multi-page raw value, prepare a nonfinal window, consume some bytes, capture TELL/offset, flags, unread count, ordinary parked state and SQL execution outcome. Issue XIO 78, 79 and 80 with AUX1=AUX2=0 and "Q:"; each must give 144. Verify no T87 or other mutation/SQL request was emitted (local rejection; existing diagnostic behavior excepted), pin remains active and the next GET returns the correct next byte. Test other incompatible zero-AUX dispatch entries including CONFIG/NAV/EDIT variants and unsupported/reserved opcodes as applicable; retain existing nonzero-AUX coverage and invalid suffix/argument cases. Test both Q: and Q1:.
2. Verify false SAVE success cannot occur on a writable fixture with an actual dirty edit. Before RAW, edit a persistable field; pin the effective dirty value (or another field), issue zero-AUX SAVE and SAVE_ALL, assert 144, dirty state and original DB unchanged via independent connection. Then FINISH, verify ordinary parked position and dirty metadata, deliberately reselect if necessary, perform legitimate SAVE and verify persistence. Use isolated disposable data only.
3. Ensure proper zero-AUX FINISH and CONTROL 2,0 still work, including the two-layer ABANDON (temporary META/TELL first, RAW second). Check SEEK/TELL, READCHUNK, raw EOF, ordinary restoration and follow-on RELOAD/SAVE, plus permitted NOTE and STATUS. Verify temporary response blocking, other IOCB independence and no accidental change of raw cursor, original SQL provenance, pending bindings, dirty flags or ordinary reselect authority.
4. Re-run final `--raw` on Rev C/XL CIO ROM path, affected existing `--writes`, `--edits`, `--saves`, `--reload`, `--bind` and normal/legacy compatibility smoke tests as applicable, using matching already-built M5b service. Run a small reproducible real stock BASIC Altirra proof (TRAP catches 144 and stream remains readable), if feasible in both BASICs; state exactly what was run. No service changes expected; if unchanged don't imply a new firmware compile or CTest run, distinguish inherited M5b 62/62 enabled, 61/61 disabled and 8928 assertions from fresh corrective tests. Note local UDP retries if any.

## Deliverables and boundaries

- Minimal resident patch and focused ROM regressions, perhaps a short existing demo/recovery example update. Rebuild QHANDLER.XEX twice and verify byte parity, refresh checked-in XEX and index, verify local corrected ATR layout/contents. Preserve wire 2.0/T19 and current H capability bits. Recommend patch-level handler version increment (e.g. 1.13.1) and appropriate loader identification if needed under existing version/signature convention; document actual version and compatibility, do not change service capability negotiation merely for this handler fix.
- Report code/data/effective resident size, per-IOCB storage, FRE(0), and any additional stack/SIO behavior. M5b baseline linked 6314, effective 6548, 64 bytes/slot, one shared 256-byte frame, FRE(0)=25861. Tiny patch should not increase resident allocation page count unless evidence shows otherwise. Optimization is future work, not in scope.
- Update development log, profile/guides and XEX index as relevant. Next numbered Codex handoff with exact reproducer, original failure vs corrected results, test commands, artifacts, limitations and current worktree revisions. No live hardware/session change, broad tests/capacity redesign, firmware modification unless independently justified, streamed writes or typed rows. Stop after correction for review; **M5c remains unauthorized** until accepted.

Physical SIO/BREAK, ESP32, 16 KiB, real allocation/disk/spool faults and power-loss still unverified; keep earlier evidence and limitations intact.
