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
    cpy #1
    beq installed
    ldx #offline-messages
    cpy #146
    jne report
    ; Copy only an exact refusal envelope into transient editor storage.
    lda enter+2
    clc
    adc #>REPLY
    sta loadReply+2
    ldy #31
loadReply:
    lda $ff00+<REPLY,y
    sta scratch,y
    dey
    bpl loadReply
    ldx #15
:   lda scratch,x
    cmp refused,x
    bne unknown
    dex
    bpl :-
    ldx #15
:   lda scratch+16,x
    cmp #32
    bcc unknown
    cmp #127
    bcs unknown
    dex
    bpl :-
    ldx #reason-messages
    bne diagnosed
unknown:
    ldx #incompatible-messages
diagnosed:
    ldy #146
    bne report
installed:
    ldx #success-messages
    bne report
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
    ldx #present-messages
    bne report
fail:
    ldy #144
    ldx #unavailable-messages
; All messages stay in the transient loader. Preserve IOCB 0 and installer status.
report:
    sty result
    stx message
    ldx #15
:   lda $340,x
    sta saved,x
    dex
    bpl :-
    ldx #0
    jsr print
    ldx message
    jsr print
    ldx #15
:   lda saved,x
    sta $340,x
    dex
    bpl :-
    ldy result
    rts
print:
    txa
    clc
    adc #<messages
    sta $344
    lda #>messages
    adc #0
    sta $345
    lda #9
    sta $342
    lda #40
    sta $348
    ldx #0
    stx $349
    jmp $e456
saved: .res 16,0
result: .byte 0
message: .byte 0
messages: .byte "FUJI Q: HANDLER V1.18.0",155
success: .byte "Q: INSTALLED",155
present: .byte "Q: ALREADY INSTALLED",155
offline: .byte "ERROR: Q SERVICE UNAVAILABLE",155
incompatible: .byte "ERROR: INCOMPATIBLE SERVICE ON $79",155
unavailable: .byte "ERROR: CHECK DOS, MEMORY OR Q: SLOT",155
scratch: .res 16
reason: .res 16
    .byte 155
refused: .byte "QD",3,0
    .res 8,0
    .byte 1,32,0,1
index: .byte 0
payload:
.include "payload.inc"
last:
