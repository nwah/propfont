; Runs the drawings in cases.bin (see run_zx.py) in z88dk-ticks: after each, the
; screen, its attributes and the text's width go to port $55.
    INCLUDE "propfont.inc"
IFDEF STYLED
    INCLUDE "pf_style.inc"
ENDIF
    PUBLIC PF_WORK, draw_start, draw_end, all_done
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
    ld a,c                          ; 256*37 is 0 mod 256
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
    ld b,(hl)                       ; mode, style
    inc hl
    ld a,(hl)
    inc hl
    push hl
IFDEF STYLED
    push bc
    call pf_set_style
    pop bc
ENDIF
    ld a,b
    call pf_set_mode
    pop hl
    ld de,pf_clip_l
    ld bc,4
    ldir
    ld de,pf_clip_t
    ldi
    ldi
    push hl
    call pf_set_clip
    pop hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld b,(hl)
    inc hl
    push hl
    exx
    ld hl,$2758                     ; must survive: BASIC needs it
    exx
draw_start:
IFDEF STYLED
    call pf_draw_styled
ELSE
    call pf_draw
ENDIF
draw_end:
    exx
    ld de,$2758
    or a
    sbc hl,de
    exx
    jr nz,all_done                  ; the dumps that follow will be missing
    pop hl
    push hl
IFDEF STYLED
    call pf_styled_width
ELSE
    call pf_text_width
ENDIF
    ex de,hl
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
    ld a,e
    out ($55),a
    ld a,d
    out ($55),a
    pop hl
skip:                               ; to the next case
    ld a,(hl)
    inc hl
    or a
    jr nz,skip
    pop bc
    djnz case
all_done:
    jr all_done
