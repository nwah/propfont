; Runs the drawings in cases.bin with the library that has several of the MSX's screens (see
; run_msx2.py). openMSX writes cases.bin at loaded and noise to all of VRAM at fill_here, and
; stops at case_done.
    INCLUDE "propfont.inc"
IFDEF STYLED
    INCLUDE "pf_style.inc"
ENDIF
    PUBLIC PF_WORK, loaded, fill_here, case_done, all_done, results
    defc PF_WORK = $B000
    defc CASES = $D000              ; count, SCREEN to start in, pf_init's HL, the cases
    defc CHGMOD = $005F
; A case's flags, see run_msx2.py
    defc SET_SCREEN = 0, COLORS = 1, MODE = 2, STYLE = 3, CLIP = 4, FONT = 5, SWITCH = 6
    defc BOGUS = 7
    defc HEAD = 21                  ; bytes of a case before its text
start:
loaded:
    nop
    ld a,(CASES+1)
    call CHGMOD
    call fill_here
    ld hl,(CASES+2)
    call pf_init
    ld hl,CASES+4
    ld (next),hl
    ld a,(CASES)
    ld (count),a
case:
    ld hl,(next)
    ld de,flags
    ld bc,HEAD
    ldir
    ld (text),hl
    ld hl,flags
    bit SWITCH,(hl)
    jr z,no_chgmod
    ld a,(screen)
    and $7F
    call CHGMOD
    call fill_here
no_chgmod:
    exx                             ; what the library must leave alone
    ld bc,$1234
    ld de,$5678
    ld hl,$9ABC
    exx
    ld ix,$DEF0
    ld iy,$2468
    ld hl,flags
    bit SWITCH,(hl)
    jr z,font
    ld a,(screen)                   ; bit 7: pf_set_screen first, for the switch to apply
    rlca
    jr nc,switch
    ld hl,(value)
    call pf_set_screen
switch:
    ld a,(screen)
    and $7F
    call pf_set_graphics
font:
    ld a,(flags)
    bit FONT,a
    ld hl,(font_at)
    call nz,pf_set_font
    ld a,(flags)
    bit MODE,a
    ld a,(mode)
    call nz,pf_set_mode
IFDEF STYLED
    ld a,(flags)
    bit STYLE,a
    ld a,(style)
    call nz,pf_set_style
ENDIF
    ld a,(flags)
    bit COLORS,a
    ld de,(colors)                  ; D = text, E = background
    call nz,pf_set_colors
    ld a,(flags)
    bit CLIP,a
    jr z,no_clip
    ld hl,clip
    ld de,pf_clip_l
    ld bc,4
    ldir
    ld de,pf_clip_t
    ldi
    ldi
    call pf_set_clip
no_clip:
    ld a,(screen)                   ; after the settings, which it must keep
    rlca
    jr c,no_screen
    ld a,(flags)
    bit SET_SCREEN,a
    ld hl,(value)
    call nz,pf_set_screen
no_screen:
    ld a,(flags)
    bit BOGUS,a
    ld a,(bogus)                    ; not a SCREEN of this library: nothing changes
    call nz,pf_set_graphics
    ld de,(x)
    ld bc,(y)
    ld hl,(text)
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
    ld hl,(text)
IFDEF STYLED
    call pf_styled_width
ELSE
    call pf_text_width
ENDIF
    ld (results),hl
case_done:
    ld hl,(text)
past:
    ld a,(hl)
    inc hl
    or a
    jr nz,past
    ld (next),hl
    ld hl,count
    dec (hl)
    jp nz,case
all_done:
    jr all_done
fill_here:
    ret

flags:   defb 0                     ; a case
screen:  defb 0
value:   defw 0                     ; pf_set_screen's HL
bogus:   defb 0
mode:    defb 0
style:   defb 0
colors:  defw 0
clip:    defs 6
x:       defw 0
y:       defw 0
font_at: defw 0
text:    defw 0
next:    defw 0
count:   defb 0
results: defs 12                    ; width, BC', DE', HL', IX, IY
