* Runs the cases at CASES, and sends the screen and the text's width to the Becker port
* after each. If the first word is 0, it is a timing run instead: see tests/run_coco.py.
        INCLUDE "propfont.inc"
        IFDEF STYLED
        INCLUDE "pf_style.inc"
        ENDC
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
        bsr     word
        std     font
        ldb     ,u+
        stb     left
        ldx     font
        jsr     pf_set_font
        tst     left
        beq     timing
case    bsr     setup
        IFDEF STYLED
        jsr     pf_draw_styled
        ldx     text
        jsr     pf_styled_width
        ELSE
        jsr     pf_draw
        ldx     text
        jsr     pf_text_width
        ENDC
        std     width
        ldx     #SCREEN
send    lda     ,x+
        sta     BECKER
        cmpx    #SCREEN+6144
        blo     send
        ldd     width           ; little-endian, as on the other machines
        stb     BECKER
        sta     BECKER
        dec     left
        bne     case
stop    bra     stop

word    ldb     ,u+
        lda     ,u+
        rts

* Case at U -> clip and mode set, D, X, Y for pf_draw, U = next case
setup   ldb     ,u+
        IFDEF STYLED
        pshs    b
        ldb     ,u
        jsr     pf_set_style
        puls    b
        ENDC
        leau    1,u
        jsr     pf_set_mode
        bsr     word
        std     pf_clip_l
        bsr     word
        std     pf_clip_r
        ldd     ,u++
        std     pf_clip_t
        jsr     pf_set_clip
        bsr     word
        std     x
        bsr     word
        tfr     d,y
        stu     text
        ldx     text
skip    tst     ,u+
        bne     skip
        ldd     x
        rts

* Draw one case for 256 fields, and send how many times that worked: high, low.
* Counts fields in the field sync interrupt.
timing  ldd     #irq
        std     $010D
        lda     #$7E
        sta     $010C
        bsr     setup
        sty     y
        ldd     #0
        std     draws
        lda     $FF01           ; no line interrupts
        anda    #$FE
        sta     $FF01
        lda     $FF03
        ora     #1
        sta     $FF03
        lda     $FF02
        clr     fields
        andcc   #$EF
sync    tst     fields
        beq     sync
        clr     fields
again   ldd     x
        ldy     y
        ldx     text
        IFDEF STYLED
        jsr     pf_draw_styled
        ELSE
        jsr     pf_draw
        ENDC
        ldd     draws
        addd    #1
        std     draws
        tst     over
        beq     again
        ldd     draws
        sta     BECKER
        stb     BECKER
        lbra    stop
irq     lda     $FF02
        inc     >fields
        bne     irqend
        inc     >over
irqend  rti
        ENDSECTION

        SECTION rwdata
over    fcb     0
font    fdb     0
left    fcb     0
width   fdb     0
text    fdb     0
x       fdb     0
y       fdb     0
draws   fdb     0
fields  fcb     0
        ENDSECTION
