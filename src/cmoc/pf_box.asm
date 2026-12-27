* Wrapped text in a box, for the CoCo: pf_wrap and pf_draw for each line that fits.
* Self-modifying: must run from RAM. Not reentrant.

PF_BOX_CORE equ 1
        INCLUDE "propfont.inc"
        INCLUDE "pf_wrap.inc"

pf_i_height     IMPORT
pf_draw_box     EXPORT
pf_box_w        EXPORT
pf_box_h        EXPORT
pf_box_step     EXPORT
pf_lines        EXPORT
_pf_lines       EXPORT
pf_i_box_wrap   EXPORT
pf_i_box_draw   EXPORT

SIZE    equ     128

        SECTION bss
pf_box_w rmb    2
pf_box_h rmb    1
pf_box_step rmb 1
pf_lines
_pf_lines rmb   1
left    rmb     2
top     rmb     2
step    rmb     1
line    rmb     SIZE
        ENDSECTION

        SECTION code
pf_draw_box
        pshs    u,y
        std     >left
        sty     >top
        ldb     >pf_box_step
        bne     bx_step
        ldb     >pf_i_height
bx_step stb     >step
        clr     >pf_lines
bx_next ldb     ,x              ; X = the rest of the text
        beq     bx_all
        ldb     >pf_box_h
        cmpb    >pf_i_height
        blo     bx_full
        ldu     #line
        ldy     >pf_box_w
        ldb     #SIZE
pf_i_box_wrap                   ; + 1: pf_box_styled.asm changes these two
        jsr     >pf_wrap
        tfr     d,u
        ldd     >left
        ldy     >top
        ldx     #line
pf_i_box_draw
        jsr     >pf_draw
        inc     >pf_lines
        clra
        ldb     >step
        addd    >top
        std     >top
        ldb     >pf_box_h
        subb    >step
        bhs     bx_room
        clrb
bx_room stb     >pf_box_h
        tfr     u,x
        bra     bx_next
bx_full tfr     x,d
        puls    u,y,pc
bx_all  clra
        puls    u,y,pc
        ENDSECTION
