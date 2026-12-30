; As driver.s, for tests/run_modes.py: the screen is STRIDE bytes a line and LINES lines. Built
; plain or with PF_ALL, PF_GR15 or PF_GR8. A case is the calls to make before drawing, 20 bytes:
; mode, style ($80: don't call pf_set_style), the clip rectangle, font, x, y, text, colors,
; flags, graphics ($FF: don't call pf_set_graphics), stride (0: don't call pf_set_stride);
; with BOX, 24: then the box's width, height and spacing, and x, y are its top left.
;   flags  bits 0-1: call pf_set_colors never (0), first (1), after pf_set_mode (2) or
;                    just before drawing (3)
;          bit 2: don't call pf_set_mode
;          bit 3: don't call pf_set_font
;          bits 4-5, with SCREENS: call pf_set_screen never (0) or with screen + offsets
;          bit 6: don't call pf_set_clip
;          bit 7: call pf_set_graphics and pf_set_stride after the mode and font, not before
; TIMING: only the calls, for sim65 -c. Otherwise after each case it writes the screen with
; GUARD bytes on both sides of it, and the text's width, or with BOX where in the text the
; rest starts ($FFFF: all was drawn).
; INITS, SETS, SWITCHES: only call pf_init, pf_set_colors or pf_set_graphics (GRAPHICS SWITCH)
; that many times.
.include "propfont.inc"
.ifdef STYLED
.include "pf_style.inc"
.endif
.ifdef BOX
.include "pf_wrap.inc"
FIELDS = 22
.else
FIELDS = 18
.endif
.if .defined(PF_ALL) .or .defined(PF_GR15) .or .defined(PF_GR8)
MODES = 1
.endif
.if .defined(PF_ALL) .or .defined(PF_GR15)
COLOR = 1
.endif
.import exit
.importzp c_sp
.export startup
_write = $FFF7
SIZE   = LINES*STRIDE
REGION = SIZE+2*GUARD

.macro COLORS when
.ifdef COLOR
        lda flags
        and #3
        cmp #when
        bne :+
        lda colors
        jsr pf_set_colors
:
.endif
.endmacro

.macro SCREEN_POINTER
        lda #<screen
        sta pf_ptr
        lda #>screen
        sta pf_ptr+1
.endmacro

.macro GRAPHICS_AND_STRIDE late
.ifdef MODES
        .local no_graphics, no_stride
        lda flags
        and #$80
        cmp #late
        bne no_stride
        lda graphics
        cmp #$FF
        beq no_graphics
        jsr pf_set_graphics
no_graphics:
        lda bytes
        beq no_stride
        jsr pf_set_stride
no_stride:
.endif
.endmacro

.zeropage
p:      .res 2
q:      .res 2

.segment "STARTUP"
startup:
        cld
        ldx #$FF
        txs
        SCREEN_POINTER
        jsr pf_init
.ifdef INITS
        .repeat INITS
        SCREEN_POINTER
        jsr pf_init
        .endrepeat
        lda #0
        jmp exit
.endif
.ifdef SETS
        .repeat SETS
        lda #$31
        jsr pf_set_colors
        .endrepeat
        lda #0
        jmp exit
.endif
.ifdef SWITCHES
        .repeat SWITCHES
        lda #SWITCH
        jsr pf_set_graphics
        .endrepeat
        lda #0
        jmp exit
.endif
        lda #<cases
        sta p
        lda #>cases
        sta p+1
nextcase:  ldy #0
        lda (p),y
        cmp #$FF
        bne :+
        lda #0
        jmp exit
:       sta m
        iny
        lda (p),y
        sta style
.ifndef TIMING
        ldx #0                  ; background pattern
        lda #<region
        sta q
        lda #>region
        sta q+1
@fill:  ldy #0
@f:     tya
        eor pat,x
        sta (q),y
        iny
        bne @f
        inc q+1
        inx
        cpx #>(REGION+255)
        bne @fill
.endif
        ldy #2
        ldx #0
@clip:  lda (p),y               ; the fields from the clip rectangle on
        sta clip,x
        iny
        inx
        cpx #FIELDS
        bne @clip
.ifdef SCREENS
        lda flags
        lsr a
        lsr a
        lsr a
        lsr a
        and #3
        beq :+
        tax
        lda offsets-1,x
        clc
        adc #<screen
        sta pf_ptr
        lda #>screen
        adc #0
        sta pf_ptr+1
        jsr pf_set_screen
:
.endif
        COLORS 1
        GRAPHICS_AND_STRIDE 0
.ifdef STYLED
        lda style
        bmi :+
        jsr pf_set_style
:
.endif
        lda flags
        and #4
        bne :+
        lda m
        jsr pf_set_mode
:       COLORS 2
        lda flags
        and #8
        bne :+
        lda clip+6
        sta pf_ptr
        lda clip+7
        sta pf_ptr+1
        jsr pf_set_font
:       COLORS 3
        GRAPHICS_AND_STRIDE $80
        lda flags
        and #$40
        bne :+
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
:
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
.ifdef BOX
        lda clip+18
        sta pf_box_w
        lda clip+19
        sta pf_box_w+1
        lda clip+20
        sta pf_box_h
        lda clip+21
        sta pf_box_step
.ifdef STYLED
        jsr pf_draw_box_styled
.else
        jsr pf_draw_box
.endif
        cpx #0
        bne :+
        lda #$FF
        tax
        bne @rest
:       sec
        sbc clip+12
        tay
        txa
        sbc clip+13
        tax
        tya
@rest:  sta region+REGION
        stx region+REGION+1
.else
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
.ifndef TIMING
        sta region+REGION
        stx region+REGION+1
.endif
.endif
.ifndef TIMING
        lda #<args
        sta c_sp
        lda #>args
        sta c_sp+1
        lda #<region
        sta args
        lda #>region
        sta args+1
        lda #1
        sta args+2
        lda #0
        sta args+3
        lda #<(REGION+2)
        ldx #>(REGION+2)
        jsr _write
.endif
        lda p
        clc
        adc #FIELDS+2
        sta p
        bcc :+
        inc p+1
:       jmp nextcase

.bss
m:      .res 1
style:  .res 1
clip:   .res 14
colors: .res 1                  ; these follow clip
flags:  .res 1
graphics:
        .res 1
bytes:  .res 1
        .res FIELDS-18
args:   .res 4
region: .res GUARD
screen: .res SIZE+GUARD+256
.rodata
pat:    .repeat 32,i
        .byte (i*37+11)&255
        .endrepeat
offsets:
        .byte 0, 127, 80
.include "cases.inc"
