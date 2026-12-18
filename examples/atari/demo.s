; ca65, Atari OS, standard 40-column text screen
.export start
DCB = $0300
SIOV = $e459
SAVMSC = $58
RTCLOK = $14

.macro call command
    ldx #command
    jsr transfer
.endmacro

.segment "CODE"
start:
    ; Recover from an interrupted previous run on the single-master fixture.
    jsr close
    call OPEN
    lda #2
    jsr wait_state
    call EXECUTE
    lda #4
    jsr wait_state
    lda status+6
    cmp #20
    bne invalid
    lda status+7
    ora status+12
    ora status+13
    bne invalid
    call READ
    lda #5
    jsr wait_state
    lda status+12
    cmp #1
    bne invalid
    lda status+13
    ora status+6
    ora status+7
    bne invalid
    ldx #19
verify:
    lda result,x
    cmp expected,x
    bne invalid
    dex
    bpl verify
    jsr close
    ldx #0
    beq display
invalid:
    ldx #1
    bne display
failed:
    ldx #2
    bne display
timeout:
    ldx #3
    bne display
service_error:
    ldx #4
display:
    lda labels_lo,x
    sta output+1
    lda labels_hi,x
    sta output+2
    ldy #0
output:
    lda $ffff,y
    beq halt
    cmp #96
    bcs store
    sec
    sbc #32
store:
    sta (SAVMSC),y
    iny
    bne output
halt:
    jmp halt

close:
    call CLOSE
    lda #0
wait_state:
    sta target
    lda #180
    sta remaining
poll:
    lda RTCLOK
tick:
    cmp RTCLOK
    beq tick
    call STATUS
    lda status
    bne invalid
    lda status+1
    cmp #6
    beq service_error
    cmp target
    beq matched
    dec remaining
    bne poll
    beq timeout
matched:
    lda #0
    ldx target
    cpx #4
    bcc check_id
    lda #1
check_id:
    cmp status+4
    bne invalid
    lda status+5
    bne invalid
    rts

; Restore all 12 DCB bytes on each attempt, including DSTATS and READ sequence.
transfer:
    stx offset
    lda #2
    sta attempts
retry:
    ldx offset
    ldy #0
copy:
    lda commands,x
    sta DCB,y
    inx
    iny
    cpy #12
    bne copy
    jsr SIOV
    lda DCB+3
    bmi again
    rts
again:
    dec attempts
    bne retry
    jmp failed

.macro frame cmd, dir, addr, count, aux
    .byte $79,1,cmd,dir
    .word addr
    .byte 3,0
    .word count,aux
.endmacro
commands:
OPEN = *-commands
    frame 'O',$80,name,4,4
EXECUTE = *-commands
    frame 'X',$80,request,request_size,request_size
STATUS = *-commands
    frame 'S',$40,status,16,0
READ = *-commands
    frame 'R',$40,result,20,0
CLOSE = *-commands
    frame 'C',0,0,0,0
name: .byte "demo"
request: .word 1
    .byte "SELECT message FROM test WHERE id = 1"
request_size = *-request
expected: .word 18
    .byte "Hello from FujiNet"
bad: .asciiz "INVALID RESULT"
io: .asciiz "SIO ERROR"
slow: .asciiz "POLL TIMEOUT"
db: .asciiz "DATABASE ERROR"
labels_lo: .lobytes result+2,bad,io,slow,db
labels_hi: .hibytes result+2,bad,io,slow,db
result: .res 21,0
status: .res 16,0
target: .byte 0
remaining: .byte 0
offset: .byte 0
attempts: .byte 0
