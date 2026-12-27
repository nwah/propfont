; C bindings of pf_from_charset and pf_from_full_charset, see propfont.h

    INCLUDE "propfont.inc"
    PUBLIC _pf_from_charset

_pf_from_charset:
    pop af
    pop hl
    pop de
    push af
    jp pf_from_charset

IFDEF __MSX__
    PUBLIC _pf_from_full_charset

_pf_from_full_charset:
    pop af
    pop hl
    pop de
    push af
    jp pf_from_full_charset
ENDIF
