; cc65 bindings of pf_from_charset and pf_from_intl_charset, see ../cc65/propfont.h

.include "propfont.inc"
.import   popax
.export   _pf_from_charset, _pf_from_intl_charset

.code
_pf_from_charset:
        jsr params
        jmp pf_from_charset

_pf_from_intl_charset:
        jsr params
        jmp pf_from_intl_charset

params: sta pf_str
        stx pf_str+1
        jsr popax
        sta pf_ptr
        stx pf_ptr+1
        rts
