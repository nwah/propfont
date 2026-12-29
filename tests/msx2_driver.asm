; Runs the drawings in cases.bin in SCREEN 5, 6, 7 or 8 (-DPF_SCREEN5 to 8, see run_msx2.py);
; the emulator fills VRAM at fill_here and stops at case_done.
    INCLUDE "propfont.inc"
IFDEF STYLED
    INCLUDE "pf_style.inc"
ENDIF
    PUBLIC PF_WORK, fill_here, case_done, all_done, results
    defc PF_WORK = $A000
IFDEF PF_SCREEN5
    defc SCREEN_MODE = 5
ENDIF
IFDEF PF_SCREEN6
    defc SCREEN_MODE = 6
ENDIF
IFDEF PF_SCREEN7
    defc SCREEN_MODE = 7
ENDIF
IFDEF PF_SCREEN8
    defc SCREEN_MODE = 8
ENDIF
start:
    ld a,SCREEN_MODE
    call $005F                      ; CHGMOD
fill_here:                          ; all 128K, different on each page
    ld a,($6003)                    ; the page
    ld l,a
    ld h,0
    call pf_init
    ld hl,($6000)
    call pf_set_font
    ld a,($6002)
    ld b,a
    ld hl,$6004
case:
    push bc
    ld a,(hl)                       ; flags: 1 pf_set_screen, 2 keep the settings,
    inc hl                          ; 4 keep pf_init's colors
    ld (flags),a
    ld e,(hl)                       ; the page
    inc hl
    bit 1,a
    jr z,settings
    ld bc,10                        ; mode, style, colors, clip
    add hl,bc
    jr screen
settings:
    push de
    ld b,(hl)                       ; mode
    inc hl
    ld c,(hl)                       ; style
    inc hl
    ld e,(hl)                       ; colors: the byte and 0, or in SCREEN 8
    inc hl                          ; the background's and the text's
    ld d,(hl)
    inc hl
    push hl
    push bc
    ld a,(flags)
    and 4
    jr nz,colors_done
IFNDEF PF_SCREEN8
    ld a,e
ENDIF
    call pf_set_colors
colors_done:
    pop bc
IFDEF STYLED
    ld a,c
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
    pop de
screen:                             ; after the settings, which it must keep
    ld a,(flags)
    rrca
    jr nc,draw
    push hl
    ld l,e
    call pf_set_screen
    pop hl
draw:
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld b,(hl)
    inc hl
    push hl
    exx                             ; what pf_draw must leave alone
    ld bc,$1234
    ld de,$5678
    ld hl,$9ABC
    exx
    ld ix,$DEF0
    ld iy,$2468
IFDEF STYLED
    call pf_draw_styled
ELSE
    call pf_draw
ENDIF
    exx
    ld (results+2),bc
    ld (results+4),de
    ld (results+6),hl
    exx
    ld (results+8),ix
    ld (results+10),iy
    pop hl
    push hl
IFDEF STYLED
    call pf_styled_width
ELSE
    call pf_text_width
ENDIF
    ld (results),hl
    pop hl
case_done:
    ld a,(hl)                       ; past the text
    inc hl
    or a
    jr nz,case_done_skip
    pop bc
    dec b
    jp nz,case
all_done:
    jr all_done
case_done_skip:
    ld a,(hl)
    inc hl
    or a
    jr nz,case_done_skip
    pop bc
    dec b
    jp nz,case
    jp all_done
results:                            ; width, BC', DE', HL', IX, IY
    defs 12
flags:
    defb 0
