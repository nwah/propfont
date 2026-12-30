* propfont core for the 6809 and the CoCo's PMODE 4 screen: 32 bytes a line, 8 pixels in
* a byte, the leftmost in bit 7. Self-modifying: must run from RAM. Not reentrant.
* Assembled with -DPF_ALL, it also draws in the CoCo 3's modes, chosen at run time by
* pf_set_graphics: see modes.inc.
*
* Text is drawn a string at a time. cur[] holds the unfinished screen byte of each row;
* a byte goes to the screen once, when it is full. To complete it, a glyph byte is
* multiplied by 2^(8-shift): A is the part for this screen byte, B what is left for the
* next one. A glyph that ends inside the byte only needs the first part, and gets it
* from a table, which is quicker. Assembled with -DPF_TABLES=0, there are no tables, and
* it is multiplied too: 1.75K less memory.
* Rows are unrolled from 15 down to 0 and entered at the number of visible rows: row 0
* is the first one inside the clip rectangle, not always the glyph's first.
*
* During pf_draw: U = glyph, Y = screen byte of row 0, plus BIAS

PF_CORE equ     1
        INCLUDE "propfont.inc"

        IFNDEF  PF_TABLES
PF_TABLES equ   2               ; K of shift tables, rounded up: 2 or 0
        ENDC

        INCLUDE "modes.inc"
STRIDE  set     32
BIAS    equ 128                 ; makes the offsets of the first rows fit in 8 bits: 0-7 of 32

* The direct page. The 7 pages after it are the tables: page n has byte >> n, at
* byte ^ $80, as B is signed in LDA B,X.
cur     equ 0                   ; 16 bytes each
out     equ 16
str     equ 32
xpos    equ 34
ypos    equ 36
gbase   equ 38                  ; first visible row of glyph 0
now     equ 40                  ; the current shift's table, + $80
page    equ 42                  ; this page
shift   equ 43
nshift  equ 44                  ; the shift after this glyph
mult    equ 45                  ; 2^(8-shift)
run     equ 46                  ; screen bytes to go before one that needs a mask
col     equ 47                  ; column at Y; wrong while run > 0
lcol    equ 48                  ; first column drawn, and its mask
lmask   equ 49
mask    equ 50
rows    equ 51                  ; visible ones
top     equ 52                  ; the first of them
piece   equ 53                  ; next piece of a wide glyph
left    equ 54
* modes.inc has 55-63
* The optional pf_style.asm uses the rest of this page, from 64
        IFNE    PF_TABLES
CPAGE   equ 8                   ; the page of the color tables, if any
        ELSE
CPAGE   equ 1
        ENDC
WORK    equ (CPAGE+CPAGES)*256

pf_init         EXPORT
pf_set_screen   EXPORT
pf_line         EXPORT
pf_set_font     EXPORT
pf_set_mode     EXPORT
pf_set_clip     EXPORT
pf_draw         EXPORT
pf_text_width   EXPORT
pf_set_fixed    EXPORT
        IFDEF PF_MULTI
pf_set_graphics EXPORT
pf_set_colors   EXPORT
        ENDC
pf_clip_l       EXPORT
pf_clip_r       EXPORT
pf_clip_t       EXPORT
pf_clip_b       EXPORT

* What pf_style.asm and pf_wrap.asm need to know
pf_i_gwidth     EXPORT
pf_i_pitch      EXPORT
pf_i_height     EXPORT
pf_i_dpage      EXPORT
pf_i_glyphs     EXPORT
pf_i_first      EXPORT
pf_i_count      EXPORT
pf_i_widths     EXPORT
pf_i_endmask    EXPORT
pf_i_ghin       EXPORT
pf_i_ghcr       EXPORT

        SECTION bss
pf_clip_l rmb   2
pf_clip_r rmb   2
pf_clip_t rmb   1
pf_clip_b rmb   1
screen  rmb     2
pf_i_glyphs
glyphs  rmb     2               ; the font's glyph data
pf_i_height
height  rmb     1
modeofs rmb     2               ; the mode's part of entries
rcol    rmb     1               ; last column of the clip rectangle, and its mask
rmask   rmb     1
fixed   rmb     1               ; not 0: all glyphs have the same width
pf_i_dpage
dpage   rmb     1               ; page of the direct page
work    rmb     WORK+255        ; used from the first page boundary
        ENDSECTION

        SECTION code

* ---------------------------------------------------------------- setup

pf_init pshs    u,dp
        stx     >screen
        ldd     #work+255
        sta     >dpage
        tfr     a,dp
        sta     <page
        IFNE    PF_TABLES
        ldb     #$80
        stb     <now+1
        inca
        clrb
        tfr     d,u
in_one  tfr     b,a             ; byte >> 1
        eora    #$80
        lsra
        sta     ,u+
        incb
        bne     in_one
        ldx     #6*256          ; each next page is one more shift
in_more lda     -256,u
        lsra
        sta     ,u+
        leax    -1,x
        bne     in_more
        ENDC

        clr     >count+1        ; no font
        clr     >fixed
        IFDEF PF_MULTI
        ldb     #PF_COPY
        stb     >mode
        ldb     #PF_START
        jsr     >pf_set_graphics
        ELSE
        ldd     #0
        std     >pf_clip_l
        sta     >pf_clip_t
        ldd     #PF_SCREEN_WIDTH
        std     >pf_clip_r
        ldb     #PF_SCREEN_HEIGHT
        stb     >pf_clip_b
        bsr     pf_set_clip
        ldb     #PF_COPY
        bsr     pf_set_mode
        ENDC
        puls    u,dp,pc

pf_set_screen
        stx     >screen
        rts

pf_line lda     #STRIDE         ; the operand is set by pf_set_graphics
        mul
        addd    >screen
        rts

pf_set_clip
        ldd     >pf_clip_l      ; an empty rectangle draws nothing
        cmpd    >pf_clip_r
        blo     sc_ok
        clr     >pf_clip_t
        clr     >pf_clip_b
        rts
sc_ok   ldd     >pf_clip_r
        subd    #1
        IFDEF PF_MULTI
        pshs    b
        bsr     column
        stb     >rcol
        puls    b
        ELSE
        tfr     b,a
        lsra
        lsra
        lsra
        sta     >rcol
        ENDC
        andb    #7
        ldx     #endmask+1
        ldb     b,x
        stb     >rmask
        rts

        IFDEF PF_MULTI
column  lsra                    ; D = x -> B = its column
        rorb
        lsra
        rorb
        lsra
        rorb
        rts
        ENDC

        IFDEF PF_MULTI
pf_set_mode
        stb     >mode
        lda     >rowsize        ; its routines, of 16 rows
        mul
        addd    >group          ; after the others
        std     >modeofs
        IFDEF MONO
        ldb     >mode
        ldx     #ops
        abx
        abx
        abx
        ldd     ,x
        std     >ma_op
        lda     2,x
        sta     >ma_op+2
        ENDC
        IFDEF COLOR
        ldb     >mode
        ldx     #color_ops
        abx
        abx
        ldd     ,x
        std     >mc_op+1
        jmp     >set_tint
        ELSE
        rts
        ENDC
        ELSE
pf_set_mode
        pshs    b
        lda     #64             ; two routines of 16 rows a mode
        mul
        addd    #128            ; after those that all modes use
        std     >modeofs
        puls    b
        ldx     #ops
        abx
        abx
        abx
        ldd     ,x
        std     >ma_op
        lda     2,x
        sta     >ma_op+2
        rts
        ENDC

pf_set_font
        pshs    u
        tfr     x,u
        leax    4,u             ; past the header: widths
        lda     1,u
        sta     >first+1
        ldb     2,u
        stb     >count+1
        lda     ,u
        bpl     sf_narrow
        anda    #$7F            ; wide variant: a fifth byte, the extra pieces
        addb    ,x+
sf_narrow
        sta     >height
        sta     >ghin+1
        sta     >ghcr+1
        stx     >widths+1
        abx                     ; the glyphs follow the widths
        stx     >glyphs
        puls    u,pc

* ---------------------------------------------------------------- measure

pf_set_fixed
        stb     >fixed
        rts

* B = the width of all glyphs, that of the space; or 0 if they can differ, or there is no space
* to tell. Destroys A and X.
pf_i_pitch
pitch   ldb     >fixed
        beq     pi_done
        ldb     #32
        subb    >first+1
        cmpb    >count+1
        blo     gwidth
        clrb
pi_done rts

pf_text_width
        pshs    x
        bsr     pitch
        puls    x
        tstb
        bne     tw_fixed
        pshs    u,y
        tfr     x,u
        ldy     #0
tw_next ldb     ,u+
        beq     tw_done
        subb    >first+1
        cmpb    >count+1
        bhs     tw_next
        bsr     gwidth
        leay    d,y
        bra     tw_next
tw_done tfr     y,d
        puls    u,y,pc

tw_fixed
        pshs    b,x             ; the length times B
tw_count
        lda     ,x+
        bne     tw_count
        leax    -1,x
        tfr     x,d
        subd    1,s
        std     1,s
        ldb     ,s
        mul                     ; its high byte's part
        pshs    b
        lda     3,s
        ldb     1,s
        mul
        adda    ,s
        leas    4,s
        rts

* B = glyph -> D = its whole width. Destroys X.
pf_i_gwidth
gwidth  ldx     >widths+1
        abx
        ldb     ,x
        bmi     gw_wide
        clra
        rts
gw_wide clra                    ; 8 pixels for each piece but the last
gw_more adda    #8
        andb    #$7F
        subb    #8
        addb    >count+1
        ldx     >widths+1
        abx
        ldb     ,x
        bmi     gw_more
        pshs    a
        addb    ,s+
        clra
        rts

* ---------------------------------------------------------------- draw

pf_draw pshs    u,y,dp
        pshs    a
        lda     >dpage
        tfr     a,dp
        puls    a
        std     <xpos
        sty     <ypos
        stx     <str

* The visible rows
        ldb     >pf_clip_t
        clra
        subd    <ypos
        bge     dr_top
        ldd     #0
dr_top  tsta
        bne     dr_ret
        cmpb    >height
        bhs     dr_ret
        stb     <top
        ldb     >pf_clip_b
        clra
        subd    <ypos
        ble     dr_ret
        tsta
        bne     dr_tall
        cmpb    >height
        bls     dr_rows
dr_tall ldb     >height
dr_rows subb    <top
        bhi     dr_skip
dr_ret  puls    u,y,dp,pc

* Whole glyphs left of the clip rectangle
dr_skip stb     <rows
sk_next ldd     <xpos
        cmpd    >pf_clip_l
        bge     dr_start
        ldx     <str
        ldb     ,x+
        beq     dr_ret
        stx     <str
        subb    >first+1
        cmpb    >count+1
        bhs     sk_next
        bsr     gwidth
        addd    <xpos
        cmpd    >pf_clip_l
        bgt     sk_back         ; reaches into the rectangle
        std     <xpos
        bra     sk_next
sk_back ldx     <str
        leax    -1,x
        stx     <str

dr_start
        ldd     <xpos           ; all of it right of the rectangle?
        cmpd    >pf_clip_r
        bge     dr_ret
        cmpd    >pf_clip_l      ; the left edge: the text's or the rectangle's
        bge     dr_edge
        ldd     >pf_clip_l
dr_edge
        IFDEF PF_MULTI
        pshs    b
        jsr     >column
        stb     <lcol
        puls    b
        ELSE
        tfr     b,a
        lsra
        lsra
        lsra
        sta     <lcol
        ENDC
        andb    #7
        ldx     #startmask
        ldb     b,x
        stb     <lmask

        ldb     <rows           ; point the jumps at the first row to draw
        decb
        aslb
        ldx     #entries
        abx
        ldd     ,x
        std     >toin+1
        ldd     32,x
        std     >toin0+1
        ldd     64,x
        std     >toout+1
        ldd     96,x
        std     >toout0+1
        IFDEF COLOR
        lda     >cbytes
        cmpa    #1
        beq     dr_mono
        ldd     96,x
        std     >cc_zero+1
        ldd     64,x
        std     >cc_cross+1
        ldd     >modeofs
        leax    d,x
        ldd     ,x
        std     >fl_one+1
        std     >fl_two+1
        ldd     #cc_cross
        std     >tocr+1
        ldd     #cc_zero
        std     >tocr0+1
        bra     dr_jumps
dr_mono equ     *
        ENDC
        ldd     >modeofs
        leax    d,x
        ldd     ,x
        std     >tocr+1
        ldd     32,x
        std     >tocr0+1
dr_jumps
        ldd     #advance
        std     >crossed+3

        ldb     <ypos+1         ; Y = its screen byte
        addb    <top
dr_line lda     #STRIDE         ; as in pf_line
        mul
        addd    >screen
        addd    #BIAS
        tfr     d,y
        ldd     <xpos
        andb    #7
        stb     <nshift
        ldb     <xpos+1
        asra
        rorb
        asra
        rorb
        asra
        rorb
        IFDEF PF_MULTI
        stb     <col
        IFDEF COLOR
        pshs    a
        lda     >cbytes         ; 1, 2 or 4
        cmpa    #2
        puls    a
        blo     dr_one
        beq     dr_two
        aslb
        rola
dr_two  aslb
        rola
dr_one  equ     *
        ENDC
        leay    d,y
        ELSE
        stb     <col
        leay    b,y
        ENDC

        ldb     <top
        clra
        addd    >glyphs
        std     <gbase
        ldd     #0
        std     <cur
        std     <cur+2
        std     <cur+4
        std     <cur+6
        std     <cur+8
        std     <cur+10
        std     <cur+12
        std     <cur+14
        sta     <run            ; the first byte may need a mask

        bra     advance

finish  ldb     <shift          ; what is left in cur[]
        beq     ed_end
        ldx     #endmask
        ldb     b,x
        pshs    b
        lda     <page
        ldb     #cur
        tfr     d,x
        puls    b
        tst     <run            ; is col right?
        beq     fi_draw
        lda     <col
        suba    <run
        sta     <col
fi_draw lbsr    masked
ed_end  puls    u,y,dp,pc

* ---- the loop over the string. At shift 0, cur[] is not used and can hold anything.
advance ldb     <nshift
        stb     <shift
        IFNE    PF_TABLES
        addb    <page
        stb     <now
        ELSE
        ldx     #powers
        ldb     b,x
        stb     <mult
        ENDC
next    ldx     <str
        ldb     ,x+
        beq     finish
        stx     <str
pf_i_first                      ; + 1: the operand
first   subb    #0              ; these operands are set by pf_set_font
pf_i_count
count   cmpb    #0
        bhs     next
pf_i_widths
widths  ldx     #0
        abx
        lda     ,x
        adda    <shift
        cmpa    #8
        bhs     cross
        sta     <nshift         ; the glyph ends in this byte
pf_i_ghin
ghin    lda     #0
        mul
        addd    <gbase
        tfr     d,u
        ldb     <shift
        beq     toin0
        IFNE    PF_TABLES
        ldx     <now
        ENDC
toin    jmp     >0
toin0   jmp     >0

cross   suba    #8              ; the glyph fills it
        bmi     wide
        sta     <nshift
pf_i_ghcr
ghcr    lda     #0
        mul
        addd    <gbase
        tfr     d,u
        ldb     <shift
        beq     cr_zero
        IFNE    PF_TABLES
        ldx     #powers
        ldb     b,x
        stb     <mult
        ENDC
        dec     <run
        bmi     toout
tocr    jmp     >0
cr_zero dec     <run
        bmi     toout0
tocr0   jmp     >0
crossed leay    1,y             ; 2 bytes. The second is 32 + bytes a column
        jmp     >advance        ; or wide_on

* ---- a whole byte of pixels with more to its right: A = 128 + shift + extra piece.
* The shift stays the same.
wide    anda    #$7F
        suba    <shift
        adda    >count+1
        sta     <piece
        ldx     #wide_on        ; come back here, not to advance
        stx     >crossed+3
        bra     ghcr
wide_on ldx     #advance
        stx     >crossed+3
        ldb     <piece
        bra     widths

* ---- a column at an edge, or left of the rectangle: it goes through out[]
toout   jsr     >0
        bra     ed_draw
toout0  jsr     >0
ed_draw lda     <page
        ldb     #out
        tfr     d,x
        ldb     #$FF
        bsr     masked
        inc     <col
        ldb     <col
        cmpb    >rcol
        lbgt    ed_end
        cmpb    <lcol
        ble     ed_none
        ldb     >rcol           ; those up to rcol need no mask
        subb    <col
        stb     <run
        ldb     >rcol
        stb     <col
        bra     crossed
ed_none clr     <run
        bra     crossed

* Draw X[] at column Y, only the pixels in B and inside the rectangle.
masked  lda     <col
        cmpa    <lcol
        blt     ma_none
        bne     ma_right
        andb    <lmask
ma_right
        cmpa    >rcol
        bgt     ma_none
        bne     ma_set
        andb    >rmask
ma_set  stb     <mask
        beq     ma_none
        IFDEF PF_MULTI
ma_kind jmp     >0
ma_mono equ     *
        ENDC
        lda     <rows
        sta     <left
        pshs    y
        leay    -BIAS,y
ma_row  ldb     ,x+
ma_op   nop                     ; 3 bytes, set by pf_set_mode
        nop
        nop
        eorb    ,y              ; bits outside the mask stay as they are
        andb    <mask
        eorb    ,y
        stb     ,y
        IFDEF PF_MULTI
ma_line leay    >STRIDE,y       ; a word
        ELSE
        leay    STRIDE,y
        ENDC
        dec     <left
        bne     ma_row
        puls    y,pc
ma_none rts

* ---------------------------------------------------------------- unrolled rows

        IFNE    PF_TABLES
INSIDE  MACRO                   ; add the glyph's row to the unfinished byte
        ldb     {1},u
        lda     b,x
        ora     <cur+{1}
        sta     <cur+{1}
        ENDM
        ELSE
INSIDE  MACRO
        lda     {1},u
        ldb     <mult
        mul
        ora     <cur+{1}
        sta     <cur+{1}
        ENDM
        ENDC
INSIDE0 MACRO                   ; the same at shift 0
        lda     {1},u
        sta     <cur+{1}
        ENDM

* Complete the byte, start the next one: {1} = row, {2} = what to do with A
CROSS   MACRO
        lda     {1},u
        ldb     <mult
        mul
        ora     <cur+{1}
        {2}     {1}
        stb     <cur+{1}
        ENDM
CROSS0  MACRO
        lda     {1},u
        {2}     {1}
        ENDM

TO_OUT  MACRO
        sta     <out+{1}
        ENDM
TO_OR   MACRO
        ora     {1}*STRIDE-BIAS,y
        sta     {1}*STRIDE-BIAS,y
        ENDM
TO_COPY MACRO
        sta     {1}*STRIDE-BIAS,y
        ENDM
TO_INV  MACRO
        coma
        sta     {1}*STRIDE-BIAS,y
        ENDM
TO_XOR  MACRO
        eora    {1}*STRIDE-BIAS,y
        sta     {1}*STRIDE-BIAS,y
        ENDM
TO_ERA  MACRO
        coma
        anda    {1}*STRIDE-BIAS,y
        sta     {1}*STRIDE-BIAS,y
        ENDM

* Rows 15-0 of a macro, labelled {1}15 to {1}0. {2} = the macro, {3} = its second operand
UNROLL  MACRO
{1}15   equ     *
        {2} 15,{3}
{1}14   equ     *
        {2} 14,{3}
{1}13   equ     *
        {2} 13,{3}
{1}12   equ     *
        {2} 12,{3}
{1}11   equ     *
        {2} 11,{3}
{1}10   equ     *
        {2} 10,{3}
{1}9    equ     *
        {2} 9,{3}
{1}8    equ     *
        {2} 8,{3}
{1}7    equ     *
        {2} 7,{3}
{1}6    equ     *
        {2} 6,{3}
{1}5    equ     *
        {2} 5,{3}
{1}4    equ     *
        {2} 4,{3}
{1}3    equ     *
        {2} 3,{3}
{1}2    equ     *
        {2} 2,{3}
{1}1    equ     *
        {2} 1,{3}
{1}0    equ     *
        {2} 0,{3}
        ENDM

        UNROLL  in_,INSIDE
        jmp     >advance
        UNROLL  iz_,INSIDE0
        jmp     >advance
        UNROLL  ou_,CROSS,TO_OUT
        rts
        UNROLL  oz_,CROSS0,TO_OUT
        rts
* The modes' routines for a full byte, for lines of STRIDE bytes. {1} starts their labels
DIRECT  MACRO
        UNROLL  {1}or_,CROSS,TO_OR
        jmp     >crossed
        UNROLL  {1}rz_,CROSS0,TO_OR
        jmp     >crossed
        UNROLL  {1}co_,CROSS,TO_COPY
        jmp     >crossed
        UNROLL  {1}cz_,CROSS0,TO_COPY
        jmp     >crossed
        UNROLL  {1}nv_,CROSS,TO_INV
        jmp     >crossed
        UNROLL  {1}nz_,CROSS0,TO_INV
        jmp     >crossed
        UNROLL  {1}xo_,CROSS,TO_XOR
        jmp     >crossed
        UNROLL  {1}xz_,CROSS0,TO_XOR
        jmp     >crossed
        UNROLL  {1}er_,CROSS,TO_ERA
        jmp     >crossed
        UNROLL  {1}ez_,CROSS0,TO_ERA
        jmp     >crossed
        ENDM

        IFDEF LINES32
        DIRECT  a
        ENDC
        IFDEF LINES80
STRIDE  set     80
        DIRECT  b
        ENDC
        ENDSECTION

        IFDEF PF_MULTI
        INCLUDE "graphics.inc"
        ENDC

        SECTION rodata
ENTRY   MACRO
        fdb     {1}0,{1}1,{1}2,{1}3,{1}4,{1}5,{1}6,{1}7
        fdb     {1}8,{1}9,{1}10,{1}11,{1}12,{1}13,{1}14,{1}15
        ENDM
entries                         ; where to start for 1-16 rows
        ENTRY   in_
        ENTRY   iz_
        ENTRY   ou_
        ENTRY   oz_
DIRECTS MACRO                   ; in PF_* order
        ENTRY   {1}or_
        ENTRY   {1}rz_
        ENTRY   {1}co_
        ENTRY   {1}cz_
        ENTRY   {1}nv_
        ENTRY   {1}nz_
        ENTRY   {1}xo_
        ENTRY   {1}xz_
        ENTRY   {1}er_
        ENTRY   {1}ez_
        ENDM
        IFDEF LINES32
        DIRECTS a
        ENDC
        IFDEF LINES80
entries_b
        DIRECTS b
        ENDC
        IFDEF COLOR80
entries_c
        COLORS  c
        ENDC
        IFDEF COLOR160
entries_d
        COLORS  d
        ENDC

ops     fcb     $EA,$A4,$12     ; orb ,y        what masked does in each mode
        fcb     $12,$12,$12
        fcb     $53,$12,$12     ; comb
        fcb     $E8,$A4,$12     ; eorb ,y
        fcb     $53,$E4,$A4     ; comb, andb ,y
startmask fcb   $FF,$7F,$3F,$1F,$0F,$07,$03,$01
pf_i_endmask
endmask fcb     $00,$80,$C0,$E0,$F0,$F8,$FC,$FE,$FF
powers  fcb     0,128,64,32,16,8,4,2
        ENDSECTION
