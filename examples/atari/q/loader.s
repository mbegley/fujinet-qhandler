.include "reloc.inc"
.macpack longbranch
MEMLO = $2e7
MEMTOP = $2e5
HATABS = $31a
; DOS 2.5 AUTORUN only. Stage in free RAM below the BASIC cartridge.
    lda MEMTOP+1
    cmp #>(last+255)
    jcc fail
    lda $0d
    jeq fail
    lda MEMLO+1
    cmp #7
    jcc fail
    ldx MEMLO
    beq :+
    clc
    adc #1
:   sta destination+2
    sta enter+2
    clc
    adc #PAGES
    cmp #$60
    jcs fail
    ldx #0
    ldy #$ff
scan:
    lda HATABS,x
    cmp #'Q'
    jeq check
    cmp #0
    bne :+
    cpy #$ff
    bne :+
    cpx #33
    bcs :+
    txa
    tay
:   inx
    inx
    inx
    cpx #36
    bcc scan
    tya
    jmi fail
    sta index
    lda enter+2
    sec
    sbc #$40
    sta relocate+1
loop:
    jsr next
    sta adjust+1
    sta update+1
    jsr next
    cmp #0
    beq copy
    sta adjust+2
    sta update+2
adjust:
    lda $ffff
    clc
relocate:
    adc #0
update:
    sta $ffff
    jmp loop
next:
    lda fixups
    inc next+1
    bne :+
    inc next+2
:   rts
copy:
    ldy #PAGES
    ldx #0
source:
    lda payload,x
destination:
    sta $ff00,x
    inx
    bne source
    inc source+2
    inc destination+2
    dey
    bne source
    ldx index
enter:
    jsr $ff15
    rts
check:
    lda HATABS+1,x
    bne fail
    lda HATABS+2,x
    cmp #7
    bcc fail
    cmp #$60
    bcs fail
    cmp $0d
    bne fail
    sta signature+2
    ldx #20
signature:
    lda $ff00,x
    cmp payload,x
    bne fail
    dex
    cpx #14
    bne signature
    ldy #1
    rts
fail:
    ldy #144
    rts
index: .byte 0
payload:
.include "payload.inc"
last:
