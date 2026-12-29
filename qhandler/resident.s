.include "q.inc"
.macpack longbranch

.macro returnNegative
    .local proceed
    bpl proceed
    rts
  proceed:
.endmacro

HATABS = $31a
MEMLO = $2e7
DOSINI = $0c
DVSTAT = $2ea
DCB = $300
.export reply, install, warm, vectors, storage, endcode
vectors:
    .word open-1, close-1, get-1, put-1, status-1, special-1
    jmp warm
    .byte "FUJIQ",$24  ; installer signature, independent of wire version
install:
    stx slot
    lda DOSINI
    sta chain+1
    lda DOSINI+1
    sta chain+2
    jsr probe
    bmi done
    lda #<warm
    sta DOSINI
    lda #>warm
    sta DOSINI+1
register:
    ldx slot
    lda #<vectors
    sta HATABS+1,x
    lda #>vectors
    sta HATABS+2,x
    lda #'Q'
    sta HATABS,x
    lda #0
    sta MEMLO
    lda #>(endcode+255)
    sta MEMLO+1
    ldy #1
done:
    rts
warm:
chain:
    jsr $ffff
    lda #0
    sta ready
    sta owner
    ldx #127
:   sta parked,x
    dex
    bpl :-
    lda MEMLO+1
    cmp #>(endcode+255)
    bcc checkbase
    bne done
    lda MEMLO
    bne done
    beq scan
checkbase:
    cmp #>vectors
    bcc scan
    bne done
    lda MEMLO
    bne done
scan:
    ldx #0
    ldy #$ff
:   lda HATABS,x
    cmp #'Q'
    beq existing
    cmp #0
    bne :+
    cpy #$ff
    bne :+
    txa
    tay
:   inx
    inx
    inx
    cpx #33
    bcc :--
    tya
    bmi done
    sta slot
    jmp register
existing:
    lda HATABS+1,x
    bne done
    lda HATABS+2,x
    cmp #>vectors
    bne done
    stx slot
    jmp register

; A zero owner denotes a free channel. CIO gives X as an IOCB offset.
open:
    jsr tryopen
    ldx $2e
    tya
    sta parked+15,x
    bpl :+
    ; Rev C can leave a failed OPEN assigned to the IOCB.
    ldx $2e
    lda #$ff
    sta $20
    sta $340,x
    lda #< (notopen-1)
    sta $26
    sta $346,x
    lda #> (notopen-1)
    sta $27
    sta $347,x
    tya
:   rts
notopen:
    ldy #133
    rts
; Altirra BASIC can supply an EOL-terminated path with ICBLL/H both zero.
; Keep the caller's length intact and cap the scan at Q1: + 16 bytes + EOL.
pathlimit:
    lda $29
    bne maximum
    lda $28
    beq maximum
    cmp #20
    bcc limited
maximum:
    lda #20
limited:
    sta limit
    rts

; Nearby error exits keep conditional branches in range without changing
; registers or pushing another return address.
invalidName:
    jmp invalid
tryopen:
    lda $2a
    cmp #12
    bne invalidName
    lda $2b
    and #$c0
    jne unsupported
    jsr pathlimit
    cmp #3
    bcc invalidName
    ldy #0
    lda ($24),y
    cmp #'Q'
    bne invalidName
    iny
    lda ($24),y
    cmp #'1'
    bne :+
    iny
    lda ($24),y
:   cmp #':'
    jne unit
    iny
    ldx #0
name:
    cpy limit
    bcs invalidName
    lda ($24),y
    cmp #155
    beq named
    cpx #16
    bcs invalidName
    sta dbname,x
    inx
    iny
    bne name
named:
    cpx #0
    jeq missing
    stx namelen
    lda ready
    bne :+
    jsr start
    jmi done
:   jsr select
    lda owner
    jne busy
    lda $2b
    sta mode
    lda #1
    sta valid
    inc identity+12
    bne :+
    inc identity+13
    jeq lost
:   lda #0
    jsr storeTransfer
    sta parked+11,x
    sta parked+13,x
    sta parked+14,x
    sta parked+12,x
    sta identity+16
    sta identity+17
    sta record
    sta record+1
    sta record+2
    jsr storeStaged
    sta poison
    sta flags
    sta left
    sta left+1
    sta buffered
    sta cursor
    jsr storeStreamOffset
    sta streamop
    sta frame+33       ; diagnostic OPEN marker
    lda mode
    ora #Q_OPEN_DISCOVERY
    sta frame+32
    ldx namelen
:   lda dbname-1,x
    sta frame+33,x
    dex
    bne :-
    ldx namelen
    inx
    inx
    lda #Q_OPEN_CANCEL
    jsr request
    bmi return
    lda reply+33
    sta mode
    lda dbname
    cmp #'@'
    bne :+
    lda dbname+1
    and #$df
    cmp #'C'
    beq :+
    ldx active
    lda #$80
    sta parked+12,x
:   lda $2e
    ora #1
    sta owner
    lda #16
    sta flags
ok:
    ldy #1
return:
    rts
; Altirra BASIC reuses the last transfer count for OPEN and XIO.
; CLOSE and STATUS have no IOCB buffer payload.
clearLength:
    ldx $2e
    lda #0
    sta $28
    sta $29
    sta $348,x
    sta $349,x
    rts
close:
    jsr clearLength
    jsr select
    lda owner
    jeq ok
    lda $2e
    ora #1
    cmp owner
    bne ok
    lda #0
    sta owner
    sta buffered
    jsr storeStaged
    lda valid
    beq lostSlot
    jsr loadOutcome
    bpl :+
    jsr cancelPending
    cpy #128
    beq return
    lda #0
    sta $2a
    sta $2b
    jsr waitStart
    ldx active
    lda valid
    beq return
    lda parked+11,x
    bmi return
:   ldx #0
    lda #Q_CLOSE
    jmp request
special:
    jsr select
    lda $2e
    ora #1
    cmp owner
    jne notopen
    jsr dispatch
    lda $22
    cmp #Q_META
    beq :+
    cmp #Q_NOTE
    beq :+
    cmp #Q_WAIT
    beq :+
    cmp #Q_GUARD
    beq :+
    .assert Q_SAVE_ALL = Q_SAVE+1 .and Q_RELOAD = Q_SAVE+2, error, "save range"
    cmp #Q_SAVE
    bcc latchSpecial
    cmp #Q_RELOAD+1
    bcc :+
latchSpecial:
    ldx active
    tya
    sta parked+14,x
:   lda #12
    sta $2a
    lda mode
    sta $2b
    tya
    rts
lostSlot:
    jmp lost

; An uncertain mutation has no safe wire session for inspection.
; Serve only outcome 4 or unknown success from the invalid slot.
localOutcome:
    jsr loadOutcome
    cmp #4
    bne lostSlot
    lda $22
    cmp #Q_META
    bne lostSlot
    lda $2a
    cmp #4
    bne lostSlot
    lda parked+13,x
    beq localPath
localBusy:
    jmp busy
localPath:
    jsr emptyPath
    jne invalid
    lda $2b
    cmp #7
    beq :+
    cmp #1
    beq localProperty
unsupportedLocal:
    jmp unsupported
localProperty:
    lda #3
    bne :++
:   lda #5
:   sta parked+13,x
    jmp ok
localBytes: .byte 155,'N',92,155,'4'
localRead:
    ldy parked+13,x
    beq lostSlot
    dec parked+13,x
    cpy #4
    bne :+
    lda #0
    sta parked+13,x
:
    lda localBytes-1,y
    ldy #1
    rts
dispatch:
    lda valid
    beq localOutcome
    lda $22
    ldx active
    cmp #Q_WAIT
    jeq waitCommand
    cmp #Q_CONTROL
    bne :+
    ldy $2a
    cpy #1
    jeq cancelCommand
:
    ldy parked+11,x
    bmi localBusy
    ldy parked+12,x
    bpl :+
    cmp #Q_META
    beq :+
    cmp #Q_CONTROL
    bne unsupportedLocal
:   cmp #Q_NOTE
    jeq note
    ldy streamop
    cpy #Q_RAW
    jeq rawCommand
    cmp #Q_CONTROL
    jeq controlcmd
    ldx active
    ldy parked,x
    cpy #26
    beq writeCommand
    cpy #0
    bne specialBusy
    cmp #Q_POINT
    jeq point
    cmp #Q_NAV
    jeq navigate
    bcc invalidSpecial
    cmp #Q_FINISH+1
    bcs invalidSpecial
    .assert Q_FIELD = Q_NAV+1, error, "field must follow navigation"
    cmp #Q_SELECT_LIST+1
    bcs dispatchMeta
selectCommand:
    jmp selection
dispatchMeta:
    cmp #Q_CONFIG+1
    bcs dispatchGuard
inspectCommand:
    jmp inspect
dispatchGuard:
    cmp #Q_GUARD
    jeq checkclose
    cmp #Q_BIND
    jeq bind
    bcc unsupportedSpecial
    cmp #Q_RELOAD+1
    bcc selectCommand
    cmp #Q_RAW
    beq inspectCommand
    cmp #Q_STREAMWRITE
    beq selectCommand
unsupportedSpecial:
    jmp unsupported
invalidSpecial:
    jmp invalid
specialBusy:
    jmp busy

; State 26 shares the length counter with binary BIND. Only CONTROL 2,
; NOTE, WRITECHUNK and FINISH are allowed through SPECIAL.
writeCommand:
    ldy poison
    bne specialBusy
    ldy parked+1,x
    bne specialBusy
    ldy parked+2,x
    bne specialBusy
    cmp #Q_WRITECHUNK
    beq writeWindow
    cmp #Q_FINISH
    bne specialBusy
    lda $2a
    ora $2b
    bne invalidSpecial
    jsr emptyPath
    bne invalidSpecial
    jsr finishRequest
    jmi failed
    lda #0
    jsr storeStaged
    jmp editReply
writeWindow:
    jsr emptyPath
    bne invalidSpecial
    jsr copyAux
    ora $2a
    beq invalidSpecial
    jsr clearCursor
    ldx #2
    lda #Q_WRITECHUNK
    jsr request
    returnNegative
    ldx active
    lda $2a
    sta parked+1,x
    lda $2b
    sta parked+2,x
    jmp ok
writeStarted:
    ldx active
    lda #26
    sta parked,x
    lda #0
    sta parked+1,x
    sta parked+2,x
    lda reply+20
    sta staged
    lda reply+21
    sta staged+1
    jmp ok

; Preserve the original publication separately so META can still use park.
; Bias X so parked+1,x addresses rawPark,x for the ten-byte save.
rawBias = 127
rawIndex:
    lda active
    clc
    adc #rawBias
    tax
    rts
rawStart:
    jsr rawIndex
    jsr saveWindow
    jsr setStream
    lda #Q_RAW
    sta streamop
    lda #0
    sta reply+34
    sta reply+35
    jmp rawPosition

rawBusy:
    jmp busy
rawCommand:
    cmp #Q_META
    jeq inspect
    cmp #Q_READCHUNK
    jeq chunk
    cmp #Q_CONTROL
    bne :+
    lda $2a
    cmp #2
    bne rawBusy
    lda $2b
    bne invalidRaw
    beq release
:   ldy $2a
    bne rawBusy
    ldy $2b
    bne invalidRaw
    cmp #Q_SEEK
    beq seek
    cmp #Q_TELL
    beq tell
    cmp #Q_FINISH
    bne rawBusy
release:
    jsr emptyPath
    bne invalidRaw
    jsr finishRequest
    returnNegative
    jsr rawIndex
    jsr loadWindow
    jmp ok
invalidRaw:
    jmp invalid
tell:
    jsr emptyPath
    bne invalidRaw
    ldx #7
    jsr clearCursor
    jmp descriptor
seek:
    jsr prefix
    ldx #0
    stx cursor
:   cmp #'0'
    bcc invalidRaw
    cmp #':'
    bcs invalidRaw
    cpx #0
    bne :+
    cmp #'0'
    beq skipZero
:   cpx #10
    bcs invalidRaw
    sta frame+32,x
    inx
skipZero:
    jsr character
    cmp #155
    bne :--
    cpx #0
    bne :+
    lda #'0'
    sta frame+32
    inx
:   lda #Q_SEEK
    jsr request
    returnNegative
rawPosition:
    lda reply+26
    ora reply+27
    bne rawLost
    lda reply+24
    cmp #1
    lda reply+25
    sbc #16
    bcs rawLost
    jsr activeAndZero
    sta window,x
    sta page
    lda flags
    and #44
    sta flags
    sec
    lda reply+24
    sbc reply+34
    sta left
    lda reply+25
    sbc reply+35
    bcc rawLost
    sta left+1
    ora left
    bne :+
    jsr markBoundary
:   lda reply+34
    ldx reply+35
divide:
    cpx #0
    bne subtract
    cmp #Q_PAGE
    bcc remainder
subtract:
    inc page
    sec
    sbc #Q_PAGE
    bcs divide
    dex
    jmp divide
remainder:
    sta skip
    sec
    lda reply+34
    sbc skip
    sta offset
    lda reply+35
    sbc #0
    sta offset+1
    jmp ok

rawLost:
    jmp lost
chunk:
    jsr emptyPath
    bne invalidArgs
    lda $2a
    ora $2b
    beq invalidArgs
    ldx active
    lda window,x
    beq :+
    lda unread,x
    ora unread+1,x
    bne argsBusy
:   lda #1
    sta window,x
    sec
    lda $2a
    sbc left
    lda $2b
    sbc left+1
    bcc partial
    lda left
    sta unread,x
    lda left+1
    sta unread+1,x
    lda flags
    ora #1
    sta flags
    jmp ok
partial:
    lda $2a
    sta unread,x
    lda $2b
    sta unread+1,x
    jmp ok

argsBusy:
    jmp busy
invalidArgs:
    jmp invalid
pendingInput:
    lda buffered
    ora staged
    ora staged+1
    ora poison
    rts
emptyPath:
    jsr prefix
    cmp #155
    rts
checkclose:
    lda $2a
    cmp #1
    bne invalidArgs
    lda $2b
    bne invalidArgs
    jsr pendingInput
    bne argsBusy
    jsr emptyPath
    bne invalidArgs
    ldx #0
    stx cursor
    lda #Q_GUARD
    jsr request
    jsr activeAndZero
    sta parked+14,x
    tya
    rts
; Parked 20 is text, 21..24 length header, 25 binary payload.
bind:
    lda $2a
    beq badslot
    cmp #17
    bcs badslot
    lda $2b
    cmp #5
    bcs invalidArgs
    jmp bindpath
badslot:
    jmp range
clearbinds:
    lda $2b
    bne invalidArgs
    lda parked,x
    bne argsBusy
bindpath:
    jsr pendingInput
    bne argsBusy
    sta cursor
    jsr emptyPath
    bne invalidArgs
    lda $22
    cmp #Q_BIND
    beq :+
    ldx #0
    lda #Q_CLEAR_BINDS
    jmp request
:   lda $2a
    jsr storeAux
    ldx #2
    lda #Q_BIND
    jsr request
    returnNegative
    lda $2b
    beq bindOK
    cmp #4
    lda #20
    adc #0
    jsr storeTransfer
bindOK:
    jmp ok
controlcmd:
    lda $2a
    cmp #4
    beq clearbinds
    cmp #2
    jne unsupported
    lda $2b
    beq controlPath
invalidControl:
    jmp invalid
controlPath:
    jsr emptyPath
    bne invalidControl
    lda #0
    jsr storeStaged
    sta buffered
    sta cursor
    tax
    lda #Q_ABANDON
    jsr request
    returnNegative
    lda #0
    sta poison
    jsr loadTransfer
    bpl :+
    jsr restoreRow
:   ldx active
    lda #0
    sta parked,x
    jmp ok

; Real IOCB AUX3..5. Pack the low 15 bits and high byte uniformly.
note:
    lda record+2
    bmi range
    ldx record+1
    cpx #128
    rol
    ldx $2e
    sta $34e,x
    lda record+1
    and #127
    sta $34d,x
    lda record
    sta $34c,x
    jmp ok
point:
    ldx $2e
    lda $34c,x
    sta dest
    lda $34d,x
    bmi range
    sta dest+1
    lda $34e,x
    lsr
    sta dest+2
    bcc :+
    lda dest+1
    ora #128
    sta dest+1
:   jmp position
range:
    ldy #171
    rts

; Require the terminator inside the caller's count, capped at 255.
prefix:
    ldy #255
    lda $29
    bne :+
    lda $28
    beq :+
    tay
:   sty limit
    ldy #0
    jsr character
    cmp #'Q'
    bne malformed
    jsr character
    cmp #'1'
    bne :+
    jsr character
:   cmp #':'
    bne malformed
character:
    cpy limit
    bcs malformed
    lda ($24),y
    iny
    rts
malformed:
    ; Zero cannot be a digit or EOL.
    lda #0
    rts

invalidNav:
    jmp invalid
navigate:
    lda $2b
    bne invalidNav
    lda $2a
    beq invalidNav
    cmp #7
    bcs invalidNav
    jsr prefix
    ldx $2a
    cpx #Q_NAV_ABSOLUTE
    beq decimal
    cmp #155
    bne invalidNav
    jsr current
    lda $2a
    cmp #5
    beq navPosition
    cmp #4
    beq previous
    cmp #3
    beq next
    cmp #2
    beq last
    lda #1
    sta dest
    lda #0
    sta dest+1
    sta dest+2
    jmp position
last:
    ldx #2
:   lda count,x
    sta dest,x
    dex
    bpl :-
    jmp position
previous:
    lda dest
    bne :+
    lda dest+1
    bne borrow
    dec dest+2
borrow:
    dec dest+1
:   dec dest
    jmp position
next:
    inc dest
    bne navPosition
    inc dest+1
    bne navPosition
    inc dest+2
navPosition:
    jmp position

invalidDigit:
    jmp invalid
decimal:
    ldx #0
    stx dest
    stx dest+1
    stx dest+2
digit:
    cmp #'0'
    bcc invalidDigit
    cmp #'9'+1
    bcs invalidDigit
    sec
    sbc #'0'
    sta value
    ; 10*n = 2*(4*n+n), with overflow checked at every step.
    ldx #2
:   lda dest,x
    sta temp,x
    dex
    bpl :-
    jsr twice
    bcs rangeError
    jsr twice
    bcs rangeError
    ldx #0
:   lda dest,x
    adc temp,x
    sta dest,x
    inx
    txa
    eor #3
    bne :-
    bcs rangeError
    jsr twice
    bcs rangeError
    lda dest
    adc value
    sta dest
    bcc :+
    inc dest+1
    bne :+
    inc dest+2
    beq rangeError
:   jsr character
    cmp #155
    bne digit
    jmp position
twice:
    asl dest
    rol dest+1
    rol dest+2
    rts
rangeError:
    jmp range
current:
    ldx #2
:   lda record,x
    sta dest,x
    dex
    bpl :-
    rts

; All movement, including lazy sequential delivery, is absolute on the wire.
position:
    jsr pendingInput
    beq positionTarget
positionBusy:
    jmp busy
positionTarget:
    lda dest
    ora dest+1
    ora dest+2
    beq rangeError
    jsr clearCursor
    sta frame+35
    ldx #2
:   lda dest,x
    sta frame+32,x
    dex
    bpl :-
    ldx #4
    lda #Q_POSITION
    jsr request
    returnNegative
    ldx #2
verify:
    lda reply+36,x
    cmp dest,x
    beq positionMatched
positionLost:
    jmp lost
positionMatched:
    dex
    bpl verify
    lda reply+39
    bne positionLost
    jsr publish
    lda $22
    cmp #Q_NAV
    beq authorize
    cmp #Q_POINT
    bne :+
authorize:
    jsr activeAndZero
    sta parked+13,x
:   ldy #1
    tya
    rts
; META/CONFIG share a 7-byte cursor descriptor. Compact leading zeroes
; so even a 255-byte path fits in a single T without selector staging.
inspect:
    jsr pendingInput
    bne positionBusy
    sta cursor
    jsr prefix
    ldx #7
    pha
    lda $22
    cmp #Q_META
    bne noHint
    lda $2a
    cmp #Q_DIAGNOSTIC
    beq requestHint
    cmp #Q_FAILED_OPEN
    bne noHint
    pla
    pha
    and #7
    asl
    asl
    asl
    asl
    tax
    lda parked+15,x
    jmp hint
requestHint:
    ldx active
    lda parked+14,x
hint:
    sta frame+39
    ldx #8
noHint:
    pla
suffix:
    cmp #155
    beq descriptor
    cmp #0
    beq invalidSuffix
    cpx #Q_PAGE
    bcs invalidSuffix
    sta frame+32,x
    inx
    cmp #'='
    bne morepath
    jsr character
    cmp #'0'
    bne suffix
zeros:
    jsr character
    cmp #'0'
    beq zeros
    cmp #'1'
    bcc keepzero
    cmp #':'
    bcc suffix
keepzero:
    pha
    lda #'0'
    cpx #Q_PAGE
    bcs badzero
    sta frame+32,x
    inx
    pla
    jmp suffix
badzero:
    pla
invalidSuffix:
    jmp invalid
morepath:
    jsr character
    jmp suffix
descriptor:
    jsr copyAux
    lda record
    sta frame+34
    lda record+1
    sta frame+35
    clc
    lda offset
    adc skip
    sta frame+36
    lda offset+1
    adc #0
    sta frame+37
    lda flags
    and #$c2
    sta frame+38
    lda $22
    cmp #Q_RAW
    bne :+
    cpx #7
    bne invalidSuffix
:   cmp #Q_TELL
    bne :+
    lda #3
    sta frame+32
    lda #17
    sta frame+33
    lda #Q_META
:   jsr request
    returnNegative
    lda $22
    cmp #Q_RAW
    jeq rawStart
    cmp #Q_TELL
    beq parkResponse
    cmp #Q_META
    beq parkResponse
    lda $2a
    cmp #1
    beq parkResponse
    lda mode
    eor reply+33
    and #41
    ldx reply+33
    stx mode
    cmp #0
    beq configOK
    lda flags
    and #6
    cmp #4
    jeq selectedrow
configOK:
    jmp ok

parkResponse:
    jmp park

; Per IOCB parked state: 0 ordinary, 1..3 list, 4..19 values, $80 temporary.
selection:
    jsr pendingInput
    jne busy
    lda $22
    cmp #Q_STREAMWRITE
    beq requireSelection
    cmp #Q_FIELD
    beq arguments
    cmp #Q_EDIT
    beq arguments
    lda $2b
    bne invalidList
arguments:
    lda $22
    cmp #Q_SELECT_LIST
    bne :+
    lda $2a
    cmp #3
    beq requireSelection
    bne needrow
:   cmp #Q_EDIT
    bcc needrow
    cmp #Q_SAVE_ALL
    bcs path
    cmp #Q_REVERT
    bne requireSelection
    lda $2a
    cmp #3
    beq path
requireSelection:
    ldx active
    lda parked+13,x
    beq selectable
selectionRange:
    jmp range
selectable:
needrow:
    lda record
    ora record+1
    ora record+2
    beq selectionRange
path:
    jsr prefix
    ldx $22
    cpx #Q_STREAMWRITE
    beq inline
    cpx #Q_SAVE
    bcc :+
    cmp #155
    bne invalidList
    lda $2a
    bne invalidList
    cpx #Q_RELOAD
    bne empty
    ldx #0
    lda #Q_RELOAD
    jmp mutation
:   cpx #Q_SELECT_LIST
    bne inline
    cmp #155
    bne invalidList
    lda $2a
    cmp #4
    bcs invalidList
    tax
    beq invalidList
    jsr storeTransfer
    jmp ok
invalidList:
    jmp invalid
inline:
    ; Validate the entire path before starting a possible second frame.
    sty startchar
scanlist:
    cmp #155
    beq scanned
    cmp #32
    bcc invalidList
    cmp #127
    bcs invalidList
    jsr character
    jmp scanlist
scanned:
    cpy startchar
    beq empty
    lda $22
    cmp #Q_FIELD
    beq invalidList
    ldy startchar
    dey
    ldx active
    lda #1
    sta parked,x
    jsr clearCursor
copylist:
    lda ($24),y
    cmp #155
    beq empty
    iny
    ldx buffered
    sta frame+32,x
    inx
    stx buffered
    cpx #Q_PAGE
    bcc copylist
    sty startchar
    jsr flush
    bmi listFailed
    ldy startchar
    jmp copylist
empty:
    lda $22
    sta selector
    lda $2a
    sta argument
    lda $2b
    sta argument+1
    jmp commitlist

endlist:
    cmp #3
    bne :+
    lda #Q_EDITFIELDS
    sta selector
    lda #0
    sta argument
    sta argument+1
    beq commitlist
:
    sec
    sbc #1
    sta argument
    lda #0
    sta argument+1
    lda #Q_FIELDS
    sta selector
commitlist:
    ldx buffered
    beq :+
    jsr flush
    bpl listFlushed
listFailed:
    jmp failed
listFlushed:
:   lda #0
    jsr storeStaged
    sta cursor
    jsr storeTransfer
    ldx #2
:   lda record,x
    sta frame+32,x
    dex
    bpl :-
    lda #0
    sta frame+35
    lda selector
    cmp #Q_REVERT
    bcc :+
    lda flags
    and #$82
    beq :+
    ldx active
    lda parked+13,x
    beq :+
    lda #0
    sta frame+32
    sta frame+33
    sta frame+34
:   lda selector
    cmp #Q_STREAMWRITE
    beq :+
    cmp #Q_SAVE
    bcc :+
    ldx #4
    jmp mutation
:   lda argument
    sta frame+36
    lda argument+1
    sta frame+37
    ldx #6
    lda selector
    jsr request
    bpl :++
    lda selector
    cmp #Q_EDIT
    bcc :+
    lda $22
    cmp #Q_EDIT
    bcc listFailed
:   tya
    rts
:
    lda selector
    cmp #Q_STREAMWRITE
    jeq writeStarted
    cmp #Q_EDIT
    jcs editReply
    cmp #Q_FIELD
    beq park
    lda argument
    bne selectedrow
park:
    ldx active
    lda #$80
    sta parked,x
    jsr saveWindow
selectedrow:
    jsr publish
    jmp ok

restoreRow:
    jsr activeAndZero
    sta parked,x
    sta cursor
loadWindow:
    lda parked+10,x
    sta streamop
    ldy #0
:   lda parked+1,x
    sta flags,y
    inx
    iny
    cpy #9
    bcc :-
    rts
saveWindow:
    lda streamop
    sta parked+10,x
    ldy #0
:   lda flags,y
    sta parked+1,x
    inx
    iny
    cpy #9
    bcc :-
    rts
unit:
    ldy #130
    rts
missing:
    ldy #170
    rts
busy:
    ldy #144
    rts
invalid:
    ldy #132
    rts
unsupported:
    ldy #146
    rts

; Direct BASIC PRINT can bypass CIOV and leave ICIDNO pointing elsewhere.
put:
    cmp #155
    beq putByte
    jsr putByte
latchByte:
    pha
    ldx active
    tya
    sta parked+14,x
    pla
    rts
putByte:
    sta saved
    txa
    jsr choose
    ldx active
    lda parked+12,x
    bmi unsupported
    lda valid
    jeq lost
    jsr loadOutcome
    bmi busy
    lda parked,x
    bmi busy
    lda streamop
    cmp #Q_RAW
    beq busy
    lda poison
    bne busy
    lda parked,x
    cmp #21
    jcs binary
    lda saved
    cmp #155
    jeq submit
    cmp #32
    bcs printable
badCharacter:
    jmp bad
printable:
    cmp #127
    bcs badCharacter
    clc
    lda staged
    adc buffered
    lda staged+1
    adc #0
    ldy parked,x
    cpy #4
    bcc :+
    cmp #65
    bcs bad
    bcc :++
:   cmp #16
    bcs bad
:
    jsr bufferByte
    cpx #Q_PAGE
    bcc written
    jsr flush
    bmi failed
written:
    lda saved
    ldy #1
    rts
bufferByte:
    jsr clearCursor
    ldx buffered
    lda saved
    sta frame+32,x
    inx
    stx buffered
    rts
flush:
    ldy active
    lda parked,y
    beq sqlpart
    cmp #26
    bne :+
    lda #Q_STREAM_PART
    bne sendPart
:
    cmp #20
    bcc :+
    lda #Q_BIND_PART
    bne sendPart
:   cmp #4
    bcc listpart
    lda #Q_VALUE_PART
    bne sendPart
listpart:
    lda #Q_SELECT_LIST
    bne sendPart
sqlpart:
    lda #Q_APPEND
sendPart:
    jsr request
    bmi failed
    clc
    lda staged
    adc buffered
    sta staged
    bcc :+
    inc staged+1
:   lda #0
    sta buffered
    ldy #1
    rts
bad:
    ldy #144
failed:
    lda #1
    sta poison
    tya
    rts
binary:
    cmp #26
    bne :+
    lda parked+1,x
    ora parked+2,x
    jeq bad
    bne payload
:   cmp #25
    beq payload
    inc parked,x
    cmp #21
    bne :+
    lda saved
    sta parked+1,x
    jmp moreBinary
:   cmp #22
    bne upper
    lda saved
    sta parked+2,x
    cmp #16
    bcc moreBinary
    jne bad
    lda parked+1,x
    jne bad
    jmp moreBinary
upper:
    ldy saved
    jne bad
    cmp #24
    bne moreBinary
    beq checkEnd
payload:
    lda parked+1,x
    bne :+
    dec parked+2,x
:   dec parked+1,x
checkEnd:
    lda parked+1,x
    ora parked+2,x
    beq lastBinary
moreBinary:
    jsr bufferByte
    cpx #Q_PAGE
    bcc valueWritten
    jmp flushBlock
lastBinary:
    jsr bufferByte
    jmp checkBlock
submit:
    jsr loadTransfer
    jeq execute
    cmp #20
    bcs checkBlock
    cmp #4
    jcc endlist
    bne sendValue
checkBlock:
    ; Do not publish when this CIO block extends beyond the final byte.
    lda $22
    cmp #11
    bne sendValue
    lda $29
    beq shortBlock
badBlock:
    jmp bad
shortBlock:
    lda $28
    cmp #2
    bcs badBlock
sendValue:
    jsr loadTransfer
    cmp #26
    bne :+
    ldx buffered
flushBlock:
    jsr flush
    bpl valueWritten
valueFailed:
    jmp failed
valueWritten:
    jmp written
:   cmp #20
    lda #Q_VALUE
    bcc :+
    lda #Q_BIND_FINAL
:   ldx buffered
    jsr submitRequest
    cpy #1
    bne valueFailed
    jsr editReply
    jmp written
editReply:
    ldx active
    lda reply+34
    cmp #2
    bcc completed
    adc #1
    sta parked,x
    jmp ok
completed:
    lda #0
    sta parked,x
    lda flags
    and #$e7
    sta flags
    lda reply+32
    and #24
    ora flags
    sta flags
    lda reply+34
    beq :+
    jsr publish
:   jmp ok
execute:
    ldx buffered
    lda #Q_EXECUTE
mutation:
    jsr submitRequest
    lda valid
    jeq uncertain
    jsr loadOutcome
    bmi valueWritten
applyReply:
    lda reply+60
    bne :+
    lda reply+30
    cmp #3
    beq receipt
outcomeLost:
    jmp badOutcome
:   clc
    adc #1
    cmp reply+30
    bne outcomeLost
receipt:
    jsr loadOutcome
    bpl synchronous
    and #$7f
    sta parked+11,x
    jsr restoreIdentity
    jmp confirm
synchronous:
    lda mode
    and #2
    bne observed
confirm:
    ; K confirms this exact terminal request, including failures.
    tya
    pha
    lda #1
    jsr sendK
    jmi confirmLost
    pla
    tay
    lda reply+32
    and #40
    bne observed
    lda reply+32
    ora #16
    sta reply+32
observed:
    jsr activeAndZero
    sta parked+14,x
    lda reply+60
    beq mutationError
    lda reply+30
    sta parked+11,x
    lda flags
    and #$c7
    sta flags
    lda reply+32
    and #$38
    ora flags
    sta flags
    cpy #1
    beq mutationDone
    jsr checkExecute
    beq :+
    lda reply+31
    cmp #2
    bne mutationError
:   lda $22
    cmp #13
    beq mutationWritten
    lda mode
    and #Q_NONTRAP
    bne mutationWritten
mutationError:
    jmp sqlerror
mutationDone:
    lda reply+34
    beq mutationWritten
    jsr checkExecute
    beq refresh
    cmp #Q_RELOAD
    bne :+
refresh:
    jsr authorize
:
    jsr publish
mutationWritten:
    jmp written
confirmLost:
    pla
    jmp uncertain
badOutcome:
    ldy #144
uncertain:
    ldx active
    lda #4
    sta parked+11,x
    jmp transport
publish:
    lda identity+3
    sta streamop
    jsr loadTransfer
    bmi temporary
    sta parked+12,x
    ldx #2
:   lda reply+36,x
    sta record,x
    lda reply+40,x
    sta count,x
    dex
    bpl :-
    lda reply+32
    bne setflags
temporary:
    lda flags
    and #44
setflags:
    sta flags
    lda reply+24
    sta left
    lda reply+25
    sta left+1
    jsr setStream
    lda #0
    sta page
    jmp storeStreamOffset
sqlerror:
    lda reply+31
    cmp #1
    jeq failed
    tya
    rts

get:
    jsr select
    ldx active
    lda valid
    jeq localRead
    lda parked+11,x
    bpl :+
    jsr binaryMode
    beq checkGet
    lda $22
    cmp #7
    bne unsupportedRead
checkGet:
    jsr poll
    returnNegative
    lda reply+30
    cmp #2
    bne readBusy
    lda reply+34
    beq readBusy
    jsr observe
    returnNegative
    ldx active
:   lda parked,x
    bmi getByte
    jsr getByte
    jmp latchByte
binaryMode:
    ldy active
    lda parked,y
    bmi textual
    lda mode
    and #Q_BINARY
    rts
textual:
    lda #0
    rts

getByte:
    lda parked,x
    cmp #64
    bne :+
    lda #0
    sta parked,x
readBusy:
    jmp busy
:   lda parked,x
    bmi :+
    bne readBusy
:
    jsr pendingInput
    bne readBusy
    lda streamop
    cmp #Q_RAW
    bne :+
    lda $22
    cmp #7
    beq rawCount
unsupportedRead:
    jmp unsupported
rawCount:
    lda left
    ora left+1
    bne rawWindow
readEOF:
    jmp eof
rawWindow:
    lda window,x
    beq readbyte
    lda unread,x
    ora unread+1,x
    beq readBusy
    bne readbyte
:   jsr binaryMode
    beq :+
    lda $22
    cmp #7
    bne unsupportedRead
:   lda flags
    and #2
    bne readEOF
    lda left
    ora left+1
    bne readbyte
    lda flags
    and #128
    beq readBusy
    lda mode
    and #1
    beq readBusy
    jsr current
    jsr position
    returnNegative
readbyte:
    lda cursor
    bne have
    jsr fetch
    returnNegative
have:
    ldx cursor
    lda frame,x
    pha
    lda flags
    and #$3f
    sta flags
    inc cursor
    inc skip
    lda cursor
    bne :+
    inc page
    clc
    lda offset
    adc #Q_PAGE
    sta offset
    bcc advanced
    inc offset+1
advanced:
    lda #0
    sta skip
:   lda left
    bne :+
    dec left+1
:   dec left
    lda streamop
    cmp #Q_RAW
    bne textByte
    ldx active
    lda window,x
    beq :++
    lda unread,x
    bne :+
    dec unread+1,x
:   dec unread,x
:   lda left
    ora left+1
    bne returnByte
    jsr markBoundary
returnByte:
    jmp delivered
textByte:
    lda left
    ora left+1
    beq rowend
    jsr binaryMode
    bne returnByte
    pla
    pha
    cmp #155
    beq fieldend
    ldx active
    ldy parked,x
    bmi returnByte
    ldy mode
    cpy #32
    bcs returnByte
    cmp #'"'
    bne comma
    lda parked+12,x
    eor #1
    sta parked+12,x
    jmp delivered
comma:
    cmp #','
    bne delivered
    lda parked+12,x
    bne delivered
fieldend:
    lda flags
    ora #64
    sta flags
    jmp delivered
rowend:
    jsr loadTransfer
    bpl ordinary
    jsr restoreRow
    ; A block GET with bytes still requested must stop before ordinary data.
    lda $22
    cmp #7
    bne delivered
    lda $29
    bne guard
    lda $28
    cmp #2
    bcc delivered
guard:
    ldx active
    lda #64
    sta parked,x
    bne delivered
ordinary:
    lda flags
    ora #$c1
    sta flags
    ; Final byte is already delivered. Never do SIO on this return path.
    lda mode
    and #1
    beq delivered
    ldx active
    sta parked+13,x
    ldx #2
compare:
    lda record,x
    cmp count,x
    bne advance
    dex
    bpl compare
    lda flags
    ora #2
    sta flags
    bne delivered
advance:
    inc record
    bne delivered
    inc record+1
    bne delivered
    inc record+2
delivered:
    pla
    ldy #1
getdone:
    rts
eof:
    ldy #136
    rts

restoreIdentity:
    ldx #19
:   lda identity,x
    sta frame,x
    dex
    bpl :-
    rts
clearTail:
    lda #0
    ldx #11
:   sta frame+20,x
    dex
    bpl :-
    rts
cancelPending:
    jsr restoreIdentity
    lda #2
    ; Fall through with K2. Confirmation enters with K1.
sendK:
    tay
    jsr clearTail
    sty frame+30
    ldx #32
    ldy #32
    lda #'K'
    jmp frameio

invalidOutcome:
    jmp badOutcome
observe:
    ; Success requires outcome 1 and no error. A refusal has outcome 0.
    lda reply+30
    cmp #2
    bne :+
    lda reply+31
    bne invalidOutcome
    beq checked
:   cmp #4
    bne :+
    lda reply+31
    cmp #5
    bne invalidOutcome
    lda reply+32
    and #$d1          ; no local cursor flags or CAN_CLOSE before K1
    ora reply+34
    ora reply+35
    bne invalidOutcome
    lda reply+33
    cmp mode
    bne invalidOutcome
    ldy #144
    jmp applyReply
:   cmp #3
    bne invalidOutcome
    lda reply+31
    beq invalidOutcome
    cmp #5
    beq invalidOutcome
checked:
    lda reply+30
    jsr terminal
    jmp applyReply

cancelCommand:
    lda $2b
    beq waitMode
invalidWait:
    jmp invalid
waitMode:
    lda mode
    and #4
    jeq unsupported
waitCommand:
    jsr pendingInput
    ora parked,x
    beq waitStream
waitBusy:
    jmp busy
waitStream:
    lda streamop
    cmp #Q_RAW
    beq waitBusy
    jsr emptyPath
    bne invalidWait
    jsr loadOutcome
    jpl ok
    lda $22
    cmp #Q_CONTROL
    jeq cancelPending
waitStart:
    lda $2a
    sta dest
    lda $2b
    sta dest+1
    lda #1
    sta dest+2
    ; Read RTCLOK coherently if the low byte wraps during VBI.
sampleTick:
    lda $13
    sta tickHigh
    lda $14
    sta startchar
    lda $13
    cmp tickHigh
    bne sampleTick
waitPoll:
    jsr poll
    returnNegative
    jsr checkBusy
    jne observe
waitTick:
    lda $11
    bne :+
    dec $11
    ldy #128
    rts
:   lda $14
    cmp startchar
    bne advanceTick
    lda $13
    cmp tickHigh
    beq waitTick
advanceTick:
    inc startchar
    bne :+
    inc tickHigh
:
    lda $2a
    ora $2b
    beq sampleTick
    ; PAL uses 20 ms, NTSC subtracts 16,17,17 to round up.
    ldx #20
    lda $62
    bne tickSub
    ldx #17
    dec dest+2
    bne tickSub
    lda #3
    sta dest+2
    dex
tickSub:
    stx value
    sec
    lda dest
    sbc value
    sta dest
    lda dest+1
    sbc #0
    sta dest+1
    bcc timedOut
    ora dest
    beq timedOut
    lda $14
    cmp startchar
    bne waitTick
    lda $13
    cmp tickHigh
    bne waitTick
    beq waitPoll
timedOut:
    ldy #138
    rts

status:
    jsr clearLength
    jsr select
    lda valid
    jeq lost
    jsr poll
    returnNegative
    jsr loadOutcome
    bpl report
    jsr checkBusy
    bne :+
    sta DVSTAT
    lda #0
    sta DVSTAT+1
    sta DVSTAT+2
    sta DVSTAT+3
    jmp ok
:   jsr observe
    returnNegative
    ldx active
report:
    lda parked+11,x
    sta DVSTAT
    lda parked,x
    cmp #26
    bne :+
    lda flags
    and #46
    sta DVSTAT+1
    lda parked+2,x
    sta DVSTAT+3
    lda parked+1,x
    jmp reportCount
:   lda streamop
    cmp #Q_RAW
    bne standardStatus
    lda flags
    sta DVSTAT+1
    lda window,x
    beq cached
    lda unread+1,x
    sta DVSTAT+3
    lda unread,x
    jmp reportCount
standardStatus:
    jsr pendingInput
    tax
    lda flags
    cpx #0
    bne :+
    ldx active
    ldy parked,x
    beq :++
:   and #$ef
:   sta DVSTAT+1
cached:
    lda #0
    sta DVSTAT+3
    ldx cursor
    beq :+
    sec
    sbc cursor
    ldx left+1
    bne :+
    cmp left
    bcc :+
    lda DVSTAT+1
    ora #1
    sta DVSTAT+1
    lda left
:
reportCount:
    sta DVSTAT+2
    ldy #1
    rts

; IOCB offsets are multiples of 16. Save one 32-byte context per IOCB.
; Never commit a partial statement. Only delivered bytes advance skip.
select:
    lda $2e
choose:
    cmp active
    beq selected
    sta target
    ldx active
    bmi loadctx
    ldx buffered
    beq save
    lda poison
    bne discard
    lda valid
    beq discard
    jsr flush
discard:
    lda #0
    sta buffered
save:
    lda active
    asl
    tax
    lda identity+3
    sta contexts+31,x
    ldy #0
:   lda identity+12,y
    sta contexts,x
    inx
    iny
    cpy #ctxlen
    bcc :-
loadctx:
    lda target
    sta active
    asl
    tax
    lda contexts+31,x
    sta identity+3
    ldy #0
:   lda contexts,x
    sta identity+12,y
    inx
    iny
    cpy #ctxlen
    bcc :-
    jsr clearCursor
    lda active
    lsr
    lsr
    lsr
    lsr
    sta identity+2
selected:
    rts

acceptHeader: .byte "QD",3,0,1,32,1,0
startBody: .word 1,1,18,1
incompatible:
    ldy #146
    rts
; Installation observes compatibility. Only OPEN consumes a fresh challenge.
probe:
    lda #'H'
    ldx #32
    ldy #1
    jsr readreply
    returnNegative
    ldx #3
:   lda reply,x
    cmp acceptHeader,x
    bne incompatible
    lda reply+12,x
    cmp acceptHeader+4,x
    bne incompatible
    dex
    bpl :-
    ldx #15
    lda #0
:   ora reply+16,x
    dex
    bpl :-
    cmp #0
    bne incompatible
    ldx #7
:   ora reply+4,x
    dex
    bpl :-
    cmp #0
    beq incompatible
    tya
    rts
start:
    lda #$ff
    sta active
    lda #0
    tax
:   sta contexts,x
    inx
    bne :-
    ; Reset the working copy along with all eight saved slots.
    ldx #12+ctxlen-1
:   sta identity,x
    dex
    bpl :-
    jsr probe
    bmi finish
    ldx #7
:   lda reply+4,x
    sta identity+4,x
    lda startBody,x
    sta frame+32,x
    dex
    bpl :-
    lda #Q_VERSION
    sta identity
    lda #8
    sta identity+2
    lda #Q_START
    ldx #8
    jsr request
    bmi finish
    ldx #7
    lda #0
:   ora reply+4,x
    dex
    bpl :-
    cmp #0
    beq startLost
    ldy #0
    ldx #7
:   lda identity+4,x
    cmp reply+48,x
    bne startLost
    lda reply+4,x
    cmp identity+4,x
    beq :+
    iny
:   sta identity+4,x
    dex
    bpl :--
    cpy #0
    beq startLost
    lda #0
    sta identity+2
    lda #1
    sta ready
    tay
finish:
    rts
startLost:
    jmp lost

; T has one bounded payload. Retry exactly the same bytes on transport loss.
request:
    sta identity+3
    inc identity+16
    bne :+
    inc identity+17
    beq startLost
:   txa
    pha
    jsr restoreIdentity
    jsr clearTail
    lda staged
    sta frame+20
    lda staged+1
    sta frame+21
    lda #3
    sta frame+30
    pla
    sta frame+24
    sta frame+28
    clc
    adc #32
    tax
    tay
    lda #'T'
    jsr frameio
    bmi transport
    jsr checkExecute
    bne :+
    lda mode
    and #4
    beq :+
    jsr loadOutcome
    ora #128
    sta parked+11,x
requestOK:
    jmp ok
:   lda #100
    sta tries
again:
    jsr poll
    bmi transport
    jsr checkBusy
    bne terminal
    dec tries
    bne again
    ldy #138
transport:
    ldx active
    bmi :+
    lda #0
    sta parked+13,x
    sta valid
:   tya
    rts
terminal:
    cmp #2
    beq requestOK
    cmp #3
    jne lost
    lda reply+31
    cmp #1
    bne :+
    ldx identity+3
    cpx #Q_FIELD
    jcs invalid
    lda #1
:   tax
    ; poll bounds terminal errors to 1..serviceErrorCount.
    ldy serviceErrors-1,x
    rts
serviceErrors:
    .byte 144,144,170,144,144,144,144,144,144,135
    .byte 171,146,144,162,144,144,144,144,144,144
serviceErrorCount = * - serviceErrors
    .assert serviceErrorCount = 20, error, "service error count"
poll:
    lda #'U'
    ldx #64
    ldy identity+2
    jsr readreply
    bpl normal
    ldx active
    bmi :+
    lda parked+11,x
    jpl transport
:   tya
    rts
normal:
    ldx #19
:   lda reply,x
    cmp identity,x
    bne stale
    cpx #12
    bne compareNext
    lda identity+2
    cmp #8
    bne compareNext
    ; START returns a new token. The challenge echo is checked separately.
    ldx #4
compareNext:
    dex
    bpl :-
    lda reply+31
    cmp #13
    beq stale
    jsr checkBusy
    bne completedStatus
    lda reply+31
    ora reply+60
    bne stale
    beq statusValid
completedStatus:
    ; Reject malformed terminal evidence before any receipt or publication.
    lda reply+28
    eor #32
    ora reply+29
    ora reply+61
    bne stale
    lda reply+32
    and #$c1
    bne stale
    lda reply+30
    cmp #2
    bne :+
    lda reply+31
    bne stale
    beq checkPublication
:   lda reply+31
    beq stale
    cmp #serviceErrorCount+1
    bcs stale
checkPublication:
    jsr checkExecute
    bne statusValid
    lda reply+33
    cmp mode
    bne stale
    lda reply+35
    bne stale
    lda reply+34
    beq statusValid
    cmp #1
    bne stale
    lda reply+31
    bne stale
statusValid:
    ldy #1
    rts
stale:
    ldx active
    bmi lost
    lda parked+11,x
    jmi badOutcome
lost:
    ldy #144
    jmp transport

fetch:
    lda #'Y'
    ldx #0
    ldy page
    jsr frameio
    jmi finishfetch
    ; Compare bytes 15..0 except operation, which belongs to the stream.
    ldx #15
:   lda frame,x
    cmp identity,x
    bne lost
    dex
    cpx #3
    bne :+
    dex
:   txa
    bpl :--
    lda frame+3
    cmp streamop
    bne lost
    ldx #1
:   lda frame+16,x
    cmp stream,x
    bne lost
    lda frame+20,x
    cmp offset,x
    bne lost
    dex
    bpl :-
    lda frame+18
    ora frame+19
    ora frame+22
    ora frame+23
    ora frame+26
    ora frame+27
    ora frame+29
    ora frame+31
    bne lost
    clc
    lda left
    adc skip
    tax
    sta temp
    lda left+1
    adc #0
    sta temp+1
    bne full
    cpx #Q_PAGE
    bcc short
full:
    ldx #Q_PAGE
short:
    cpx frame+28
    bne badPage
    ; Check page geometry against the delivered cursor before exposing a byte.
    clc
    lda temp
    adc offset
    sta temp+2
    lda temp+1
    adc offset+1
    cmp frame+25
    bne badPage
    lda temp+2
    cmp frame+24
    bne badPage
    lda temp+1
    bne more
    cpx temp
    bne more
    lda streamop
    cmp #Q_RAW
    beq :+
    jsr binaryMode
    bne :+
    lda frame+31,x
    cmp #155
    bne badPage
:   lda #1
    bne final
more:
    lda #0
final:
    cmp frame+30
    bne badPage
    lda skip
    clc
    adc #32
    sta cursor
    ldy #1
finishfetch:
    rts
badPage:
    jmp lost

; Preserve the DCB for DOS and other handlers.
readreply:
    sta command
    lda #<reply
    sta address
    lda #>reply
    sta address+1
    jmp transfer
frameio:
    sta command
    lda #<frame
    sta address
    lda #>frame
    sta address+1
transfer:
    stx length
    sty aux
    lda #1
    cpx #0
    beq :+
    lda #0
:
    sta length+1
    lda #$40
    ldx command
    cpx #'T'
    beq writeFrame
    cpx #'K'
    bne :+
writeFrame:
    asl
:   sta direction
    lda #0
    sta aux+1
    cpx #'Y'
    bne checkTransfer
    ldx active
    txa
    ldy streamop
    cpy #Q_RAW
    bne :+
    ora #4
    bne normalPage
:   ldy parked,x
    bpl normalPage
    ora #8
normalPage:
    sta aux+1
    ldx command
checkTransfer:   cpx #'T'
    bne :+
    lda length+1
    sta aux+1
:   ldx #11
:   lda DCB,x
    sta backup,x
    dex
    bpl :-
    lda #2
    sta retries
retry:
    ldx #11
:   lda control,x
    sta DCB,x
    dex
    bpl :-
    jsr $e459
    tya
    bpl restore
    cpy #128
    beq restore
    dec retries
    bne retry
restore:
    ldx #11
:   lda backup,x
    sta DCB,x
    dex
    bpl :-
    tya
    rts
finishRequest:
    ldx #0
    stx cursor
    lda #Q_FINISH
    jmp request
copyAux:
    lda $2a
storeAux:
    sta frame+32
    lda $2b
    sta frame+33
    rts
setStream:
    lda identity+16
    sta stream
    lda identity+17
    sta stream+1
    rts
submitRequest:
    jsr request
    lda #0
    sta buffered
    jsr storeStaged
    sta cursor
    rts

; Shared leaf routines. Keep the final load or comparison flags for callers.
loadOutcome:
    ldx active
    lda parked+11,x
    rts
storeStaged:
    sta staged
    sta staged+1
    rts
loadTransfer:
    ldx active
    lda parked,x
    rts
clearCursor:
    lda #0
    sta cursor
    rts
storeTransfer:
    ldx active
    sta parked,x
    rts
activeAndZero:
    ldx active
    lda #0
    rts
storeStreamOffset:
    sta offset
    sta offset+1
    sta skip
    rts
checkBusy:
    lda reply+30
    cmp #1
    rts
checkExecute:
    lda identity+3
    cmp #Q_EXECUTE
    rts
markBoundary:
    lda flags
    ora #65
    sta flags
    rts
storage:
control: .byte Q_DEVICE,1
command: .byte 0
direction: .byte 0
address: .word 0
    .word 5
length: .word 0
aux: .word 0
backup: .res 12,0
parked: .res 128,0
; RAW owns bytes 0..12 of each IOCB row. Each three-byte tail
; has a fixed global owner, even while all eight windows are live.
rawPark:
    .assert rawPark = parked+8*16, error, "park stride"
    .assert rawPark = parked+1+rawBias, error, "RAW window base"
    .assert 112+rawBias+9 < 256, error, "last biased index"
window = rawPark+10
    .assert parked+10+rawBias = window-1, error, "snapshot overlaps RAW counters"
unread = rawPark+11
.macro rawRow n
    .assert * = rawPark + n*16, error, "RAW row stride"
    .res 13,0
.endmacro
rawRow 0
selector: .byte 0
argument: .word 0
rawRow 1
tickHigh: .byte 0
startchar: .byte 0
namelen: .byte 0
rawRow 2
limit: .byte 0
saved: .byte 0
tries: .byte 0
rawRow 3
dest: .res 3,0
rawRow 4
temp: .res 3,0
rawRow 5
value: .byte 0
cursor: .byte 0
target: .byte 0
rawRow 6
retries: .byte 0
slot: .byte 0
ready: .byte 0
rawRow 7
.assert * = unread+112+2, error, "last RAW window"
active: .byte $ff
contexts: .res 256,0
dbname: .res 16,0
identity: .res 20,0
owner: .byte 0
valid: .byte 0
mode: .byte 0
staged: .word 0
poison: .byte 0
buffered: .byte 0
flags: .byte 0
left: .word 0
page: .byte 0
offset: .word 0
skip: .byte 0
stream: .word 0
record: .res 3,0
count: .res 3,0
streamop: .byte 0
ctxlen = * - (identity+12)
.assert ctxlen = 31, error, "IOCB context size"
reply: .res 64,0
frame: .res 256,0
endcode:
