* cmoc bindings, see pf_style.h. Arguments are on the stack, bytes as words.

        INCLUDE "propfont.inc"
        INCLUDE "pf_style.inc"

_pf_set_style    EXPORT
_pf_draw_styled  EXPORT
_pf_styled_width EXPORT

        SECTION code
_pf_set_style
        ldb     3,s
        jmp     >pf_set_style
_pf_draw_styled
        pshs    y
        ldd     4,s
        ldy     6,s
        ldx     8,s
        jsr     >pf_draw_styled
        puls    y,pc
_pf_styled_width
        ldx     2,s
        jmp     >pf_styled_width
        ENDSECTION
