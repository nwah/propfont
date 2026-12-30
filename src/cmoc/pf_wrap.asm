* propfont's word wrap for the CoCo. Not reentrant.

PF_WRAP_CORE equ 1
        INCLUDE "propfont.inc"
        INCLUDE "pf_wrap.inc"

pf_i_first      IMPORT
pf_i_count      IMPORT
pf_i_gwidth     IMPORT
pf_i_pitch      IMPORT
pf_wrap         EXPORT
pf_i_wrap_extra EXPORT

        SECTION bss
width   rmb     2
total   rmb     2               ; width so far
btext   rmb     2               ; where the last run of spaces starts, or 0,
bline   rmb     2               ; and its place in the buffer
room    rmb     1               ; left in the buffer
gap     rmb     1               ; not 0 in a run of spaces
some    rmb     1               ; not 0 after anything else
least   rmb     1               ; in fixed pitch: the room left when the width is full
        ENDSECTION

        SECTION code
pf_i_wrap_extra
extra   fcb     0               ; pf_wrap_styled.asm: pixels that a glyph gets wider

* X = text, U = its place in the buffer
pf_wrap pshs    u,y
        decb
        stb     >room
        sty     >width
        ldd     #0
        std     >total
        std     >btext
        std     >gap            ; and some
        lda     ,x
        bne     wr_start
        sta     ,u
        clrb
        puls    u,y,pc

wr_start
        pshs    x
        jsr     >pf_i_pitch
        puls    x
        tstb
        beq     wr_next
        addb    >extra
        lbcc    wr_fixed        ; else too wide for that

wr_next ldb     ,x
        beq     wr_end
        cmpb    #PF_NEWLINE
        beq     wr_end
        cmpb    #32
        bne     wr_copy
        tst     >gap
        bne     wr_copy
        inc     >gap
        stx     >btext
        stu     >bline
wr_copy tst     >room
        beq     wr_full
        dec     >room
        stb     ,u
        subb    >pf_i_first+1
        cmpb    >pf_i_count+1
        bhs     wr_fits
        pshs    x
        jsr     >pf_i_gwidth
        puls    x
        tstb
        beq     wr_fits
        addb    >extra
        adca    #0
        addd    >total
        std     >total
wr_fits ldb     ,x
        cmpb    #32             ; spaces can go over the edge
        beq     wr_on
        ldd     >width
        cmpd    >total
        blo     wr_full
        clr     >gap
        inc     >some
wr_on   leax    1,x
        leau    1,u
        bra     wr_next

wr_full ldd     >btext          ; back to the last spaces
        bne     wr_back
        tst     >some           ; or split the word, but take something
        bne     wr_cut
        leax    1,x
        leau    1,u
        bra     wr_cut
wr_end  tst     >gap
        beq     wr_cut
wr_back ldx     >btext
        ldu     >bline
wr_cut  clr     ,u
wr_skip ldb     ,x+
        cmpb    #32
        beq     wr_skip
        cmpb    #PF_NEWLINE
        beq     wr_rest
        leax    -1,x
wr_rest tfr     x,d
        puls    u,y,pc

* All glyphs have the same width, B: divide, and count characters instead of adding up widths
wr_fixed
        clra
        pshs    d
        lda     >room
        sta     >least
        ldd     >width
wr_divide
        subd    ,s
        blo     wr_divided
        dec     >least
        bne     wr_divide
wr_divided
        leas    2,s

wr_fnext
        ldb     ,x
        beq     wr_end
        cmpb    #PF_NEWLINE
        beq     wr_end
        cmpb    #32
        beq     wr_fspace
        lda     >room
        beq     wr_full
        deca
        sta     >room
        stb     ,u
        cmpa    >least
        blo     wr_full
        clr     >gap
        stb     >some
        leax    1,x
        leau    1,u
        bra     wr_fnext
wr_fspace                       ; spaces can go over the edge
        tst     >gap
        bne     wr_fgap
        inc     >gap
        stx     >btext
        stu     >bline
wr_fgap tst     >room
        beq     wr_full
        dec     >room
        stb     ,u+
        leax    1,x
        bra     wr_fnext
        ENDSECTION
