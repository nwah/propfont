; propfont's text styles (Mad-Assembler version): an optional module, for propfont.asm.
; Self-modifying: must run from RAM. Every routine destroys A, X and Y. Not reentrant.
;
;       pf_set_style            ; A = the sum of the PF_ styles wanted, or PF_PLAIN
;       pf_draw_styled          ; as pf_draw, in the current style
;       pf_styled_width         ; as pf_text_width: pf_str = text -> A/X = width of its box

PF_PLAIN     = 0
PF_BOLD      = 1                ; each glyph over itself 1 pixel to the right, and 1 wider
PF_ITALIC    = 2                ; 1 pixel to the right for every 3 rows from the bottom
PF_UNDERLINE = 4                ; dotted, in the font's last row
PF_STRIKE    = 8                ; a line through row height/2
PF_OUTLINE   = 16               ; only the edge around each glyph, and 1 wider
PF_DIM       = 32               ; every other pixel, as a checkerboard

; How it works:
; The text is put together in strip[], 16 screen bytes wide, a byte column at a time. A
; column gets the styles when it is full. strip[] is laid out as a font whose glyphs are
; its columns, so pf_draw puts it on the screen: with the current mode and clipping.
; Bold, outline and italic delay pixels: what they push out of a column waits in smear[],
; edge1[], edge2[] and slip[] for the next one. The shifts are the core's tables.
; An outline is 1 pixel to the right of where it would be, to have its left edge in the
; text, and in fonts of up to 14 rows it gets a row above the font and one below.

        .local pf_st

ROWS    = PF_MAX_HEIGHT
COLUMNS = 16
fwidths = pf.width+1            ; where the core has the address of the font's widths

; Only used between calls to pf_draw, which has them for itself
ptr     = pf.dst                ; a word
glyph   = ptr+2
at      = ptr+3
band    = ptr+4
slant   = ptr+5
now     = pf.now
later   = pf.later

; Y = a byte of pixels -> A = its part for this column, or for the next. Keep X and Y.
        .macro THIS_PART
        .if PF_TABLES=0
        tya
        jsr pf.rotate
        .else
        lda (now),y
        .endif
        .if PF_TABLES<>4
        and later
        .endif
        .endm
        .macro NEXT_PART
        .if PF_TABLES=4
        lda (later),y
        .else
        .if PF_TABLES=0
        tya
        jsr pf.rotate
        .else
        lda (now),y
        .endif
        and later+1
        .endif
        .endm

style   .byte PF_PLAIN

        .def :pf_set_style = *
        sta style
        rts

; ---------------------------------------------------------------- measure

        .def :pf_styled_width = *
        lda pf_str
        pha
        lda pf_str+1
        pha
        jsr pf_text_width
        sta left
        stx left+1
        pla
        sta pf_str+1
        pla
        sta pf_str
        lda left                ; nothing to draw, nothing to add
        ora left+1
        beq sw_done
        jsr get_style
        lda extra
        beq sw_ends
        lda fwidths
        sta ptr
        lda fwidths+1
        sta ptr+1
sw_next ldy #0
        lda (pf_str),y
        beq sw_ends
        inc pf_str
        bne @+
        inc pf_str+1
@       sec
        sbc pf.first
        cmp pf.count
        bcs sw_next
        tay
        lda (ptr),y
        beq sw_next
        lda extra
        jsr add_left
        jmp sw_next
sw_ends lda lean
        clc
        adc lead
        jsr add_left
sw_done lda left
        ldx left+1
        rts

add_left
        clc
        adc left
        sta left
        bcc @+
        inc left+1
@       rts

; Work out what the style does to the current font
get_style
        ldx #0
        stx lean
        stx pad
        lda style
        and #PF_BOLD
        sta bold
        sta extra
        lda style
        and #PF_OUTLINE
        beq @+
        inx
        inc extra
        lda pf.height
        cmp #ROWS-1             ; there must be room for a row above and one below
        bcs @+
        inc pad
@       stx lead
        lda style
        and #PF_ITALIC
        beq gs_done
        lda pf.height           ; (height + pad - 1) / 3
        clc
        adc pad
        sbc #3                  ; carry is clear: 1 more
        bcc gs_done
@       inc lean
        sbc #3
        bcs @-
gs_done rts

; ---------------------------------------------------------------- draw

; Add the glyph's column to part[]. If it fills that, the full one goes to out[].
        .macro ADD_GLYPH        ; 1: it fills part[], 0: it doesn't
        lda glyphs
        sta ptr
        lda glyphs+1
        sta ptr+1
        ldx pad
row     ldy glyph
        lda (ptr),y
        tay
        THIS_PART
        ora part,x
        .if :1 = 1
        sta out,x
        NEXT_PART
        .endif
        sta part,x
        lda ptr
        clc
        adc pieces
        sta ptr
        bcc @+
        inc ptr+1
@       inx
        cpx bottom
        bcc row
        .endm

        .def :pf_draw_styled = *
        lda style
        bne @+
        jmp pf_draw
@       lda pf_str
        sta fetch+1
        lda pf_str+1
        sta fetch+2
        ldx pf_x+1
        stx left+1
        lda pf_x
        sta left
        lsr @                   ; the dots stay in step with the screen
        lda #$55
        bcc @+
        eor #$FF
@       sta dots
        jsr in_reach
        bcc @+
        rts
@       jsr get_style
        lda pf_y
        sec
        sbc pad
        sta top
        lda pf_y+1
        sbc #0
        sta top+1
        lda pf.height           ; strip[] has the rows around the font too
        sta height
        clc
        adc pad
        sta bottom
        adc pad
        sta pf.height
        tax
        dex
        stx last
        lda #0
        sta mid-1
        sta mid+1,x
        lda pf.first
        sta first
        lda pf.count
        sta count
        lda pf.pieces
        sta pieces
        clc
        ldx fwidths
        stx widths
        stx gwidth+1
        adc fwidths
        sta glyphs
        lda fwidths+1
        sta widths+1
        sta gwidth+2
        adc #0
        sta glyphs+1

        ldx #0
        stx some
        stx shift
        stx column
ds_clear
        lda #0
        sta part,x
        sta smear,x
        sta slip,x
        sta edge1,x
        sta edge2,x
        lda #8
        sta cwidth,x
        inx
        txa
        sta string-1,x
        cpx #COLUMNS
        bcc ds_clear
        lda #0
        sta string,x
        stx pf.count            ; from here on the core's font is strip[]
        stx pf.pieces
        lda #1
        sta pf.first
        lda #<cwidth
        ldx #>cwidth
        jsr set_widths

next
fetch   lda $FFFF
        bne @+
        jmp finish
@       inc fetch+1
        bne @+
        inc fetch+2
@       sec
        sbc first
        cmp count
        bcs next
        tay
        jsr gwidth
        beq next
        sta some
piece   sty glyph               ; Y = its column in the font, A = its width
        ldx #0
        tay
        bpl narrow
        and #$7F                ; a whole byte of pixels, and on to an extra piece
        sec
        sbc #8
        clc
        adc count
        tax
        lda #8
        bne chained             ; always
narrow  clc
        adc extra
chained stx chain
        pha
        lda shift
        jsr set_shift
        pla
        clc
        adc shift
        sta shift
        sbc #8-1                ; carry is clear
        bcs fills
        ADD_GLYPH 0
        jmp added
fills   sta shift
        lda #0                  ; the rows around the font
        ldx last
        sta out
        sta out,x
        ADD_GLYPH 1
        lda #$FF
        jsr put_column
        bcs done
        lda shift
        sec
        sbc #8                  ; the extra pixels can fill the next one too
        bcc added
        sta shift
        jsr take_part
        lda #$FF
        jsr put_column
        bcs done
added   ldy chain
        bne @+
        jmp next
@       jsr gwidth
        jmp piece
gwidth  lda $FFFF,y
        rts

; The end of the text: what is left in part[], and room for the lean
finish  lda some
        beq done
        jsr take_part
        lda shift
        clc
        adc lead
        tay                     ; pixels inside the text; with a column's worth, 1 is lead
        adc lean
        beq fi_flush
        cmp #8+1
        bcc fi_last
        sbc #8
        sta shift
        lda pf.endmask,y
        jsr put_column
        bcs done
        jsr take_part           ; empty
        tay
        lda shift
fi_last ldx column
        sta cwidth,x
        lda pf.endmask,y
        jsr put_column
        bcs done
fi_flush
        ldx column
        beq done
        lda #0
        sta string,x
        jsr flush

done    lda height              ; the font as it was
        sta pf.height
        lda first
        sta pf.first
        lda count
        sta pf.count
        lda pieces
        sta pf.pieces
        lda widths
        ldx widths+1
set_widths
        sta pf_ptr
        stx pf_ptr+1
        ldx #0
        jmp pf.sf_narrow

; part[] -> out[], and clear part[]. Returns A = 0.
take_part
        ldx #ROWS-1
@       lda part,x
        sta out,x
        lda #0
        sta part,x
        dex
        bpl @-
        rts

; A = shift, 0 to 7 -> now, later = its tables
        .if PF_TABLES=4
set_shift
        clc
        adc #>pf.tables
        sta now+1
        adc #8
        sta later+1
        rts
        .else
set_shift = pf.style_shift
        .endif

; Style out[] and put it in strip[]. A = its pixels that are inside the text.
; Carry set: the rest is right of the clip rectangle.
put_column
        sta extent
        lda extra
        beq pc_lines
        lda #1
        jsr set_shift
        ldx last
        lda bold
        beq pc_edge
@       ldy out,x
        .if PF_TABLES=4
        tya
        ora (now),y
        .else
        THIS_PART
        ora out,x
        .endif
        ora smear,x
        sta out,x
        NEXT_PART
        sta smear,x
        dex
        bpl @-
pc_edge lda lead
        beq pc_lines
        ldx last
@       ldy out,x               ; the shape, 1 pixel to the right
        THIS_PART
        ora edge1,x
        sta mid,x
        NEXT_PART
        sta edge1,x
        dex
        bpl @-
        ldx last
@       ldy mid,x               ; the pixels right of it
        THIS_PART
        ora edge2,x
        ora out,x               ; left,
        ora mid-1,x             ; below and above,
        ora mid+1,x
        ora mid,x               ; and without its own
        eor mid,x
        sta out,x
        NEXT_PART
        sta edge2,x
        dex
        bpl @-
pc_lines
        lda style
        and #PF_STRIKE
        beq pc_dim
        lda height
        lsr @
        clc
        adc pad
        tax
        lda extent
        ora out,x
        sta out,x
pc_dim  lda style
        and #PF_DIM
        beq pc_under
        lda top                 ; the dots of the last row stay in step with the screen,
        clc
        adc last
        lsr @
        lda dots
        bcc @+
        eor #$FF
@       sta slant
        jsr first_band
        ldx last
pc_dots lda slant
        and out,x
        sta out,x
        dex
        bmi pc_under
        dey
        beq pc_leans
        lda slant               ; and each row up has the other ones
        eor #$FF
        sta slant
        bne pc_dots             ; always
pc_leans
        ldy #3                  ; but where the lean moves it a pixel, the same
        bne pc_dots             ; always
pc_under
        lda style
        and #PF_UNDERLINE
        beq pc_store
        ldx bottom
        lda dots
        and extent
        ora out-1,x
        sta out-1,x
pc_store
        ldx last
        txa                     ; last row * COLUMNS + column
        asl @
        asl @
        asl @
        asl @
        ora column
        sta at
        jsr first_band
        sty band
        lda #0
        sta slant
pc_shift
        jsr set_shift
pc_row  ldy out,x
        NEXT_PART
        pha
        THIS_PART
        ora slip,x
        ldy at
        sta strip,y
        pla
        sta slip,x
        tya
        sec
        sbc #COLUMNS
        sta at
        dex
        bmi pc_stored
        dec band
        bne pc_row
        lda #3
        sta band
        inc slant
        lda slant
        bne pc_shift            ; always
pc_stored
        inc column
        lda column
        cmp #COLUMNS
        beq flush
        clc
        rts

; Y = rows from the last one up to where italics move over by a pixel. Keeps X.
first_band
        ldy #0                  ; more rows than there are
        lda style
        and #PF_ITALIC
        beq @+
        ldy #3
        lda pad                 ; the row below the font moves with the last three
        beq @+
        iny
@       rts

; Draw strip[]
flush   lda left
        sta pf_x
        lda left+1
        sta pf_x+1
        lda top
        sta pf_y
        lda top+1
        sta pf_y+1
        lda #<string
        sta pf_str
        lda #>string
        sta pf_str+1
        jsr pf_draw
        lda #0
        sta column
        lda left
        clc
        adc #COLUMNS*8
        sta left
        bcc in_reach
        inc left+1
; Carry set: left is at or beyond the right of the clip rectangle
in_reach
        lda left
        cmp pf_clip_r
        lda left+1
        sbc pf_clip_r+1
        bvs @+
        eor #$80
@       asl @
        rts

; ---------------------------------------------------------------- variables

        .ifdef PF_BSS
code_end = *
        org :?pf_bss
        .endif
left    .ds 2                   ; where strip[] goes on the screen
top     .ds 2
first   .ds 1                   ; the font in use
count   .ds 1
pieces  .ds 1
widths  .ds 2
glyphs  .ds 2
last    .ds 1                   ; row
bold    .ds 1                   ; 1 or 0
lead    .ds 1                   ; the same for outline
extra   .ds 1                   ; pixels that a glyph gets wider: bold + lead
pad     .ds 1                   ; empty rows above and below the font: 1 or 0
lean    .ds 1                   ; pixels that the top row leans to the right
height  .ds 1                   ; of the font
bottom  .ds 1                   ; the row after the font's last one
dots    .ds 1                   ; every other pixel of a column
some    .ds 1                   ; not 0 when there is anything to draw
shift   .ds 1
column  .ds 1
extent  .ds 1                   ; pixels of the column inside the text
chain   .ds 1                   ; next piece of a wide glyph, or 0
part    .ds ROWS                ; unfinished column
out     .ds ROWS                ; full one
smear   .ds ROWS
slip    .ds ROWS
edge1   .ds ROWS
edge2   .ds ROWS
        .ds 1                   ; the rows around mid[] are empty
mid     .ds ROWS+1              ; the shape that the outline goes around
string  .ds COLUMNS+1           ; the columns as text: 1, 2, 3...
cwidth  .ds COLUMNS             ; their widths, and right after them their pixels
strip   .ds COLUMNS*ROWS
        .ifdef PF_BSS
        .def :?pf_bss = *
        org code_end
        .endif

        .endl
