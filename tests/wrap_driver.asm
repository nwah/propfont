; Runs the cases in cases.bin in z88dk-ticks: see run_wrap.py. With BOX, for pf_draw_box.
    INCLUDE "propfont.inc"
    INCLUDE "pf_style.inc"
    INCLUDE "pf_wrap.inc"
    PUBLIC PF_WORK, all_done
    defc PF_WORK = $E400
    defc CASES   = $A000
start:
    di
    ld sp,$FFF0
    ld hl,$4000                     ; a pattern: a*37 + (a>>8)*11 + 5
    ld c,5
fill:
    ld (hl),c
    ld a,c
    add a,37
    ld c,a
    inc l
    jr nz,fill
    ld a,c
    add a,11
    ld c,a
    inc h
    ld a,h
    cp $5B
    jr nz,fill
    ld hl,PF_SCREEN
    call pf_init
IFDEF FIXED
    ld a,1
    call pf_set_fixed
ENDIF
    ld hl,(CASES)
    call pf_set_font
    ld a,(CASES+2)
    ld b,a
    ld hl,CASES+3
case:
    push bc
IFDEF BOX
    ld a,(hl)
    inc hl
    push hl
    call pf_set_mode
    pop hl
    ld de,box
    ld bc,4
    ldir
    ld de,pf_box_w
    ldi
    ldi
    ld a,(hl)
    inc hl
    ld (pf_box_h),a
    ld a,(hl)
    inc hl
    ld (pf_box_step),a
ELSE
    ld a,(hl)
    inc hl
    ld (size),a
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld (width),de
ENDIF
    ld a,(hl)
    inc hl
    ld (style),a
    and 63
    call pf_set_style
    ld (from),hl
    ld (text),hl
again:
    ld hl,(text)
IFDEF BOX
    ld de,(box)
    ld bc,(box+2)
ELSE
    push hl
    ld hl,line
    ld a,(size)
    ld e,a
    ld d,0
    add hl,de
    ld (hl),$A5
    pop hl
    ld de,line
    ld bc,(width)
ENDIF
    ld a,(style)
    rlca
    jr c,plain
IFDEF BOX
    call pf_draw_box_styled
    jr drawn
plain:
    call pf_draw_box
ELSE
    ld a,(size)
    call pf_wrap_styled
    jr drawn
plain:
    ld a,(size)
    call pf_wrap
ENDIF
drawn:
    ld (text),hl
    ld a,h
    or l
    jr z,none
    ld de,(from)
    or a
    sbc hl,de
    jr offset
none:
    dec hl
offset:
    ld a,l
    out ($55),a
    ld a,h
    out ($55),a
IFDEF BOX
    ld a,(pf_lines)
    out ($55),a
    ld hl,$4000
dump:
    ld a,(hl)
    out ($55),a
    inc l
    jr nz,dump
    inc h
    ld a,h
    cp $5B
    jr nz,dump
ELSE
    ld hl,line
dump:
    ld a,(hl)
    inc hl
    out ($55),a
    or a
    jr nz,dump
    ld hl,line
    ld a,(size)
    ld e,a
    ld d,0
    add hl,de
    ld a,(hl)
    out ($55),a
    ld hl,(text)
    ld a,h
    or l
    jr nz,again
ENDIF
    ld hl,(from)
skip:                               ; to the next case
    ld a,(hl)
    inc hl
    or a
    jr nz,skip
    pop bc
    dec b
    jp nz,case
all_done:
    jr all_done
size:  defb 0
width: defw 0
style: defb 0
from:  defw 0
text:  defw 0
box:   defs 4
line:  defs 256
