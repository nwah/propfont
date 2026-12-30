* cmoc bindings, see propfont.h. Arguments are on the stack, bytes as words.

        INCLUDE "propfont.inc"
        INCLUDE "modes.inc"

_pf_init        EXPORT
_pf_set_screen  EXPORT
_pf_line        EXPORT
_pf_set_font    EXPORT
_pf_set_mode    EXPORT
_pf_set_clip    EXPORT
_pf_draw        EXPORT
_pf_text_width  EXPORT
_pf_set_fixed   EXPORT
        IFDEF PF_MULTI
_pf_set_graphics EXPORT
_pf_set_colors  EXPORT
        ENDC

        SECTION code
_pf_init
        ldx     2,s
        jmp     >pf_init
_pf_set_screen
        ldx     2,s
        jmp     >pf_set_screen
_pf_line
        ldb     3,s
        jmp     >pf_line
_pf_set_font
        ldx     2,s
        jmp     >pf_set_font
_pf_set_mode
        ldb     3,s
        jmp     >pf_set_mode
_pf_set_fixed
        ldb     3,s
        jmp     >pf_set_fixed
        IFDEF PF_MULTI
_pf_set_graphics
        ldb     3,s
        jmp     >pf_set_graphics
_pf_set_colors
        lda     3,s
        ldb     #16
        mul
        lda     5,s
        anda    #15
        pshs    a
        orb     ,s+
        jmp     >pf_set_colors
        ENDC
_pf_set_clip
        ldd     2,s
        std     >pf_clip_l
        ldb     5,s
        stb     >pf_clip_t
        ldd     6,s
        std     >pf_clip_r
        ldb     9,s
        stb     >pf_clip_b
        jmp     >pf_set_clip
_pf_draw
        pshs    y
        ldd     4,s
        ldy     6,s
        ldx     8,s
        jsr     >pf_draw
        puls    y,pc
_pf_text_width
        ldx     2,s
        jmp     >pf_text_width
        ENDSECTION
