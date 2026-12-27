; 256x192 graphics on the TMS9918 (the MSX's SCREEN 2), for propfont.asm. It is in
; the VDP's memory: the address goes to one port, then bytes to another, and each
; cell needs a new one. Reading the VDP's status, as an interrupt does, between the
; two halves of an address spoils it. The machine's screen.inc has:
;   DATA, CTRL                      the VDP's ports
;   ADDRESS_BEGIN, ADDRESS_END      hold off a maskable interrupt; keep A
;   ACCESS_BEGIN, ACCESS_END        around the addresses of a strip; destroy A
;   BYTE_DELAY                      make a byte loop take the 29 T-states the VDP needs
; Finishing a row takes longer than that. Reading it back is slow, so only modes that
; needn't are drawn directly.

    defc DIRECT_FROM  = PF_COPY     ; and PF_INVERT
    defc DIRECT_MODES = 2

MACRO SCREEN_ENTER
ENDM
MACRO SCREEN_LEAVE
ENDM
MACRO CELL1
    ACCESS_BEGIN
low1:
    ld a,0
    ADDRESS_BEGIN
    out (CTRL),a
    add a,8
    ld (low1+1),a
high1:
    ld a,0
    ADDRESS_END
    out (CTRL),a
ENDM
MACRO CELL2
low2:
    ld a,0
    ADDRESS_BEGIN
    out (CTRL),a
high2:
    ld a,0
    ADDRESS_END
    out (CTRL),a
ENDM
MACRO CELL3
    ld a,(low2+1)
    ADDRESS_BEGIN
    out (CTRL),a
high3:
    ld a,0
    ADDRESS_END
    out (CTRL),a
ENDM
MACRO NEXT_COLUMN
    ACCESS_END
    ld hl,low2+1
    ld a,(hl)
    add a,8
    ld (hl),a
ENDM
MACRO SKIP_COLUMN                   ; what CELL1 would have done
    ld hl,low1+1
    ld a,(hl)
    add a,8
    ld (hl),a
ENDM

pf_set_screen:
    ld a,h
    ld (vpage),a
    ret

place:
    ld c,a
    ld a,(column+1)
    add a,a
    add a,a
    add a,a
    ld (low2+1),a
    ld e,a
    ld a,c
    and 7
    add a,e
    ld (low1+1),a
    ld a,c
    rrca
    rrca
    rrca
    and 31
    ld hl,vpage
    add a,(hl)
    ld (vhigh),a
    or $40                          ; for writing
    ld (high1+1),a
    inc a
    ld (high2+1),a
    inc a
    ld (high3+1),a
    ret

read_strip:
    ld hl,BG
    ld c,DATA
    ld a,(low1+1)
    ld e,a
    ld a,(vhigh)
    ld d,a
    ld a,(n1)
    call read
    ld a,(low2+1)
    ld e,a
    ld a,(n2)
    call read
    ld a,(n3)
    ; fall into read

read:                               ; A bytes from VRAM at DE to HL; D = next cell
    or a
    ret z
    ld b,a
    ACCESS_BEGIN
    ld a,e
    ADDRESS_BEGIN
    out (CTRL),a
    ld a,d
    ADDRESS_END
    out (CTRL),a
    inc d
    ACCESS_END
    ex (sp),hl                      ; wait for the first byte
    ex (sp),hl
rd_byte:
    ini
    BYTE_DELAY
    jp nz,rd_byte
    ret

write_strip:
    ld hl,OUTB
    ld c,DATA
    ld a,(low1+1)
    ld e,a
    ld a,(vhigh)
    or $40
    ld d,a
    ld a,(n1)
    call write
    ld a,(low2+1)
    ld e,a
    ld a,(n2)
    call write
    ld a,(n3)
    ; fall into write

write:                              ; A bytes from HL to VRAM at DE; D = next cell
    or a
    ret z
    ld b,a
    ACCESS_BEGIN
    ld a,e
    ADDRESS_BEGIN
    out (CTRL),a
    ld a,d
    ADDRESS_END
    out (CTRL),a
    inc d
    ACCESS_END
wr_byte:
    outi
    BYTE_DELAY
    jp nz,wr_byte
    ret

copy:
    REPT 8
    ROW_BEGIN
    out (DATA),a
    ROW_END
    ENDR
copy_end:
    ret
invert:
    REPT 8
    ROW_BEGIN
    cpl
    out (DATA),a
    ROW_END
    ENDR
invert_end:
    ret

strips:
    defb 0                          ; not drawn directly
    defw copy
    defb (copy_end-copy)/8
    defw copy
    defb (invert_end-invert)/8
    defw invert
    defb 0
    defw copy
    defb 0
    defw copy

vpage:  defb 0                      ; high byte of the pattern table's address
vhigh:  defb 0                      ; and of the first cell's
