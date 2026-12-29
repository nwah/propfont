* Runs the cases at CASES on a CoCo 3 with 80 or 160 bytes a line (-DPF_COCO3), and sends
* to the Becker port what each one changed, and the text's width: see tests/run_coco3.py.
* If the count of cases is 0, it is a timing run instead.
        INCLUDE "propfont.inc"
        IFDEF STYLED
        INCLUDE "pf_style.inc"
        ENDC
start   EXPORT
CASES   equ     $3800
BECKER  equ     $FF42
* The screen, with room before and after it where nothing may be written. It takes five
* 8K blocks of the MMU, logical $6000-$FFFF; $FE00-$FEFF stays the machine's (MC3)
REGION  equ     $6000
REGEND  equ     $F800
SCREEN  equ     $6400
BLOCK   equ     $30             ; the first of them
PHYS    equ     BLOCK*1024+(SCREEN-REGION)/8    ; the screen's address / 8, for the GIME

        IFEQ    PF_COCO3-80
VRES    equ     $74             ; 640x225, 2 colors
        ELSE
VRES    equ     $7D             ; 640x225, 4 colors
        ENDC

        SECTION code
start   orcc    #$50
        lds     #$1000
        sta     $FFD9           ; 1.79 MHz
        lda     #$4C            ; CoCo 3 mode, MMU, constant $FE00 page, ROM off below
        sta     $FF90
        sta     $FFDF           ; all RAM
        clr     $FF91           ; MMU task 0
        ldx     #checkmap
        jsr     map
        lda     #$80            ; the GIME's graphics mode, to run with it set
        sta     $FF98
        lda     #VRES
        sta     $FF99
        clr     $FF9A
        clr     $FF9C
        ldd     #PHYS
        std     $FF9D
        clr     $FF9F
        ldx     #REGION         ; the pattern everywhere
fill    lbsr    getkey
filln   tfr     x,d
        eorb    key
        stb     ,x+
        cmpx    #REGEND
        beq     filled
        tfr     x,d
        tstb
        bne     filln
        bra     fill
filled  ldx     #magic
        lbsr    text4
        ldx     #SCREEN
        jsr     pf_init
        ldu     #lines          ; pf_line for a few lines
line    ldb     ,u+
        pshs    u
        jsr     pf_line
        puls    u
        sta     BECKER
        stb     BECKER
        cmpu    #linesend
        blo     line
        ldu     #CASES
        lbsr    word
        std     font
        ldb     ,u+
        stb     left
        ldx     font
        jsr     pf_set_font
        tst     left
        lbeq    timing
case    lbsr    setup
        pshs    d,x
        ldx     #drawmap
        lbsr    map
        puls    d,x
        IFDEF STYLED
        jsr     pf_draw_styled
        ELSE
        jsr     pf_draw
        ENDC
        ldx     #checkmap
        lbsr    map
        IFDEF STYLED
        ldx     textp
        jsr     pf_styled_width
        ELSE
        ldx     textp
        jsr     pf_text_width
        ENDC
        std     width
        pshs    u               ; the next case
        lbsr    scan
        puls    u
        ldd     width           ; little-endian, as on the other machines
        stb     BECKER
        sta     BECKER
        dec     left
        bne     case
        ldx     #done
        lbsr    text4
stop    bra     stop

text4   ldb     #4
t4      lda     ,x+
        sta     BECKER
        decb
        bne     t4
        rts

* key = what the low byte of X is flipped with in X's page. Destroys A, B.
getkey  tfr     x,d
        ldb     #37
        mul
        addb    #11
        stb     key
        rts

* Send each 32 bytes of the region that are not the pattern, after their address, and put
* the pattern back. Then address 0.
scan    ldx     #REGION
sc_page lbsr    getkey
sc_chunk
        tfr     x,u             ; where it starts
        ldy     #32
sc_byte tfr     x,d
        eorb    key
        cmpb    ,x+
        bne     sc_diff
        leay    -1,y
        bne     sc_byte
        bra     sc_next
sc_diff tfr     u,d
        sta     BECKER
        stb     BECKER
        tfr     u,x
        ldb     #32
sc_send lda     ,x+
        sta     BECKER
        decb
        bne     sc_send
        tfr     u,x
        ldy     #32
sc_back tfr     x,d
        eorb    key
        stb     ,x+
        leay    -1,y
        bne     sc_back
sc_next cmpx    #REGEND
        beq     sc_end
        tfr     x,d
        tstb
        bne     sc_chunk
        bra     sc_page
sc_end  clr     BECKER
        clr     BECKER
        rts

* X = 5 blocks for $6000-$FFFF
map     pshs    a,b,y
        ldy     #$FFA3
        ldb     #5
mapn    lda     ,x+
        sta     ,y+
        decb
        bne     mapn
        puls    a,b,y,pc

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
        lbsr    word
        std     pf_clip_l
        lbsr    word
        std     pf_clip_r
        ldd     ,u++
        std     pf_clip_t
        jsr     pf_set_clip
        lbsr    word
        std     x
        lbsr    word
        tfr     d,y
        stu     textp
        ldx     textp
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
        lbsr    setup
        sty     y
        ldx     #drawmap
        lbsr    map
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
        ldx     textp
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

        SECTION rodata
magic   fcc     "PF3!"
done    fcc     "DONE"
lines   fcb     0,1,2,7,8,100,191,192,200,224
linesend
* The MMU blocks of $6000-$FFFF while drawing, and while the result is read
drawmap fcb     BLOCK,BLOCK+1,BLOCK+2,BLOCK+3,BLOCK+4
checkmap fcb    BLOCK,BLOCK+1,BLOCK+2,BLOCK+3,BLOCK+4
        ENDSECTION

        SECTION rwdata
over    fcb     0
key     fcb     0
font    fdb     0
left    fcb     0
width   fdb     0
textp   fdb     0
x       fdb     0
y       fdb     0
draws   fdb     0
fields  fcb     0
        ENDSECTION
