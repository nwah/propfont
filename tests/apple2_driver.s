; Runs the cases in cases.inc under sim65 and writes the screen after each.
.include "propfont.inc"
.ifdef STYLED                   ; the style is in the mode's high 5 bits
.include "pf_style.inc"
.endif
.import exit
.importzp c_sp
.export startup
_write = $FFF7
SIZE = $2000
screen = $C000                  ; page aligned, as on the real machine
.import __BSS_RUN__, __BSS_SIZE__
.assert __BSS_RUN__ + __BSS_SIZE__ <= screen, lderror, "the cases reach into the screen"

.zeropage
p:      .res 2
q:      .res 2

.segment "STARTUP"
startup:
        cld
        ldx #$FF
        txs
        lda #<screen
        sta pf_ptr
        lda #>screen
        sta pf_ptr+1
        jsr pf_init
        lda #<cases
        sta p
        lda #>cases
        sta p+1
@case:  ldy #0
        lda (p),y
        cmp #$FF
        bne :+
        lda #0
        jmp exit
:       sta m
.if FILL
        ldx #0                  ; background pattern
        lda #<screen
        sta q
        lda #>screen
        sta q+1
@fill:  ldy #0
@f:     tya
        eor pat,x
        sta (q),y
        iny
        bne @f
        inc q+1
        inx
        cpx #>(SIZE+255)
        bne @fill
.endif
        ldy #1
        ldx #0
@clip:  lda (p),y               ; l, r, t, b
        sta clip,x
        iny
        inx
        cpx #14
        bne @clip
        lda clip
        sta pf_clip_l
        lda clip+1
        sta pf_clip_l+1
        lda clip+2
        sta pf_clip_r
        lda clip+3
        sta pf_clip_r+1
        lda clip+4
        sta pf_clip_t
        lda clip+5
        sta pf_clip_b
        jsr pf_set_clip
.ifdef STYLED
        lda m
        lsr a
        lsr a
        lsr a
        jsr pf_set_style
        lda m
        and #7
        sta m
.endif
        lda m
        jsr pf_set_mode
.ifdef STYLED                   ; drawing must not lose the font: only set another one
        lda clip+6
        cmp font
        bne :+
        lda clip+7
        cmp font+1
        beq @same
:       lda clip+7
        sta font+1
        lda clip+6
        sta font
.endif
        lda clip+6
        sta pf_ptr
        lda clip+7
        sta pf_ptr+1
        jsr pf_set_font
@same:
        lda clip+8
        sta pf_x
        lda clip+9
        sta pf_x+1
        lda clip+10
        sta pf_y
        lda clip+11
        sta pf_y+1
        lda clip+12
        sta pf_str
        lda clip+13
        sta pf_str+1
.ifdef STYLED
        jsr pf_draw_styled
.else
        jsr pf_draw
.endif
        lda clip+12
        sta pf_str
        lda clip+13
        sta pf_str+1
.ifdef STYLED
        jsr pf_styled_width
.else
        jsr pf_text_width
.endif
        sta screen+SIZE
        stx screen+SIZE+1
.if FILL
        lda #<args
        sta c_sp
        lda #>args
        sta c_sp+1
        lda #<screen
        sta args
        lda #>screen
        sta args+1
        lda #1
        sta args+2
        lda #0
        sta args+3
        lda #<(SIZE+2)
        ldx #>(SIZE+2)
        jsr _write
.endif
        lda p
        clc
        adc #15
        sta p
        bcc :+
        inc p+1
:       jmp @case

.bss
m:      .res 1
font:   .res 2
clip:   .res 14
args:   .res 4
.rodata
pat:    .repeat 33,i
        .byte (i*37+11)&255
        .endrepeat
.include "cases.inc"
