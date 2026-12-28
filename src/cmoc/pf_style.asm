* propfont's text styles for the CoCo. Self-modifying: must run from RAM. Not reentrant.
*
* The text is put together in strip[], 16 columns of 8 pixels, a column at a time. A
* column gets the styles when it is full. The columns are the glyphs of a font that takes
* the place of the current one while pf_draw puts them on the screen: with the current
* mode and clipping.
* Bold, outline and italic delay pixels: what they push out of a column waits in smear[],
* edge1[], edge2[] and slip[] for the next one. An outline is 1 pixel to the right of where
* it would be, to have its left edge in the text, and in fonts of up to 14 rows it gets a
* row above the font and one below.
* To shift a byte by n, it is multiplied by 2^(8-n): A is what stays in
* this column, B what goes to the next. For n = 0 the multiplier is 0, and there is no MUL.

PF_STYLE_CORE equ 1
        INCLUDE "propfont.inc"
        INCLUDE "pf_style.inc"

pf_i_height     IMPORT
pf_i_dpage      IMPORT
pf_i_glyphs     IMPORT
pf_i_first      IMPORT
pf_i_count      IMPORT
pf_i_widths     IMPORT
pf_i_endmask    IMPORT
pf_i_ghin       IMPORT
pf_i_ghcr       IMPORT

* For pf_wrap_styled.asm
pf_i_get_style  EXPORT
pf_i_extra      EXPORT
pf_i_lead       EXPORT
pf_i_lean       EXPORT

pf_set_style    EXPORT
pf_draw_styled  EXPORT
pf_styled_width EXPORT

COLUMNS equ 16
DOTS    equ $55                 ; the underline, at odd screen positions; dim starts with them

* The part of the core's direct page that it leaves alone
part    equ 64                  ; the unfinished column; 16 bytes each
out     equ 80                  ; a full one
smear   equ 96
slip    equ 112
cwidth  equ 128                 ; the columns' widths
string  equ 144                 ; and they as text: 1, 2, 3...
height  equ 161
xpos    equ 162                 ; where strip[] goes on the screen
ypos    equ 164
first   equ 168                 ; the font in use
count   equ 169
widths  equ 170
glyphs  equ 172
mask    equ 174                 ; the pixels that stay in a dim row
dots    equ 175
some    equ 176                 ; not 0 when there is anything to draw
shift   equ 177
mult    equ 178
column  equ 179
chain   equ 180                 ; next piece of a wide glyph, or 0
extent  equ 181
left    equ 182                 ; rows to go
band    equ 183                 ; of them, before the next shift
now     equ 184                 ; address of the text's next character
bottom  equ 186                 ; the row after the font's last one
total   equ 187                 ; rows of strip[]
edge1   equ 188
edge2   equ 204
mid     equ 221                 ; the shape that the outline goes around, between empty rows

        SECTION bss
strip   rmb     COLUMNS*16
        ENDSECTION

        SECTION code

style   fcb     PF_PLAIN
bold    fcb     0               ; 1 or 0
pf_i_lead
lead    fcb     0               ; the same for outline
pf_i_extra
extra   fcb     0               ; pixels that a glyph gets wider: bold + lead
pad     fcb     0               ; empty rows above and below the font: 1 or 0
pf_i_lean
lean    fcb     0               ; pixels that the top row leans to the right

pf_set_style
        stb     >style
        rts

* ---------------------------------------------------------------- measure

pf_styled_width
        pshs    u,y
        tfr     x,u
        jsr     >pf_text_width
        tfr     d,y
        cmpd    #0              ; nothing to draw, nothing to add
        beq     sw_done
        bsr     getstyle
        tst     >extra
        beq     sw_ends
sw_next ldb     ,u+             ; more for each glyph
        beq     sw_ends
        subb    >pf_i_first+1
        cmpb    >pf_i_count+1
        bhs     sw_next
        ldx     >pf_i_widths+1
        abx
        tst     ,x
        beq     sw_next
        ldb     >extra
        leay    b,y
        bra     sw_next
sw_ends ldb     >lean
        addb    >lead
        leay    b,y
sw_done tfr     y,d
        puls    u,y,pc

* Work out what the style does to the current font. Destroys A, B.
pf_i_get_style
getstyle
        clr     >lead
        clr     >pad
        clr     >lean
        lda     >style
        anda    #PF_BOLD
        sta     >bold
        sta     >extra
        lda     >style
        bita    #PF_OUTLINE
        beq     gs_lean
        inc     >lead
        inc     >extra
        lda     >pf_i_height
        cmpa    #15             ; there must be room for a row above and one below
        bhs     gs_lean
        inc     >pad
gs_lean lda     >style
        bita    #PF_ITALIC
        beq     gs_done
        lda     >pf_i_height    ; (height + pad - 1) / 3
        adda    >pad
        deca
gs_more suba    #3
        blo     gs_done
        inc     >lean
        bra     gs_more
gs_done rts

* ---------------------------------------------------------------- draw

plain   jmp     >pf_draw

pf_draw_styled
        tst     >style
        beq     plain
        pshs    u,y,dp
        pshs    a
        lda     >pf_i_dpage
        tfr     a,dp
        puls    a
        std     <xpos
        sty     <ypos
        stx     <now
        lda     #DOTS           ; they stay in step with the screen
        lsrb
        bcc     ds_even
        coma
ds_even sta     <dots
        lbsr    inreach
        lbge    ds_ret
        bsr     getstyle
        ldb     >pad
        negb
        sex
        addd    <ypos
        std     <ypos
        lda     >pf_i_height    ; strip[] has the rows around the font too
        sta     <height
        adda    >pad
        sta     <bottom
        adda    >pad
        sta     <total

        lda     >pf_i_first+1   ; change to the font that strip[] is
        ldb     >pf_i_count+1
        std     <first
        ldd     >pf_i_widths+1
        std     <widths
        ldd     >pf_i_glyphs
        std     <glyphs
        lda     <total
        lbsr    setheight
        lda     #1
        sta     >pf_i_first+1
        lda     #COLUMNS
        sta     >pf_i_count+1
        lda     >pf_i_dpage
        ldb     #cwidth
        std     >pf_i_widths+1
        ldx     #strip
        stx     >pf_i_glyphs
        tfr     d,x
        ldd     #$0801
ds_string
        stb     16,x            ; string[]
        sta     ,x+             ; cwidth[]
        incb
        cmpb    #COLUMNS+1
        bne     ds_string
        clra
        sta     16,x
        ldb     #64
        leax    -16-64,x
ds_clear
        sta     ,x+
        decb
        bne     ds_clear
        leax    edge1-cwidth,x
        ldb     #16+17+17
ds_edges
        sta     ,x+
        decb
        bne     ds_edges
        sta     <some
        sta     <shift
        sta     <column

next    ldx     <now
        ldb     ,x+
        lbeq    finish
        stx     <now
        subb    <first
        cmpb    <count
        bhs     next
        ldx     <widths
        abx
        lda     ,x
        beq     next
        sta     <some
piece   ldu     <glyphs         ; B = its number, A = its width
        pshs    a
        lda     <height
        mul
        leau    d,u             ; its pixels
        puls    a
        clr     <chain
        tsta
        bpl     narrow
        anda    #$7F            ; 8 pixels, and on to an extra piece
        suba    #8
        adda    <count
        sta     <chain
        lda     #8
        bra     advance
narrow  adda    >extra
advance ldb     <shift
        adda    <shift
        ldx     #powers
        ldb     b,x
        stb     <mult
        ldb     <height
        stb     <left
        pshs    a
        tfr     dp,a
        ldb     >pad
        addb    #part
        tfr     d,x
        puls    a
        cmpa    #8
        bhs     fills
        sta     <shift
inrow   lda     ,u+             ; the glyph ends in this column
        ldb     <mult
        beq     in_zero
        mul
in_zero ora     ,x
        sta     ,x+
        dec     <left
        bne     inrow
added   ldb     <chain
        beq     next
        ldx     <widths
        abx
        lda     ,x
        bra     piece
fills   suba    #8              ; or fills it: the full one goes to out[]
        sta     <shift
        clr     <out            ; the rows around the font are empty
        pshs    x
        tfr     dp,a
        ldb     #out-1
        addb    <total
        tfr     d,x
        clr     ,x
        puls    x
firow   lda     ,u+
        ldb     <mult
        beq     fi_zero
        mul
fi_zero ora     ,x
        sta     out-part,x
        stb     ,x+
        dec     <left
        bne     firow
        ldb     #$FF
        lbsr    putcol
        bge     done
        ldb     <shift
        subb    #8              ; the extra pixels can fill the next one too
        blo     added
        stb     <shift
        bsr     takepart
        ldb     #$FF
        lbsr    putcol
        blt     added
done    ldd     <first
        sta     >pf_i_first+1
        stb     >pf_i_count+1
        ldd     <widths
        std     >pf_i_widths+1
        ldd     <glyphs
        std     >pf_i_glyphs
        lda     <height
        lbsr    setheight
ds_ret  puls    u,y,dp,pc

* Give the core's font A rows
setheight
        sta     >pf_i_height
        sta     >pf_i_ghin+1
        sta     >pf_i_ghcr+1
        rts

* The end of the text: what is left in part[], and room for the lean
finish  tst     <some
        beq     done
        bsr     takepart
        lda     <shift
        adda    >lead
        tfr     a,b
        ldx     #pf_i_endmask
        lda     a,x
        pshs    a               ; the pixels inside the text; with 8 of them, 1 is lead
        addb    >lean
        beq     fn_flush
        cmpb    #8
        bls     fn_last
        subb    #8
        stb     <shift
        ldb     ,s
        clr     ,s
        bsr     putcol
        bge     fn_done
        bsr     takepart        ; empty
        ldb     <shift
fn_last lda     <column
        ldx     >pf_i_widths+1
        stb     a,x
        ldb     ,s
        bsr     putcol
        bge     fn_done
fn_flush
        ldb     <column
        beq     fn_done
        ldx     >pf_i_widths+1
        abx
        clr     string-cwidth,x
        lbsr    flush
fn_done leas    1,s
        bra     done

* part[] -> out[], and clear part[]
takepart
        tfr     dp,a
        ldb     #part
        tfr     d,x
        ldb     #16
tp_row  lda     ,x
        sta     out-part,x
        clr     ,x+
        decb
        bne     tp_row
        rts

* Style out[] and put it in strip[]. B = its pixels that are inside the text.
* Returns GE when the rest is right of the clip rectangle.
putcol  stb     <extent
        tfr     dp,a
        ldb     #out
        tfr     d,x
        ldb     <total
        stb     <left
        tst     >bold
        beq     pc_edge
pc_bold lda     ,x
        clrb
        lsra
        rorb
        ora     ,x
        ora     smear-out,x
        sta     ,x+
        stb     smear-out-1,x
        dec     <left
        bne     pc_bold
        lbsr    toprow
pc_edge tst     >lead
        beq     pc_lines
pc_shape
        lda     ,x              ; the shape, 1 pixel to the right
        clrb
        lsra
        rorb
        ora     edge1-out,x
        sta     mid-out,x
        stb     edge1-out,x
        leax    1,x
        dec     <left
        bne     pc_shape
        lbsr    toprow
pc_around
        lda     mid-out,x
        clrb
        lsra
        rorb
        ora     edge2-out,x     ; the pixels right of it,
        ora     ,x              ; left,
        ora     mid-1-out,x     ; below and above,
        ora     mid+1-out,x
        ora     mid-out,x       ; and without its own
        eora    mid-out,x
        sta     ,x+
        stb     edge2-out-1,x
        dec     <left
        bne     pc_around
        lbsr    toprow
pc_lines
        lda     >style
        bita    #PF_STRIKE
        beq     pc_dim
        ldb     <height
        lsrb
        addb    >pad
        lda     <extent
        ora     b,x
        sta     b,x
pc_dim  lda     >style
        bita    #PF_DIM
        beq     pc_under
        ldb     <ypos+1         ; the dots of the last row stay in step with the screen,
        addb    <total
        decb
        lda     <dots
        lsrb
        bcc     pc_even
        coma
pc_even sta     <mask
        bsr     firstband
        ldb     <total
        abx
pc_dots lda     ,-x
        anda    <mask
        sta     ,x
        dec     <left
        beq     pc_dimmed
        dec     <band
        beq     pc_leans
        com     <mask           ; and each row up has the other ones
        bra     pc_dots
pc_leans
        ldb     #3              ; but where the lean moves it a pixel, the same
        stb     <band
        bra     pc_dots
pc_dimmed
        ldb     <total
        stb     <left
pc_under
        lda     >style
        bita    #PF_UNDERLINE
        beq     pc_store
        ldb     <bottom
        decb
        lda     <dots
        anda    <extent
        ora     b,x
        sta     b,x
pc_store
        ldb     <total
        abx                     ; after the last row
        lda     <column         ; Y = the end of its column in strip[]
        inca
        ldb     <total
        mul
        ldy     #strip
        leay    d,y
        clr     <mult
        bsr     firstband
pc_row  lda     ,-x             ; upwards
        ldb     <mult
        beq     pc_zero
        mul
pc_zero ora     slip-out,x
        sta     ,-y
        stb     slip-out,x
        dec     <band
        bne     pc_same
        ldb     #3
        stb     <band
        lsr     <mult           ; one more pixel
        bne     pc_same
        ldb     #128
        stb     <mult
pc_same dec     <left
        bne     pc_row
        inc     <column
        lda     <column
        cmpa    #COLUMNS
        bge     flush
        rts                     ; LT

* <band = rows from the last one up to where italics move over by a pixel. Destroys A, B.
firstband
        ldb     #3
        addb    >pad            ; the row below the font moves with the last three
        lda     >style
        bita    #PF_ITALIC
        bne     fb_done
        clrb                    ; 256 rows
fb_done stb     <band
        rts

* X = back to out[] from the end of the rows, and <left = their number. Destroys B.
toprow  ldb     <total
        stb     <left
        negb
        leax    b,x
        rts

* Draw strip[]
flush   clr     <column
        lda     >pf_i_dpage
        ldb     #string
        tfr     d,x
        ldd     <xpos
        ldy     <ypos
        jsr     >pf_draw
        ldd     <xpos
        addd    #COLUMNS*8
        std     <xpos
* Returns GE when xpos is at or beyond the right of the clip rectangle
inreach ldd     <xpos
        cmpd    >pf_clip_r
        rts

powers  fcb     0,128,64,32,16,8,4,2
        ENDSECTION
