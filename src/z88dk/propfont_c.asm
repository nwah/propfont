; C bindings for sccz80 and zsdcc, see propfont.h

    INCLUDE "propfont.inc"
    INCLUDE "pf_modes.inc"
    PUBLIC _pf_init, _pf_set_screen, _pf_set_font, _pf_set_mode, _pf_set_clip
    PUBLIC _pf_draw, _pf_text_width, _pf_set_fixed

    defc _pf_init       = pf_init
    defc _pf_set_screen = pf_set_screen
    defc _pf_set_font   = pf_set_font
    defc _pf_text_width = pf_text_width

_pf_set_mode:
    ld a,l
    jp pf_set_mode

_pf_set_fixed:
    ld a,l
    jp pf_set_fixed

_pf_set_clip:
    pop hl
    pop de
    ld a,e
    ld (pf_clip_b),a
    pop de
    ld (pf_clip_r),de
    pop de
    ld a,e
    ld (pf_clip_t),a
    ex (sp),hl
    ld (pf_clip_l),hl
    jp pf_set_clip

IFDEF PF_MULTI
    PUBLIC _pf_set_graphics, _pf_set_colors
_pf_set_graphics:
    ld a,l
    jp pf_set_graphics

_pf_set_colors:
    pop hl
    pop bc                          ; background
    pop de                          ; text
    push hl
    ld d,e
    ld e,c
    jp pf_set_colors
ENDIF

_pf_draw:
    pop af
    pop hl
    pop bc
    pop de
    push af
    jp pf_draw
