; Word wrap for styled text: pf_wrap with what the style adds to the widths. Apart from both,
; so that neither brings in the other.

    INCLUDE "propfont.inc"
    INCLUDE "pf_wrap.inc"
    EXTERN pf_i_wrap_extra, pf_i_get_style, pf_i_extra, pf_i_lead, pf_i_lean

pf_wrap_styled:
    push af
    push hl
    push bc
    call pf_i_get_style
    ld hl,pf_i_lead                 ; the line gets this much wider,
    ld a,(pf_i_lean)
    add a,(hl)
    ld c,a
    ld b,0
    pop hl
    or a
    sbc hl,bc
    jr nc,ws_room
    ld h,b                          ; not even room for that
    ld l,b
ws_room:
    ld b,h
    ld c,l
    ld a,(pf_i_extra)               ; and each glyph this much
    ld (pf_i_wrap_extra+1),a
    pop hl
    pop af
    call pf_wrap
    xor a
    ld (pf_i_wrap_extra+1),a
    ret
