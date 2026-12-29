; propfont's text styles, for every cc65 target. Self-modifying: must run from RAM.
; Not reentrant.
;
; The text is put together in strip[], 16 screen bytes wide, a byte column at a time. A
; column gets the styles when it is full. strip[] is laid out as a font whose glyphs are
; its columns, so pf_draw puts it on the screen: with the current mode and clipping.
; Bold, outline and italic delay pixels: what they push out of a column waits in smear[],
; edge1[], edge2[] and slip[] for the next one. The shifts are the core's tables.
; An outline is 1 pixel to the right of where it would be, to have its left edge in the
; text, and in fonts of up to 14 rows it gets a row above the font and one below.

.include "propfont.inc"
.include "pf_style.inc"
.ifndef PF_TABLES
PF_TABLES = 4                   ; the same as for propfont.s
.endif

.importzp pf_zp_free, pf_zp_now, pf_zp_later
.import pf_i_first, pf_i_count, pf_i_pieces, pf_i_height, pf_i_widths, pf_i_page
.import pf_i_set_widths, pf_i_endmask

; For pf_wrap_styled.s
.export pf_i_get_style = get_style, pf_i_extra = extra, pf_i_lead = lead, pf_i_lean = lean

.ifdef __APPLE2__
PIXELS  = 7
ALL     = $7F
DOTS    = $55                   ; underline at even screen positions; dim starts with them
.else
PIXELS  = 8
ALL     = $FF
DOTS    = $55                   ; at odd ones
.endif
.if PF_TABLES <> 4
.import pf_i_set_shift
.if PF_TABLES = 0
.import pf_i_rotate
.endif
.endif

; Y = a byte of pixels -> A = its part for this column, or for the next. Keep X and Y.
.macro TURNED
.if PF_TABLES = 0
        tya
        jsr pf_i_rotate
.else
        lda (now),y
.endif
.endmacro
.macro THIS_PART
        TURNED
.if PF_TABLES <> 4
        and later
.endif
.endmacro
.macro NEXT_PART
.if PF_TABLES = 4
        lda (later),y
.else
        TURNED
        and later+1
.endif
.endmacro

ROWS    = PF_MAX_HEIGHT
COLUMNS = 16

; Only used between calls to pf_draw, which has them for itself
ptr     = pf_zp_free            ; a word
glyph   = pf_zp_free+2
at      = pf_zp_free+3
band    = pf_zp_free+4
slant   = pf_zp_free+5
now     = pf_zp_now
later   = pf_zp_later

.bss
left:   .res 2                  ; where strip[] goes on the screen
top:    .res 2
first:  .res 1                  ; the font in use
count:  .res 1
pieces: .res 1
widths: .res 2
glyphs: .res 2
last:   .res 1                  ; row
bold:   .res 1                  ; 1 or 0
lead:   .res 1                  ; the same for outline
extra:  .res 1                  ; pixels that a glyph gets wider: bold + lead
pad:    .res 1                  ; empty rows above and below the font: 1 or 0
lean:   .res 1                  ; pixels that the top row leans to the right
height: .res 1                  ; of the font
bottom: .res 1                  ; the row after the font's last one
dots:   .res 1                  ; every other pixel of this column
some:   .res 1                  ; not 0 when there is anything to draw
shift:  .res 1
column: .res 1
extent: .res 1                  ; pixels of the column inside the text
chain:  .res 1                  ; next piece of a wide glyph, or 0
part:   .res ROWS               ; unfinished column
out:    .res ROWS               ; full one
smear:  .res ROWS
slip:   .res ROWS
edge1:  .res ROWS
edge2:  .res ROWS
        .res 1                  ; the rows around mid[] are empty
mid:    .res ROWS+1             ; the shape that the outline goes around
string: .res COLUMNS+1          ; the columns as text: 1, 2, 3...
cwidth: .res COLUMNS            ; their widths, and right after them their pixels
strip:  .res COLUMNS*ROWS

.code
style:  .byte PF_PLAIN

pf_set_style:
        sta style
        rts

; ---------------------------------------------------------------- measure

pf_styled_width:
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
        beq @done
        jsr get_style
        lda extra
        beq @ends
        lda pf_i_widths
        sta ptr
        lda pf_i_widths+1
        sta ptr+1
@next:  ldy #0
        lda (pf_str),y
        beq @ends
        inc pf_str
        bne :+
        inc pf_str+1
:       sec
        sbc pf_i_first
        cmp pf_i_count
        bcs @next
        tay
        lda (ptr),y
        beq @next
        lda extra
        jsr add_left
        jmp @next
@ends:  lda lean
        clc
        adc lead
        jsr add_left
@done:  lda left
        ldx left+1
        rts

add_left:
        clc
        adc left
        sta left
        bcc :+
        inc left+1
:       rts

; Work out what the style does to the current font
get_style:
        ldx #0
        stx lean
        stx pad
        lda style
        and #PF_BOLD
        sta bold
        sta extra
        lda style
        and #PF_OUTLINE
        beq :+
        inx
        inc extra
        lda pf_i_height
        cmp #ROWS-1             ; there must be room for a row above and one below
        bcs :+
        inc pad
:       stx lead
        lda style
        and #PF_ITALIC
        beq @done
        lda pf_i_height         ; (height + pad - 1) / 3
        clc
        adc pad
        sbc #3                  ; carry is clear: 1 more
        bcc @done
:       inc lean
        sbc #3
        bcs :-
@done:  rts

; ---------------------------------------------------------------- draw

; Add the glyph's column to part[]. If it fills that, the full one goes to out[].
.macro ADD_GLYPH fills
        .local row
        lda glyphs
        sta ptr
        lda glyphs+1
        sta ptr+1
        ldx pad
row:    ldy glyph
        lda (ptr),y
        tay
        THIS_PART
        ora part,x
.if fills
        sta out,x
        NEXT_PART
.endif
        sta part,x
        lda ptr
        clc
        adc pieces
        sta ptr
        bcc :+
        inc ptr+1
:       inx
        cpx bottom
        bcc row
.endmacro

pf_draw_styled:
        lda style
        bne :+
        jmp pf_draw
:       lda pf_str
        sta fetch+1
        lda pf_str+1
        sta fetch+2
        ldx pf_x+1
        stx left+1
        lda pf_x
        sta left
        lsr a                   ; the dots stay in step with the screen
        lda #DOTS
        bcc :+
        eor #ALL
:       sta dots
        jsr in_reach
        bcc :+
        rts
:       jsr get_style
        lda pf_y
        sec
        sbc pad
        sta top
        lda pf_y+1
        sbc #0
        sta top+1
        lda pf_i_height         ; strip[] has the rows around the font too
        sta height
        clc
        adc pad
        sta bottom
        adc pad
        sta pf_i_height
        tax
        dex
        stx last
        lda #0
        sta mid-1
        sta mid+1,x
        lda pf_i_first
        sta first
        lda pf_i_count
        sta count
        lda pf_i_pieces
        sta pieces
        clc
        ldx pf_i_widths
        stx widths
        stx gwidth+1
        adc pf_i_widths
        sta glyphs
        lda pf_i_widths+1
        sta widths+1
        sta gwidth+2
        adc #0
        sta glyphs+1

        ldx #0
        stx some
        stx shift
        stx column
@clear: lda #0
        sta part,x
        sta smear,x
        sta slip,x
        sta edge1,x
        sta edge2,x
        lda #PIXELS
        sta cwidth,x
        inx
        txa
        sta string-1,x
        cpx #COLUMNS
        bcc @clear
        lda #0
        sta string,x
        stx pf_i_count          ; from here on the core's font is strip[]
        stx pf_i_pieces
        lda #1
        sta pf_i_first
        lda #<cwidth
        ldx #>cwidth
        jsr set_widths

next:
fetch:  lda $FFFF
        bne :+
        jmp finish
:       inc fetch+1
        bne :+
        inc fetch+2
:       sec
        sbc first
        cmp count
        bcs next
        tay
        jsr gwidth
        beq next
        sta some
piece:  sty glyph               ; Y = its column in the font, A = its width
        ldx #0
        tay
        bpl @narrow
        and #$7F                ; a whole byte of pixels, and on to an extra piece
        sec
        sbc #PIXELS
        clc
        adc count
        tax
        lda #PIXELS
        bne @chain              ; always
@narrow:
        clc
        adc extra
@chain: stx chain
        pha
        lda shift
        jsr set_shift
        pla
        clc
        adc shift
        sta shift
        sbc #PIXELS-1           ; carry is clear
        bcs fills
        ADD_GLYPH 0
        jmp added
fills:  sta shift
        lda #0                  ; the rows around the font
        ldx last
        sta out
        sta out,x
        ADD_GLYPH 1
        lda #ALL
        jsr put_column
        bcs done
        lda shift
        sec
        sbc #PIXELS             ; the extra pixels can fill the next one too
        bcc added
        sta shift
        jsr take_part
        lda #ALL
        jsr put_column
        bcs done
added:  ldy chain
        bne :+
        jmp next
:       jsr gwidth
        jmp piece
gwidth: lda $FFFF,y
        rts

; The end of the text: what is left in part[], and room for the lean
finish: lda some
        beq done
        jsr take_part
        lda shift
        clc
        adc lead
        tay                     ; pixels inside the text; with a column's worth, 1 is lead
        adc lean
        beq @flush
        cmp #PIXELS+1
        bcc @last
        sbc #PIXELS
        sta shift
        lda pf_i_endmask,y
        jsr put_column
        bcs done
        jsr take_part           ; empty
        tay
        lda shift
@last:  ldx column
        sta cwidth,x
        lda pf_i_endmask,y
        jsr put_column
        bcs done
@flush: ldx column
        beq done
        lda #0
        sta string,x
        jsr flush

done:   lda height              ; the font as it was
        sta pf_i_height
        lda first
        sta pf_i_first
        lda count
        sta pf_i_count
        lda pieces
        sta pf_i_pieces
        lda widths
        ldx widths+1
set_widths:
        sta pf_ptr
        stx pf_ptr+1
        ldx #0
        jmp pf_i_set_widths

; part[] -> out[], and clear part[]. Returns A = 0.
take_part:
        ldx #ROWS-1
:       lda part,x
        sta out,x
        lda #0
        sta part,x
        dex
        bpl :-
        rts

; A = shift, 0 to PIXELS-1 -> now, later = its tables
.if PF_TABLES <> 4
set_shift = pf_i_set_shift
.else
set_shift:
        clc
        adc pf_i_page
        sta now+1
.if PIXELS = 8
        adc #8
.endif
        sta later+1
        rts
.endif

; Style out[] and put it in strip[]. A = its pixels that are inside the text.
; Carry set: the rest is right of the clip rectangle.
put_column:
        sta extent
        lda extra
        beq @lines
        lda #1
        jsr set_shift
        ldx last
        lda bold
        beq @edge
:       ldy out,x
.if PF_TABLES = 4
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
        bpl :-
@edge:  lda lead
        beq @lines
        ldx last
:       ldy out,x               ; the shape, 1 pixel to the right
        THIS_PART
        ora edge1,x
        sta mid,x
        NEXT_PART
        sta edge1,x
        dex
        bpl :-
        ldx last
:       ldy mid,x               ; the pixels right of it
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
        bpl :-
@lines: lda style
        and #PF_STRIKE
        beq @dim
        lda height
        lsr a
        clc
        adc pad
        tax
        lda extent
        ora out,x
        sta out,x
@dim:   lda style
        and #PF_DIM
        beq @under
        lda top                 ; the dots of the last row stay in step with the screen,
        clc
        adc last
        lsr a
        lda dots
        bcc :+
        eor #ALL
:       sta slant
        jsr first_band
        ldx last
@dots:  lda slant
        and out,x
        sta out,x
        dex
        bmi @under
        dey
        beq @leans
        lda slant               ; and each row up has the other ones
        eor #ALL
        sta slant
        bne @dots               ; always
@leans: ldy #3                  ; but where the lean moves it a pixel, the same
        bne @dots               ; always
@under: lda style
        and #PF_UNDERLINE
        beq @store
        ldx bottom
        lda dots
        and extent
        ora out-1,x
        sta out-1,x
@store:
.if PIXELS = 7
        lda dots
        eor #ALL
        sta dots
.endif
        ldx last
        txa                     ; last row * COLUMNS + column
        asl a
        asl a
        asl a
        asl a
        ora column
        sta at
        jsr first_band
        sty band
        lda #0
        sta slant
@shift: jsr set_shift
@row:   ldy out,x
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
        bmi @stored
        dec band
        bne @row
        lda #3
        sta band
        inc slant
        lda slant
        bne @shift              ; always
@stored:
        inc column
        lda column
        cmp #COLUMNS
        beq flush
        clc
        rts

; Y = rows from the last one up to where italics move over by a pixel. Keeps X.
first_band:
        ldy #0                  ; more rows than there are
        lda style
        and #PF_ITALIC
        beq :+
        ldy #3
        lda pad                 ; the row below the font moves with the last three
        beq :+
        iny
:       rts

; Draw strip[]
flush:  lda left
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
        adc #COLUMNS*PIXELS
        sta left
        bcc in_reach
        inc left+1
; Carry set: left is at or beyond the right of the clip rectangle
in_reach:
        lda left
        cmp pf_clip_r
        lda left+1
        sbc pf_clip_r+1
        bvs :+
        eor #$80
:       asl a
        rts
