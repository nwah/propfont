; propfont demo: proportional text in GR.8 made from the ROM character set.
; Shows the drawing modes, clipping and one-pixel positions, then times itself.
; make fontdemo FONT=file uses a font file (8-12 rows, ASCII) instead.

.include "atari.inc"
.include "propfont.inc"
.export start

WHITE = 14

.ifndef LH
LH = 8                          ; line height: the font's
.endif
.assert LH >= 8 && LH <= 12, error, "the demo's layout needs a font of 8-12 rows"
Y1     = LH+6                   ; three lines of text
Y2     = Y1+LH+2
Y3     = Y2+LH+2
YMODES = Y3+LH+8                ; heading, then a 16-line panel
YPANEL = YMODES+LH+2
YMODE  = YPANEL+(16-LH)/2
YPOS   = YPANEL+24              ; heading, then two columns
YSTAIR = YPOS+LH+4
STAIRS = (170-YSTAIR)/LH

.macro FONTAT addr
        lda #<(addr)
        sta pf_ptr
        lda #>(addr)
        sta pf_ptr+1
.endmacro
.macro TEXT xx, yy, string
        .local s
        .pushseg
        .rodata
s:      .byte string, 0
        .popseg
        DRAW xx, yy, s
.endmacro
.macro DRAW xx, yy, s
        lda #<(xx)
        sta pf_x
        lda #>(xx)
        sta pf_x+1
        lda #<(yy)
        sta pf_y
        lda #>(yy)
        sta pf_y+1
        lda #<(s)
        sta pf_str
        lda #>(s)
        sta pf_str+1
        jsr pf_draw
.endmacro
.macro MODE m
        lda #m
        jsr pf_set_mode
.endmacro
.macro CLIP l, t, r, b
        lda #<(l)
        sta pf_clip_l
        lda #>(l)
        sta pf_clip_l+1
        lda #<(r)
        sta pf_clip_r
        lda #>(r)
        sta pf_clip_r+1
        lda #t
        sta pf_clip_t
        lda #b
        sta pf_clip_b
        jsr pf_set_clip
.endmacro

.zeropage
line:   .res 2
n:      .res 1
k:      .res 1
yline:  .res 1

.bss
.ifndef FONTFILE
font:   .res PF_CHARSET_SIZE
.endif
frames: .res 2
chars:  .res 3

.segment "EXEHDR"
        .word $FFFF
        .import __MAIN_START__, __BSS_LOAD__
        .word __MAIN_START__, __BSS_LOAD__-1
.segment "AUTOSTRT"
        .word RUNAD, RUNAD+1, start

.code
start:  ldx #$60                ; GRAPHICS 8+16
        lda #CLOSE
        sta ICCOM,x
        jsr CIOV
        ldx #$60
        lda #OPEN
        sta ICCOM,x
        lda #<sname
        sta ICBAL,x
        lda #>sname
        sta ICBAH,x
        lda #12
        sta ICAX1,x
        lda #8
        sta ICAX2,x
        jsr CIOV
        lda #0
        sta COLOR2
        sta COLOR4
        lda #WHITE
        sta COLOR1

.ifndef FONTFILE
        FONTAT font
        lda #<$E000
        sta pf_str
        lda #>$E000
        sta pf_str+1
        jsr pf_from_charset
.endif
        lda SAVMSC
        sta pf_ptr
        lda SAVMSC+1
        sta pf_ptr+1
        jsr pf_init
        FONTAT font
        jsr pf_set_font

        jsr bench               ; fills the screen, then we draw over it
        jsr clear

        MODE PF_INVERT
        DRAW 0, 0, title
        MODE PF_COPY
        TEXT 8, Y1, "The quick brown fox jumps over the lazy dog."
        TEXT 8, Y2, "Will it fit? Illinois, little, William: narrow letters"
        TEXT 8, Y3, "MMMM WWWW: wide ones"

        TEXT 8, YMODES, "Drawing modes"
        jsr stripes
        MODE PF_OR
        TEXT 20, YMODE, "OR"
        MODE PF_COPY
        TEXT 70, YMODE, "COPY"
        MODE PF_INVERT
        TEXT 124, YMODE, " INVERT "
        MODE PF_XOR
        TEXT 200, YMODE, "XOR"
        MODE PF_ERASE
        TEXT 258, YMODE, "ERASE"

        MODE PF_COPY
        TEXT 8, YPOS, "Any pixel position"
        lda #0
        sta n
        lda #YSTAIR
        sta k
@stair: lda n                   ; one pixel right each line
        clc
        adc #8
        sta pf_x
        lda #0
        sta pf_x+1
        sta pf_y+1
        lda k
        sta pf_y
        clc
        adc #LH
        sta k
        lda #<step
        sta pf_str
        lda #>step
        sta pf_str+1
        jsr pf_draw
        inc n
        lda n
        cmp #STAIRS
        bne @stair

        TEXT 170, YPOS, "Clipped to a window"
        CLIP 171, YSTAIR+1, 299, YSTAIR+54
        MODE PF_INVERT
        lda #0
        sta n
        lda #YSTAIR-3
        sta k
@win:   lda n                   ; starts left of the window and leaves it right
        asl a
        asl a
        eor #$FF
        clc
        adc #<171
        sta pf_x
        lda #0
        sta pf_x+1
        sta pf_y+1
        lda k
        sta pf_y
        clc
        adc #LH
        sta k
        lda #<long
        sta pf_str
        lda #>long
        sta pf_str+1
        jsr pf_draw
        inc n
        lda n
        cmp #57/LH+1
        bne @win
        CLIP 0, 0, 320, 192

        MODE PF_COPY
        DRAW 8, 172, rate
@stop:  lda #0
        sta ATRACT
        jmp @stop

; Fill the screen with text 8 times, timed with the frame counter.
LINES = 192/LH
PASSES = 8
bench:  lda #0
        sta chars
        sta chars+1
        sta chars+2
        lda #PASSES
        sta k
        lda RTCLOK+2            ; start on a frame
@sync:  cmp RTCLOK+2
        beq @sync
        lda #0
        sta RTCLOK+1
        sta RTCLOK+2
@pass:  lda #0
        sta n
        sta yline
@line:  lda #0
        sta pf_x
        sta pf_x+1
        sta pf_y+1
        lda yline
        sta pf_y
        clc
        adc #LH
        sta yline
        lda k                   ; a different text each pass
        and #1
        beq :+
        lda #<body
        ldx #>body
        bne @go
:       lda #<body2
        ldx #>body2
@go:    sta pf_str
        stx pf_str+1
        jsr pf_draw
        inc n
        lda n
        cmp #LINES
        bne @line
        dec k
        bne @pass
@read:  lda RTCLOK+1
        ldx RTCLOK+2
        cmp RTCLOK+1
        bne @read
        sta frames+1
        stx frames

; characters a second = characters * frames a second / frames
TOTAL = (BODY1+BODY2) * LINES * PASSES / 2
        lda PAL
        and #$0E
        beq @pal
        lda #<(TOTAL*60)
        ldx #>(TOTAL*60)
        ldy #^(TOTAL*60)
        bne @div
@pal:   lda #<(TOTAL*50)
        ldx #>(TOTAL*50)
        ldy #^(TOTAL*50)
@div:   sta chars
        stx chars+1
        sty chars+2
        ldx #24                 ; chars / frames, remainder in line
        lda #0
        sta line
        sta line+1
@bit:   asl chars
        rol chars+1
        rol chars+2
        rol line
        rol line+1
        lda line
        sec
        sbc frames
        tay
        lda line+1
        sbc frames+1
        bcc :+
        sta line+1
        sty line
        inc chars
:       dex
        bne @bit

        ldx #0                  ; to decimal, without leading zeros
        ldy #0
        sty n
@digit: lda #'0'
        sta k
@sub:   lda chars
        sec
        sbc pow,x
        pha
        lda chars+1
        sbc pow+1,x
        bcc @next
        sta chars+1
        pla
        sta chars
        inc k
        bne @sub
@next:  pla
        lda k
        cmp #'0'
        bne @put
        cpy #0
        beq @skip
@put:   sta digits,y
        iny
@skip:  inx
        inx
        cpx #10
        bne @digit
        ldx #0                  ; the rest of the sentence, with its 0
@rest:  lda after,x
        sta digits,y
        iny
        inx
        cpx #AFTER
        bne @rest
        rts

; Clear the 7680 bytes of the screen.
clear:  lda SAVMSC
        sta line
        lda SAVMSC+1
        sta line+1
        ldx #30
        ldy #0
        tya
@byte:  sta (line),y
        iny
        bne @byte
        inc line+1
        dex
        bne @byte
        rts

; 16 lines from YPANEL: dots on the left, solid on the right
stripes:
        lda SAVMSC
        clc
        adc #<(YPANEL*40)
        sta line
        lda SAVMSC+1
        adc #>(YPANEL*40)
        sta line+1
        ldx #16
@line:  ldy #39
@byte:  lda #$FF
        cpy #30
        bcs @put
        txa                     ; every fourth pixel, every other line
        and #1
        beq @put
        lda #$22
@put:   sta (line),y
        dey
        bpl @byte
        lda line
        clc
        adc #40
        sta line
        bcc :+
        inc line+1
:       dex
        bne @line
        rts

.rodata
.ifdef FONTFILE
font:   .incbin "font.pf"
.endif
sname:  .byte "S:", $9B
title:  .byte "  propfont: proportional text for the Atari 8-bit"
        .res 160, ' '           ; to the right edge, however narrow a space is
        .byte 0
after:  .byte " characters a second.", 0
AFTER = * - after
rate:   .byte "This machine draws "
digits: .res 5+AFTER
step:   .byte "One pixel at a time", 0
long:   .byte "This line is wider than the window it is drawn in", 0
body:   .byte "It was the best of times, it was the worst of times", 0
BODY1 = * - body - 1
body2:  .byte "Pack my box with five dozen liquor jugs, says Jack", 0
BODY2 = * - body2 - 1
pow:    .word 10000, 1000, 100, 10, 1
