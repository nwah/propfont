; C binding for sccz80 and zsdcc, see pf_wrap.h

    INCLUDE "propfont.inc"
    INCLUDE "pf_wrap.inc"
    EXTERN pf_i_box_args
    PUBLIC _pf_draw_box_styled

_pf_draw_box_styled:
    call pf_i_box_args
    jp pf_draw_box_styled
