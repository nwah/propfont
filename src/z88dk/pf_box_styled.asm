; pf_draw_box for styled text. Apart from it, so that plain boxes don't bring in the styles.

    INCLUDE "propfont.inc"
    INCLUDE "pf_style.inc"
    INCLUDE "pf_wrap.inc"
    EXTERN pf_i_box_wrap, pf_i_box_draw

pf_draw_box_styled:
    push hl
    ld hl,pf_wrap_styled
    ld (pf_i_box_wrap),hl
    ld hl,pf_draw_styled
    ld (pf_i_box_draw),hl
    pop hl
    call pf_draw_box
    ld de,pf_wrap
    ld (pf_i_box_wrap),de
    ld de,pf_draw
    ld (pf_i_box_draw),de
    ret
