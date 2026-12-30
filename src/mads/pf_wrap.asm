; propfont's word wrap (Mad-Assembler version): an optional module, for propfont.asm.
; Self-modifying: must run from RAM. Destroys A, X and Y. Not reentrant.
;
;       pf_wrap                 ; pf_str = text, pf_ptr = buffer for a line, A = its size (2-255),
;                               ; pf_x = width in pixels -> the buffer has the next line, 0-ended;
;                               ; A/X = the rest of the text. X = 0 when there was nothing left
;       pf_wrap_styled          ; the same, for text in the current style. Only there with
;                               ; pf_style.asm

PF_NEWLINE = $9B                ; what starts a new line

        .local pf_wr

fwidths = pf.width+1            ; where the core has the address of the font's widths

; Only used between calls to pf_draw. The line is copied as it is measured, so Y is the
; place in both.
total   = pf.dst                ; width so far, a word
room    = total+2               ; characters that go in the buffer
break   = total+3               ; where the last run of spaces starts, or $FF
gap     = total+4               ; not 0 in such a run
limit   = total+5               ; in fixed pitch: characters that fit in the width

extra   .byte 0                 ; pf_wrap_styled: pixels that a glyph gets wider

        .def :pf_wrap = *
        sta room
        dec room
        jsr pf.pitch
        sta total
        lda fwidths
        sta width
        lda fwidths+1
        sta width+1
        ldy #$FF
        sty break
        iny
        sty gap
        lda (pf_str),y
        bne wr_start
        sta (pf_ptr),y
        tax
        rts

wr_start
        lda total
        beq wr_own
        jmp wr_fixed
wr_own  sty total
        sty total+1
wr_next lda (pf_str),y
        beq wr_end
        cmp #PF_NEWLINE
        beq wr_end
        cmp #32
        bne wr_copy
        ldx gap
        bne wr_copy
        sty break
        inc gap
wr_copy cpy room
        bcs wr_full
        sta (pf_ptr),y
        sec
        sbc pf.first
        cmp pf.count
        bcs wr_fits
        tax
width = *+1
        lda $FFFF,x
        beq wr_fits
        bpl @+
        jsr pf.wide_width
@       clc
        adc extra
        bcc @+
        inc total+1
        clc
@       adc total
        sta total
        bcc wr_fits
        inc total+1
wr_fits lda (pf_str),y
        cmp #32                 ; spaces can go over the edge
        beq wr_on
        lda pf_x
        cmp total
        lda pf_x+1
        sbc total+1
        bcc wr_full
        lda #0
        sta gap
wr_on   iny
        bne wr_next             ; always: room is at most 254

wr_full ldx break               ; back to the last spaces
        inx
        bne wr_break
        tya                     ; or split the word, but take something
        bne wr_cut
        iny
        bne wr_cut              ; always
wr_end  lda gap
        beq wr_cut
wr_break
        ldy break
wr_cut  lda #0
        sta (pf_ptr),y
wr_skip lda (pf_str),y
        cmp #32
        bne wr_rest
        jsr wr_more
        bne wr_skip             ; always
wr_rest cmp #PF_NEWLINE
        bne @+
        jsr wr_more
@       tya
        ldx pf_str+1
        clc
        adc pf_str
        bcc @+
        inx
@       rts
wr_more iny
        bne @+
        inc pf_str+1
@       rts

; All glyphs have the same width: divide, and count characters instead of adding up widths
wr_fixed
        clc
        adc extra
        bcc @+
        jmp wr_own              ; too wide for this
@       sta total
        ldx #0
        lda pf_x
wr_divide
        sec
        sbc total
        bcs wr_goes
        ldy pf_x+1
        beq wr_divided
        dec pf_x+1
wr_goes inx
        cpx #255                ; more than a line has
        bcc wr_divide
wr_divided
        stx limit
        ldy #0
wr_fnext
        lda (pf_str),y
        beq wr_end
        cmp #PF_NEWLINE
        beq wr_end
        cmp #32
        bne wr_fcopy
        ldx gap
        bne wr_fcopy
        sty break
        inc gap
wr_fcopy
        cpy room
        bcs wr_full
        sta (pf_ptr),y
        cmp #32                 ; spaces can go over the edge
        beq wr_fon
        cpy limit
        bcs wr_full
        ldx #0
        stx gap
wr_fon  iny
        bne wr_fnext            ; always: room is at most 254

        .ifdef pf_draw_styled
        .def :pf_wrap_styled = *
        pha
        jsr pf_st.get_style
        lda pf_st.lead          ; the line gets this much wider,
        clc
        adc pf_st.lean
        eor #$FF
        sec
        adc pf_x
        sta pf_x
        bcs @+
        lda pf_x+1
        bne ws_high
        sta pf_x                ; not even room for that
        beq @+                  ; always
ws_high dec pf_x+1
@       lda pf_st.extra         ; and each glyph this much
        sta extra
        pla
        jsr pf_wrap
        ldy #0
        sty extra
        rts
        .endif

        .endl
