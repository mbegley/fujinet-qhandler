; ca65. Load at $4000 after QHANDLER. IOCB 1 must be free.
.export start
CIOV = $e456
IC = $350
.macro request op, ptr, bytes, a1, a2, expected
    lda #op
    sta IC+2
    lda #<ptr
    sta IC+4
    lda #>ptr
    sta IC+5
    lda #bytes
    sta IC+8
    lda #0
    sta IC+9
    .if (op = 3) .or (op >= 64)
    lda #a1
    sta IC+10
    lda #a2
    sta IC+11
    .endif
    ldx #16
    jsr CIOV
    cpy #expected
    beq :+
    jmp failed
:
.endmacro

start:
    request 3, device, 8, 12, 11, 1
    request 11, sql, sqlEnd-sql, 0, 0, 1
    ; Eleven bytes requested, ten delivered before sequential EOF.
    request 7, buffer, 11, 0, 0, 136
    ldx #10
    jsr verify
    request 12, device, 0, 0, 0, 1
    request 3, device, 8, 12, 2, 1
    request 11, sql, sqlEnd-sql, 0, 0, 1
    request 85, target, 5, 1, 4, 1
    request 86, path, 3, 3, 0, 1
    request 11, replacement, 3, 0, 0, 1
    request 87, path, 3, 0, 0, 1
    request 81, path, 3, 1, 0, 1
    request 7, buffer, 3, 0, 0, 1
    ldx #3
    jsr verify
    request 87, path, 3, 0, 0, 1
    request 12, device, 0, 0, 0, 1
    lda #<passed
    ldy #>passed
    jmp report
verify:
    cpx IC+8
    bne mismatch
    lda IC+9
    bne mismatch
    cpx #3
    beq raw
typed:
    dex
    lda buffer,x
    cmp golden,x
    bne mismatch
    cpx #0
    bne typed
    rts
raw:
    dex
    lda buffer,x
    cmp replacement,x
    bne mismatch
    cpx #0
    bne raw
    rts
mismatch:
    pla
    pla
failed:
    lda #<bad
    ldy #>bad
report:
    sta $344
    sty $345
    lda #9
    sta $342
    lda #32
    sta $348
    lda #0
    sta $349
    tax
    jmp CIOV
device: .byte "Q:books",155
path: .byte "Q:",155
target: .byte "Q:#1",155
sql: .byte "SELECT X'009BFF'",155
sqlEnd:
golden: .byte 1,0,4,3,0,0,0,0,155,255
replacement: .byte 255,155,0
passed: .byte "BLOCK OK 136/10 RAW 3",155
bad: .byte "BLOCK ERROR",155
buffer: .res 11,0
