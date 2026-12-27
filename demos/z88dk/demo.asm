; propfont demo for the MSX, ZX Spectrum and Coleco Adam: proportional text from a font of
; 8-12 rows. Shows the drawing modes, clipping and one-pixel positions, and times itself.
; build.inc (made by the Makefile) defines LH, the font's height. The machine's
; demo.inc has:
;   demo_screen     set up the screen
;   demo_clear      clear it
;   demo_poke       A = 8 pixels for line C, B = 32 for the first column, 1 for the last
;   demo_hz         -> A = 5 or 6: tens of frames a second
;   FRAMES          the system's frame counter
;   title           last, without the 0 at its end

    INCLUDE "propfont.inc"
    INCLUDE "build.inc"
IFDEF __ADAM__                      ; z88dk starts it, and its stack is up there
    PUBLIC _main
    defc _main = start
ELSE
    PUBLIC PF_WORK
    defc PF_WORK = $C000
ENDIF

    defc Y1     = LH+6              ; three lines of text
    defc Y2     = Y1+LH+2
    defc Y3     = Y2+LH+2
    defc YMODES = Y3+LH+8           ; heading, then a 16-line panel
    defc YPANEL = YMODES+LH+2
    defc YMODE  = YPANEL+(16-LH)/2
    defc YPOS   = YPANEL+24         ; heading, then two columns
    defc YSTAIR = YPOS+LH+4
    defc YRATE  = 190-LH
    defc STAIRS = (YRATE-2-YSTAIR)/LH

MACRO TEXT xx, yy, string
    ld de,xx
    ld bc,yy
    ld hl,string
    call pf_draw
ENDM
MACRO MODE m
    ld a,m
    call pf_set_mode
ENDM
MACRO CLIP l, t, r, b
    ld hl,l
    ld (pf_clip_l),hl
    ld hl,r
    ld (pf_clip_r),hl
    ld a,t
    ld (pf_clip_t),a
    ld a,b
    ld (pf_clip_b),a
    call pf_set_clip
ENDM

start:
    call demo_screen
    ld hl,PF_SCREEN
    call pf_init
    ld hl,font
    call pf_set_font

    call bench                      ; fills the screen, then we draw over it
    call demo_clear

    MODE PF_INVERT
    TEXT 0, 0, title
    MODE PF_COPY
    TEXT 6, Y1, s_fox
    TEXT 6, Y2, s_narrow
    TEXT 6, Y3, s_wide

    TEXT 6, YMODES, s_modes
    call stripes
    MODE PF_OR
    TEXT 14, YMODE, s_or
    MODE PF_COPY
    TEXT 48, YMODE, s_copy
    MODE PF_INVERT
    TEXT 98, YMODE, s_invert
    MODE PF_XOR
    TEXT 158, YMODE, s_xor
    MODE PF_ERASE
    TEXT 200, YMODE, s_erase

    MODE PF_COPY
    TEXT 6, YPOS, s_any
    ld b,STAIRS
    ld de,6
    ld hl,YSTAIR
stair:                              ; one pixel right each line
    push bc
    push de
    push hl
    ld b,h
    ld c,l
    ld hl,s_step
    call pf_draw
    pop hl
    ld de,LH
    add hl,de
    pop de
    inc de
    pop bc
    djnz stair

    TEXT 134, YPOS, s_clip
    CLIP 135, YSTAIR+1, 245, YSTAIR+STAIRS*LH-1
    MODE PF_INVERT
    ld b,STAIRS+1
    ld de,135
    ld hl,YSTAIR-3
window:                             ; starts left of the window and leaves it right
    push bc
    push de
    push hl
    ld b,h
    ld c,l
    ld hl,s_long
    call pf_draw
    pop hl
    ld de,LH
    add hl,de
    pop de
    dec de
    dec de
    dec de
    dec de
    pop bc
    djnz window
    CLIP 0, 0, 256, 192

    MODE PF_COPY
    TEXT 6, YRATE, s_rate
stop:
    halt
    jr stop

; Fill the screen with text 8 times, timed with the system's frame counter.
    defc LINES  = 192/LH
    defc PASSES = 8
bench:
    ld hl,FRAMES
    ld a,(hl)
be_sync:                            ; start on a frame
    cp (hl)
    jr z,be_sync
    ld hl,0
    ld (FRAMES),hl
    ld b,PASSES
be_pass:
    push bc
    ld hl,body
    bit 0,b                         ; a different text each pass
    jr nz,be_text
    ld hl,body2
be_text:
    ld bc,0
be_line:
    push bc
    push hl
    ld de,0
    call pf_draw
    pop hl
    pop bc
    ld a,c
    add a,LH
    ld c,a
    cp LINES*LH
    jr nz,be_line
    pop bc
    djnz be_pass
    ld hl,(FRAMES)
    ld (frames),hl

; characters a second = characters * frames a second / frames
    defc TOTAL = (body_end-body+body2_end-body2-2)*LINES*PASSES/2
    ex de,hl
    call demo_hz
    ld b,a
    ld hl,TOTAL*10 % 65536
    ld a,TOTAL*10 / 65536
    ld ix,0                         ; C:IX = total * 10 * (6 or 5)
    ld c,0
    push de
    ex de,hl
    ld h,a
be_times:
    add ix,de
    ld a,c
    adc a,h
    ld c,a
    djnz be_times
    pop de
    ld hl,0                         ; divide by DE frames, remainder in HL
    ld b,24
be_bit:
    add ix,ix
    rl c
    adc hl,hl
    or a
    sbc hl,de
    jr nc,be_one
    add hl,de
    jr be_zero
be_one:
    inc ix
be_zero:
    djnz be_bit
    push ix
    pop hl

    ld de,digits                    ; to decimal, without leading zeros
    ld ix,pow
    ld c,0
be_digit:
    ld a,'0'-1
be_sub:
    inc a
    push de
    ld e,(ix+0)
    ld d,(ix+1)
    or a
    sbc hl,de
    jr c,be_got
    pop de
    jr be_sub
be_got:
    add hl,de
    pop de
    cp '0'
    jr nz,be_put
    bit 0,c
    jr z,be_skip
be_put:
    ld (de),a
    inc de
    ld c,1
be_skip:
    inc ix
    inc ix
    ld a,(ix+0)
    or a
    jr nz,be_digit
    ld hl,s_after                   ; the rest of the sentence
    ld bc,s_after_end-s_after
    ldir
    ret

; 16 lines from YPANEL: dots on the left, solid on the right
stripes:
    ld c,YPANEL
sr_line:
    ld b,32
sr_byte:
    ld a,b
    cp 9
    ld a,$FF
    jr c,sr_put
    ld a,c                          ; every fourth pixel, every other line
    and 1
    jr z,sr_put
    ld a,$22
sr_put:
    call demo_poke
    djnz sr_byte
    inc c
    ld a,c
    cp YPANEL+16
    jr nz,sr_line
    ret

IFDEF __MSX__
    INCLUDE "../msx/demo.inc"
ELSE
IFDEF __ADAM__
    INCLUDE "../adam/demo.inc"
ELSE
    INCLUDE "../zx/demo.inc"
ENDIF
ENDIF
    defs 128,' '              ; to the right edge, however narrow a space is
    defb 0
s_fox:    defm "The quick brown fox jumps over the lazy dog.", 0
s_narrow: defm "Will it fit? Illinois, little, William: narrow", 0
s_wide:   defm "MMMM WWWW: wide ones", 0
s_modes:  defm "Drawing modes", 0
s_or:     defm "OR", 0
s_copy:   defm "COPY", 0
s_invert: defm " INVERT ", 0
s_xor:    defm "XOR", 0
s_erase:  defm "ERASE", 0
s_any:    defm "Any pixel position", 0
s_step:   defm "One pixel at a time", 0
s_clip:   defm "Clipped to a window", 0
s_long:   defm "This line is wider than the window it is drawn in", 0
body:     defm "It was the best of times, it was the worst of times", 0
body_end:
body2:    defm "Pack my box with five dozen liquor jugs, says Jack", 0
body2_end:
pow:      defw 10000, 1000, 100, 10, 1, 0
s_after:  defm " characters a second.", 0
s_after_end:
s_rate:   defm "This machine draws "
digits:   defs 5+s_after_end-s_after
frames:   defw 0
font:     INCBIN "font.pfc"
