.export _siov, _put, _input
.import _line
_siov = $e459
CIOV = $e456
ICCOM = $342
ICBAL = $344
ICBLL = $348
; IOCB 0 is the normal Atari editor. Input includes the final ATASCII EOL.
_put:
    pha
    ldx #0
    stx ICBLL
    stx ICBLL+1
    lda #11
    sta ICCOM
    pla
    jmp CIOV
_input:
    ldx #0
    lda #5
    sta ICCOM
    lda #<_line
    sta ICBAL
    lda #>_line
    sta ICBAL+1
    lda #125
    sta ICBLL
    stx ICBLL+1
    jsr CIOV
    tya
    bmi bad
    lda ICBLL
    beq bad
    tax
    dex
    lda #0
    sta _line,x
    lda #1
    rts
bad:
    lda #0
    sta _line
    rts

.export _keyboard, _readkey
.segment "RODATA"
kbd: .asciiz "K:"
.segment "CODE"
_keyboard:
    ldx #$10
    lda #3
    sta ICCOM,x
    lda #<kbd
    sta ICBAL,x
    lda #>kbd
    sta ICBAL+1,x
    lda #4
    sta $34a,x
    lda #0
    sta $34b,x
    jmp CIOV
_readkey:
    ldx #$10
    lda #7
    sta ICCOM,x
    lda #0
    sta ICBLL,x
    sta ICBLL+1,x
    jmp CIOV
