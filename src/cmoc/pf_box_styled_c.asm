* cmoc binding, see pf_wrap.h. Arguments are on the stack, bytes as words.

        INCLUDE "propfont.inc"
        INCLUDE "pf_wrap.inc"

_pf_draw_box_styled EXPORT

        SECTION code
_pf_draw_box_styled
        pshs    y
        ldd     8,s
        std     >pf_box_w
        ldb     11,s
        stb     >pf_box_h
        ldb     13,s
        stb     >pf_box_step
        ldd     4,s
        ldy     6,s
        ldx     14,s
        jsr     >pf_draw_box_styled
        puls    y,pc
        ENDSECTION
