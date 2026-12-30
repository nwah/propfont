* Runs the cases at CASES on a CoCo 3 and sends to the Becker port what each one changed, and
* the text's width: see tests/run_coco3.py. With -DMULTI, the library is one with the CoCo 3's
* modes. If the count of cases is 0, it is a timing run instead.
        INCLUDE "propfont.inc"
        IFDEF STYLED
        INCLUDE "pf_style.inc"
        ENDC
start   EXPORT
CASES   equ     $4C00
BECKER  equ     $FF42
STACK   equ     $1600           ; the bss is below it
* The screen, with room before and after it where nothing may be written. It is in the five
* 8K blocks that are at $6000-$FFFF from the start, so what is loaded below REGION stays
REGION  equ     $6800
REGEND  equ     $FC00
SCREEN  equ     $6C00
MOVED   equ     200             ; how far pf_set_screen moves it
BLOCK   equ     $3B             ; the first of them
PHYS    equ     BLOCK*1024+(SCREEN-$6000)/8     ; the screen's address / 8, for the GIME
VRES    equ     $7E             ; 320x225, 16 colors. It does not matter to the drawing

        IFDEF MULTI
_pf_set_graphics IMPORT
_pf_set_colors  IMPORT
        ENDC

* A case's flags
BEFORE  equ     1               ; call pf_set_colors before pf_set_mode
AFTER   equ     2               ; or after it
SAME    equ     4               ; don't call pf_set_mode: it is the last case's
REFONT  equ     8               ; call pf_set_font
FROMC   equ     16              ; call pf_set_colors and pf_set_graphics as C does
NEWG    equ     32              ; call pf_set_graphics first
NOCLIP  equ     64              ; don't set the clip rectangle
* and of its byte "more"; the high 4 bits say what a timing run calls
KEEP    equ     1               ; don't call pf_set_style
MOVE    equ     2               ; pf_set_screen to SCREEN + MOVED
BACK    equ     4               ; and to SCREEN

        SECTION code
start   orcc    #$50
        lds     #STACK
        sta     $FFD9           ; 1.79 MHz
        lda     #$4C            ; CoCo 3 mode, MMU, constant $FE00 page, ROM off below
        sta     $FF90
        sta     $FFDF           ; all RAM
        clr     $FF91           ; MMU task 0
        ldx     #checkmap
        jsr     map
        lda     #$80            ; a GIME graphics mode, to run with it set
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
        lbsr    sendlines
        ldu     #CASES
        ldd     ,u++            ; the count, and whether to try the graphics modes
        sta     left
        stb     probe
        ldx     #fonts
header  lbsr    word
        std     ,x++
        cmpx    #fonts+8
        blo     header
        stu     first
        IFDEF MULTI
        tst     probe
        beq     ready
        ldu     #probes         ; pf_line in each mode, and after numbers that are ignored
probing ldb     ,u+
        pshs    u
        jsr     pf_set_graphics
        lbsr    sendlines
        puls    u
        cmpu    #probesend
        blo     probing
        ldx     #SCREEN
        jsr     pf_init         ; and start again from the other modes
ready   equ     *
        ENDC
        ldx     fonts
        jsr     pf_set_font
        ldu     first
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

* pf_line for a few lines
sendlines
        ldu     #lines
sl_line ldb     ,u+
        pshs    u
        jsr     pf_line
        puls    u
        sta     BECKER
        stb     BECKER
        cmpu    #linesend
        blo     sl_line
        rts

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

* Case at U -> everything set, D, X, Y for pf_draw, U = next case
setup   ldd     ,u++            ; mode, style
        std     dmode
        ldd     ,u++            ; flags, colors
        std     flags
        ldd     ,u++            ; graphics, more
        std     gmode
        ldb     ,u+             ; font
        aslb
        ldx     #fonts
        ldx     b,x
        stx     font
        IFDEF MULTI
        lda     flags
        bita    #NEWG
        beq     s_font
        ldb     gmode
        bita    #FROMC
        bne     s_cg
        jsr     pf_set_graphics
        bra     s_font
s_cg    lda     #$A5            ; C passes words: the high byte doesn't matter
        pshs    d
        jsr     _pf_set_graphics
        leas    2,s
        ENDC
s_font  lda     flags
        bita    #REFONT
        beq     s_first
        ldx     font
        jsr     pf_set_font
s_first equ     *
        IFDEF MULTI
        lda     flags
        bita    #BEFORE
        beq     s_mode
        lbsr    colors
        ENDC
s_mode  lda     flags
        bita    #SAME
        bne     s_after
        ldb     dmode
        jsr     pf_set_mode
s_after equ     *
        IFDEF MULTI
        lda     flags
        bita    #AFTER
        beq     s_style
        lbsr    colors
        ENDC
s_style equ     *
        IFDEF STYLED
        lda     more
        bita    #KEEP
        bne     s_move
        ldb     dstyle
        jsr     pf_set_style
        ENDC
s_move  lda     more
        bita    #MOVE
        beq     s_back
        ldx     #SCREEN+MOVED
        jsr     pf_set_screen
s_back  lda     more
        bita    #BACK
        beq     s_clip
        ldx     #SCREEN
        jsr     pf_set_screen
s_clip  lda     flags
        bita    #NOCLIP
        beq     s_set
        leau    6,u
        bra     s_at
s_set   lbsr    word
        std     pf_clip_l
        lbsr    word
        std     pf_clip_r
        ldd     ,u++
        std     pf_clip_t
        jsr     pf_set_clip
s_at    lbsr    word
        std     x
        lbsr    word
        tfr     d,y
        stu     textp
        ldx     textp
skip    tst     ,u+
        bne     skip
        ldd     x
        rts

        IFDEF MULTI
colors  lda     flags
        bita    #FROMC
        bne     c_call
        ldb     color
        jmp     pf_set_colors
c_call  lda     #$A5
        ldb     color
        pshs    d               ; the background: B's low bits
        lsrb
        lsrb
        lsrb
        lsrb
        pshs    d               ; the text
        jsr     _pf_set_colors
        leas    4,s
        rts
        ENDC

* Draw one case for 256 fields, and send how many times that worked: 3 bytes, the high one
* first. Counts fields in the field sync interrupt. The case can ask for other routines than
* pf_draw to be called: see operations.
timing  ldd     #irq
        std     $010D
        lda     #$7E
        sta     $010C
        lbsr    setup
        sty     y
        ldb     more
        lsrb
        lsrb
        lsrb
        lsrb
        aslb
        ldx     #operations
        ldx     b,x
        stx     op+1
        ldx     #drawmap
        lbsr    map
        ldd     #0
        std     draws
        clr     drawshi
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
op      jsr     >0
        ldd     draws
        addd    #1
        std     draws
        bne     counted
        inc     drawshi
counted tst     over
        beq     again
        lda     drawshi
        sta     BECKER
        ldd     draws
        sta     BECKER
        stb     BECKER
        lbra    stop
irq     lda     $FF02
        inc     >fields
        bne     irqend
        inc     >over
irqend  rti

nothing rts
restart ldx     #SCREEN
        jmp     pf_init
        IFDEF MULTI
recolor ldb     color
        jmp     pf_set_colors
regraph ldb     gmode
        jmp     pf_set_graphics
        ENDC
        ENDSECTION

        SECTION rodata
magic   fcc     "PF3!"
done    fcc     "DONE"
lines   fcb     0,1,2,7,8,100,191,192,200,224
linesend
* What a timing run can call
        IFDEF STYLED
operations fdb  pf_draw_styled,nothing,restart
        ELSE
operations fdb  pf_draw,nothing,restart
        ENDC
        IFDEF MULTI
        fdb     recolor,regraph
probes  fcb     0,1,2,3,4,5,9,128,255
probesend
        ENDC
* The MMU blocks of $6000-$FFFF while drawing, and while the result is read
drawmap fcb     BLOCK,BLOCK+1,BLOCK+2,BLOCK+3,BLOCK+4
checkmap fcb    BLOCK,BLOCK+1,BLOCK+2,BLOCK+3,BLOCK+4
        ENDSECTION

        SECTION rwdata
over    fcb     0
key     fcb     0
fonts   fdb     0,0,0,0
font    fdb     0
first   fdb     0
left    fcb     0
probe   fcb     0
width   fdb     0
textp   fdb     0
x       fdb     0
y       fdb     0
draws   fdb     0
drawshi fcb     0
dmode   fcb     0
dstyle  fcb     0
flags   fcb     0
color   fcb     0               ; after flags
gmode   fcb     0
more    fcb     0               ; after gmode
fields  fcb     0
        ENDSECTION
