; Wrapped text in a box, for every z88dk target: pf_wrap and pf_draw for each line that fits.
; Self-modifying: must run from RAM. Not reentrant.

    INCLUDE "propfont.inc"
    INCLUDE "pf_wrap.inc"
    EXTERN pf_i_height
    PUBLIC pf_i_box_wrap, pf_i_box_draw
    defc pf_i_box_wrap = bx_wrap+1
    defc pf_i_box_draw = bx_draw+1

    defc SIZE = 128

pf_draw_box:
    ld (left+1),de
    ld (top+1),bc
    ld a,(pf_box_step)
    or a
    jr nz,bx_step
    ld a,(pf_i_height)
bx_step:
    ld (step+1),a
    xor a
    ld (pf_lines),a
bx_next:                            ; HL = the rest of the text
    ld a,(hl)
    or a
    jr z,bx_all
    ld de,pf_i_height
    ld a,(de)
    ld b,a
    ld a,(pf_box_h)
    cp b
    ret c
    ld de,line
    ld bc,(pf_box_w)
    ld a,SIZE
bx_wrap:
    call pf_wrap                    ; pf_box_styled.asm changes these two
    push hl
left:
    ld de,0
top:
    ld bc,0
    ld hl,line
bx_draw:
    call pf_draw
    ld hl,pf_lines
    inc (hl)
step:
    ld de,0
    ld hl,(top+1)
    add hl,de
    ld (top+1),hl
    ld a,(pf_box_h)
    sub e
    jr nc,bx_room
    xor a
bx_room:
    ld (pf_box_h),a
    pop hl
    jr bx_next
bx_all:
    ld h,a
    ld l,a
    ret

pf_box_w: defw 0
pf_box_h: defb 0
pf_box_step: defb 0
pf_lines: defb 0

    SECTION bss_user
line:
    defs SIZE
