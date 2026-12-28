; Proportional fonts from 8x8 character sets (Mad-Assembler version): an optional module,
; for propfont.asm. Destroys A, X and Y.
;
;       pf_from_charset         ; pf_ptr = PF_CHARSET_SIZE-byte buffer, pf_str = 1K Atari
;                               ; character set, such as the ROM's at $E000: characters 32-127
;       pf_from_intl_charset    ; the same for an international set, such as the XL/XE ROM's at
;                               ; $CC00, PF_INTL_CHARSET_SIZE-byte buffer: characters 1-128. Code 0
;                               ; (a acute) is 128, as 0 ends a string
;
; Blank columns are trimmed, one is added on the right. Glyphs that use all 8 get no gap.
; Neither selects the font: call pf_set_font next.

PF_CHARSET_SIZE      = 4+96+96*8
PF_INTL_CHARSET_SIZE = 4+128+128*8

        .local pf_ch

SPACE   = 4                     ; width of an empty glyph

; Only used between calls to pf_draw
src     = pf.dst                ; a word
row     = src+2                 ; a word

        .def :pf_from_intl_charset = *
        ldx #7
        jmp make
        .def :pf_from_charset = *
        ldx #3
        jmp make

; X = the last byte of a font header in headers
make    ldy #3
mk_head lda headers,x
        sta (pf_ptr),y
        dex
        dey
        bpl mk_head
        ldy #1
        lda (pf_ptr),y
        sta code
        iny
        lda (pf_ptr),y
        sta count
        lda pf_ptr              ; past the header: widths
        clc
        adc #4
        sta pf_ptr
        bcc @+
        inc pf_ptr+1
@       lda #0
        sta glyph

mk_glyph
        lda code
        jsr locate
        lda #0                  ; columns in use
        ldy #7
mk_or   ora (src),y
        dey
        bpl mk_or
        ldx #0
        cmp #0
        bne mk_lead
        lda #SPACE
        bne mk_store
mk_lead asl @
        bcs mk_width
        inx
        bne mk_lead
mk_width
        ldy #1                  ; the column just shifted out, and the rest
mk_more cmp #0
        beq mk_gap
        iny
        asl @
        jmp mk_more
mk_gap  cpy #8
        bcs @+
        iny
@       tya
mk_store
        stx trim
        ldy glyph
        sta (pf_ptr),y

        lda pf_ptr
        clc
        adc count
        sta row
        lda pf_ptr+1
        adc #0
        sta row+1
        lda #0
        sta tally
mk_row  ldy tally
        lda (src),y
        ldx trim
        beq mk_put
mk_shift
        asl @
        dex
        bne mk_shift
mk_put  ldy glyph
        sta (row),y
        lda row
        clc
        adc count
        sta row
        bcc @+
        inc row+1
@       inc tally
        lda tally
        cmp #8
        bne mk_row
        inc code
        inc glyph
        lda glyph
        cmp count
        beq mk_done
        jmp mk_glyph
mk_done rts

; A = character -> src = its 8 rows
locate  and #$7F                ; its place in the set: 0-31 are at 64, 32-95 at 0,
        cmp #96                 ; 96-127 at 96
        bcs @+
        adc #64
        cmp #96
        bcc @+
        sbc #96
@       ldy #0
        sty src+1
        asl @
        rol src+1
        asl @
        rol src+1
        asl @
        rol src+1
        clc
        adc pf_str
        sta src
        lda src+1
        adc pf_str+1
        sta src+1
        rts

headers .byte 8, 32, 96, 7
        .byte 8, 1, 128, 7

        .ifdef PF_BSS
code_end = *
        org :?pf_bss
        .endif
glyph   .ds 1
code    .ds 1                   ; its character
count   .ds 1
trim    .ds 1
tally   .ds 1
        .ifdef PF_BSS
        .def :?pf_bss = *
        org code_end
        .endif

        .endl
