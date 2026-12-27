; C binding of pf_from_charset, see propfont.h

    INCLUDE "propfont.inc"
    PUBLIC _pf_from_charset

_pf_from_charset:
    pop af
    pop hl
    pop de
    push af
    jp pf_from_charset
