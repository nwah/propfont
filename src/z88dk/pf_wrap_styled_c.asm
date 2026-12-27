; C binding for sccz80 and zsdcc, see pf_wrap.h

    INCLUDE "propfont.inc"
    INCLUDE "pf_wrap.inc"
    PUBLIC _pf_wrap_styled

_pf_wrap_styled:
    ld hl,2
    add hl,sp
    ld c,(hl)                       ; width
    inc hl
    ld b,(hl)
    inc hl
    ld e,(hl)                       ; text
    inc hl
    ld d,(hl)
    inc hl
    push de
    ld a,(hl)                       ; size
    inc hl
    inc hl
    ld e,(hl)                       ; line
    inc hl
    ld d,(hl)
    pop hl
    call pf_wrap_styled
    pop bc                          ; drop the arguments
    pop de
    pop de
    pop de
    pop de
    push bc
    ret
