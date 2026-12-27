; C bindings for sccz80 and zsdcc, see pf_style.h

    INCLUDE "propfont.inc"
    INCLUDE "pf_style.inc"
    PUBLIC _pf_set_style, _pf_draw_styled, _pf_styled_width

    defc _pf_styled_width = pf_styled_width

_pf_set_style:
    ld a,l
    jp pf_set_style

_pf_draw_styled:
    pop af
    pop hl
    pop bc
    pop de
    push af
    jp pf_draw_styled
