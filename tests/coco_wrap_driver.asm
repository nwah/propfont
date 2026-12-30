* Runs the cases at CASES, with the output to the Becker port: see tests/run_wrap.py. With
* BOX, for pf_draw_box.
        INCLUDE "propfont.inc"
        INCLUDE "pf_style.inc"
        INCLUDE "pf_wrap.inc"
start   EXPORT
CASES   equ     $5E00
SCREEN  equ     $0E00
BECKER  equ     $FF42

        SECTION code
start   orcc    #$50
        lds     #$0DF0
        ldx     #SCREEN         ; the pattern of run_msx.initial()
fill    tfr     x,d
        subd    #SCREEN
        pshs    a
        lda     #37
        mul
        lda     ,s
        stb     ,s
        ldb     #11
        mul
        addb    ,s+
        addb    #5
        stb     ,x+
        cmpx    #SCREEN+6144
        blo     fill
        ldx     #SCREEN
        jsr     pf_init
        IFDEF SETFIXED
        ldb     #1
        jsr     pf_set_fixed
        ENDC
        ldu     #CASES
        lbsr    word
        tfr     d,x
        ldb     ,u+
        stb     left
        jsr     pf_set_font
case
        IFDEF BOX
        ldb     ,u+
        jsr     pf_set_mode
        lbsr    word
        std     x
        lbsr    word
        std     y
        lbsr    word
        std     pf_box_w
        ldd     ,u++
        sta     pf_box_h
        stb     pf_box_step
        ELSE
        ldb     ,u+
        stb     size
        lbsr    word
        std     width
        ENDC
        ldb     ,u+
        stb     style
        andb    #63
        jsr     pf_set_style
        stu     from
        stu     text
again
        IFDEF BOX
        ldd     x
        ldy     y
        ldx     text
        tst     style
        bmi     plain
        jsr     pf_draw_box_styled
        bra     drawn
plain   jsr     pf_draw_box
        ELSE
        ldu     #line
        clra
        ldb     size
        leax    d,u
        lda     #$A5
        sta     ,x
        ldy     width
        ldx     text
        ldb     size
        tst     style
        bmi     plain
        jsr     pf_wrap_styled
        bra     drawn
plain   jsr     pf_wrap
        ENDC
drawn   std     text
        beq     none
        subd    from
        bra     offset
none    ldd     #$FFFF
offset  stb     BECKER
        sta     BECKER
        IFDEF BOX
        lda     pf_lines
        sta     BECKER
        ldx     #SCREEN
dump    lda     ,x+
        sta     BECKER
        cmpx    #SCREEN+6144
        blo     dump
        ELSE
        ldx     #line
dump    lda     ,x+
        sta     BECKER
        bne     dump
        ldx     #line
        clra
        ldb     size
        leax    d,x
        lda     ,x
        sta     BECKER
        ldd     text
        bne     again
        ENDC
        ldu     from
skip    lda     ,u+
        bne     skip
        dec     left
        lbne    case
stop    bra     stop

word    ldb     ,u+
        lda     ,u+
        rts
        ENDSECTION

        SECTION rwdata
left    fcb     0
size    fcb     0
width   fdb     0
style   fcb     0
from    fdb     0
text    fdb     0
x       fdb     0
y       fdb     0
        ENDSECTION
        SECTION bss
line    rmb     256
        ENDSECTION
