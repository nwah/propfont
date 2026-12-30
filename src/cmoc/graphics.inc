* The CoCo 3's modes, for propfont.asm: pf_set_graphics switches between these and PMODE 4.
* In color, the 8 pixels of a column are cbytes = 2 or 4 bytes. Tables turn a byte of out[] into
* those, a page for each:
*   keep  the bits that stay when only the text's pixels are drawn
*   ink   the byte in the text's and the background's color
* They start at CPAGE pages after the direct page, and have byte n at n ^ $80, as A is signed
* in LDB A,X.

tint    equ     55              ; PF_OR, PF_ERASE: the color. PF_XOR: the bits not to flip
tabl    equ     56              ; the first two tables for the mode, + $80
tabr    equ     58
kept    equ     60              ; a keep table, + $80
edge    equ     62              ; the bits to draw in a byte at an edge
bytes   equ     63

        SECTION bss
mode    rmb     1
rowsize rmb     1               ; bytes of entries for a mode's routines
group   rmb     2               ; where the graphics mode's start
cbytes  rmb     1               ; bytes a column
        IFDEF COLOR
across  rmb     1               ; pixels in a byte
wide16  rmb     1               ; not 0: 4 bits a pixel
pixel   rmb     1               ; a pixel's bits
each    rmb     1               ; a color times this is a byte of it
text    rmb     1               ; colors, in every pixel of a byte
paper   rmb     1
flip    rmb     1               ; the bits that differ
todo    rmb     1
tabofs  rmb     2               ; from the keep tables to the mode's
        ENDC
        ENDSECTION

        SECTION code
* B = the mode, 0-4: draw in it from now on, in color 1 on 0. Clips to its whole screen
pf_set_graphics
        cmpb    #4
        bhi     sg_none
        lda     #SG_SIZE
        mul
        addd    #graphics
        pshs    u
        tfr     d,u
        lda     ,u              ; bytes a line
        bne     sg_set
        puls    u               ; not in this library
sg_none rts
sg_set  sta     >pf_line+1
        sta     >dr_line+1
        IFDEF MONO
        sta     >ma_line+3
        ENDC
        IFDEF COLOR
        sta     >mc_line+3
        ENDC
        ldb     1,u
        stb     >cbytes
        orb     #$20            ; for leay n,y
        stb     >crossed+1
        ldd     2,u
        std     >pf_clip_r
        ldd     4,u
        std     >group
        ldd     6,u
        std     >ma_kind+1
        lda     8,u
        sta     >rowsize
        ldd     #0
        std     >pf_clip_l
        sta     >pf_clip_t
        ldb     #PF_SCREEN_HEIGHT
        stb     >pf_clip_b
        IFDEF COLOR
        lda     >cbytes
        cmpa    #2
        blo     sg_mono
        bhi     sg_16
        ldd     #$0400          ; 4 pixels in a byte
        ldx     #$0355
        bra     sg_4
sg_16   ldd     #$0201
        ldx     #$0F11
sg_4    std     >across
        stx     >pixel
        lda     #$20            ; bra
        tstb
        beq     sg_half
        inca                    ; brn
sg_half sta     >fl_half
        jsr     >color_setup
sg_mono equ     *
        ENDC
        jsr     >pf_set_clip
        ldb     >mode
        puls    u
        jmp     >pf_set_mode

        IFNDEF COLOR
pf_set_colors
        rts
        ELSE
* ---------------------------------------------------------------- color

* A full column, through out[]
cc_cross jsr    >0
        bra     flush
cc_zero jsr     >0
flush   ldx     <tabl
        ldu     <tabr
fl_one  jsr     >0
fl_half bra     fl_done         ; or brn, for the other 4 pixels
        leay    2,y
        leax    512,x
        leau    512,u
fl_two  jsr     >0
        leay    -2,y
fl_done jmp     >crossed

INK     equ     4*256           ; from the keep tables to the ink ones

EIGHT   MACRO                   ; D to 8 places from U + {1}, {2} apart
        std     {1},u
        std     {1}+{2},u
        std     {1}+2*{2},u
        std     {1}+3*{2},u
        std     {1}+4*{2},u
        std     {1}+5*{2},u
        std     {1}+6*{2},u
        std     {1}+7*{2},u
        ENDM

* Build the tables that don't depend on the colors, and start with color 1 on 0
color_setup
        pshs    dp
        lda     >dpage
        tfr     a,dp
        clr     <left           ; the byte
cs_byte lda     >dpage
        adda    #CPAGE
        ldb     <left
        stb     <mask
        eorb    #$80
        tfr     d,u
        lda     >cbytes
        sta     <bytes
cs_part lda     >across
cs_bit  lslb
        lslb
        tst     >wide16
        beq     cs_pixel
        lslb
        lslb
cs_pixel
        asl     <mask
        bcs     cs_text
        orb     >pixel          ; no text here: the screen's bits stay
cs_text deca
        bne     cs_bit
        stb     ,u
        leau    256,u
        dec     <bytes
        bne     cs_part
        inc     <left
        bne     cs_byte
        puls    dp
        ldb     #$10

* B = the text's color * 16 + the background's
pf_set_colors
        lda     >cbytes
        cmpa    #2
        lblo    sg_none         ; 2 colors: no tables to make
        pshs    u
        tfr     b,a
        anda    >pixel
        lsrb
        lsrb
        lsrb
        lsrb
        andb    >pixel
        pshs    a
        lda     >each
        mul
        stb     >text
        puls    a
        ldb     >each
        mul
        stb     >paper
        eorb    >text
        stb     >flip

        lda     >dpage          ; ink = keep & (paper ^ text) ^ text
        adda    #CPAGE
        clrb
        tfr     d,u
        lda     >cbytes
        asla
        asla
        asla
        sta     >todo
sc_run  lda     ,u              ; the first half of the tables has runs of 16
        anda    >flip
        eora    >text
        tfr     a,b
        EIGHT   INK,2
        leau    16,u
        dec     >todo
        bne     sc_run
        lda     >cbytes
        lsra
sc_page pshs    a
        lda     #8
        sta     >todo
sc_two  ldd     ,u              ; the others repeat after 16
        anda    >flip
        andb    >flip
        eora    >text
        eorb    >text
        EIGHT   INK,16
        EIGHT   INK+128,16
        leau    2,u
        dec     >todo
        bne     sc_two
        leau    240,u
        puls    a
        deca
        bne     sc_page
        puls    u

set_tint                        ; for the mode, and its tables
        pshs    dp
        lda     >dpage
        tfr     a,dp
        adda    #CPAGE
        ldb     #$80
        tfr     d,x
        ldd     #0
        std     >tabofs
        lda     >text
        ldb     >mode
        beq     st_set          ; PF_OR
        cmpb    #PF_XOR
        beq     st_xor
        cmpb    #PF_ERASE
        beq     st_era
        ldd     #INK
        std     >tabofs
        leax    d,x
        bra     st_tabs
st_xor  eora    >paper
        coma
        bra     st_set
st_era  lda     >paper
st_set  sta     <tint
st_tabs stx     <tabl
        leax    256,x
        stx     <tabr
        puls    dp,pc

* Draw X[] at column Y, only the pixels in mask: a byte across at a time
masked_color
        pshs    y
        leay    -BIAS,y
        lda     >dpage
        adda    #CPAGE
        ldb     #$80
        std     <kept
        lda     >cbytes
        sta     <bytes
mc_byte ldu     <kept
        inc     <kept
        lda     <mask
        lda     a,u
        coma
        sta     <edge
        ldd     >tabofs
        leau    d,u
        lda     <rows
        sta     <left
        pshs    x,y
mc_row  lda     ,x+
mc_op   jsr     >0              ; set by pf_set_mode
        eorb    ,y              ; bits outside the edge stay as they are
        andb    <edge
        eorb    ,y
        stb     ,y
mc_line leay    >STRIDE,y       ; a word, as in ma_line
        dec     <left
        bne     mc_row
        puls    x,y
        leay    1,y
        dec     <bytes
        bne     mc_byte
        puls    y,pc

op_or   ldb     ,y              ; A = 8 pixels -> B = the byte for the screen
        eorb    <tint
        andb    a,u
        eorb    <tint
        rts
op_inv  coma
op_copy ldb     a,u
        rts
op_xor  ldb     a,u
        orb     <tint
        comb
        eorb    ,y
        rts

* A row of out[] to the screen, 2 bytes across. X and U = their tables
FL_COPY MACRO
        lda     <out+{1}
        ldb     a,u
        lda     a,x
        std     {1}*STRIDE-BIAS,y
        ENDM
FL_INV  MACRO
        lda     <out+{1}
        coma
        ldb     a,u
        lda     a,x
        std     {1}*STRIDE-BIAS,y
        ENDM
FL_OR   MACRO                   ; PF_ERASE too, in the other color
        lda     <out+{1}
        beq     {2}o{1}x
        ldb     {1}*STRIDE-BIAS,y
        eorb    <tint
        andb    a,x
        eorb    <tint
        stb     {1}*STRIDE-BIAS,y
        ldb     {1}*STRIDE-BIAS+1,y
        eorb    <tint
        andb    a,u
        eorb    <tint
        stb     {1}*STRIDE-BIAS+1,y
{2}o{1}x  equ     *
        ENDM
FL_XOR  MACRO
        lda     <out+{1}
        beq     {2}x{1}x
        ldb     a,x
        orb     <tint
        comb
        eorb    {1}*STRIDE-BIAS,y
        stb     {1}*STRIDE-BIAS,y
        ldb     a,u
        orb     <tint
        comb
        eorb    {1}*STRIDE-BIAS+1,y
        stb     {1}*STRIDE-BIAS+1,y
{2}x{1}x  equ     *
        ENDM

* A mode's routines for a full column, for lines of STRIDE bytes. {1} starts their labels
FLUSHES MACRO
        UNROLL  {1}fo_,FL_OR,{1}
        rts
        UNROLL  {1}fc_,FL_COPY,{1}
        rts
        UNROLL  {1}fi_,FL_INV,{1}
        rts
        UNROLL  {1}fx_,FL_XOR,{1}
        rts
        ENDM
        IFDEF COLOR80
STRIDE  set     80
        FLUSHES c
        ENDC
        IFDEF COLOR160
STRIDE  set     160
        FLUSHES d
        ENDC
        ENDC

        ENDSECTION

        SECTION rodata
        IFDEF COLOR
COLORS  MACRO                   ; in PF_* order
        ENTRY   {1}fo_
        ENTRY   {1}fc_
        ENTRY   {1}fi_
        ENTRY   {1}fx_
        ENTRY   {1}fo_
        ENDM
color_ops fdb   op_or,op_copy,op_inv,op_xor,op_or
        ENDC
* For each mode: bytes a line (0: not in this library), bytes a column, pixels a line, where its
* routines are in entries, what draws at an edge, and the size of a mode's routines in entries
SG_SIZE equ     9
graphics
        IFDEF PF_PMODE4
        fcb     32,1
        fdb     256,128,ma_mono
        fcb     64
        ELSE
        fcb     0,0,0,0,0,0,0,0,0
        ENDC
        IFDEF PF_HSCREEN1
        fcb     80,2
        fdb     320,entries_c-entries,masked_color
        fcb     32
        ELSE
        fcb     0,0,0,0,0,0,0,0,0
        ENDC
        IFDEF PF_HSCREEN2
        fcb     160,4
        fdb     320,entries_d-entries,masked_color
        fcb     32
        ELSE
        fcb     0,0,0,0,0,0,0,0,0
        ENDC
        IFDEF PF_HSCREEN3
        fcb     80,1
        fdb     640,entries_b-entries,ma_mono
        fcb     64
        ELSE
        fcb     0,0,0,0,0,0,0,0,0
        ENDC
        IFDEF PF_HSCREEN4
        fcb     160,2
        fdb     640,entries_d-entries,masked_color
        fcb     32
        ELSE
        fcb     0,0,0,0,0,0,0,0,0
        ENDC
        ENDSECTION
