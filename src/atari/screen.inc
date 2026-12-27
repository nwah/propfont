; The Atari's GRAPHICS 8 screen, for ../cc65/propfont.s: 8 pixels in a byte, the
; leftmost in bit 7, and lines one after the other.
; Page n of the tables is byte >> n, page n+8 is byte << (8-n), what is left for
; the next screen byte.

PIXELS      = 8                 ; in a byte
ALL         = $FF               ; a byte with all of them set
SCRATCH     = 48                ; longest line in bytes
TABLE_PAGES = 16

.macro SET_SHIFT                ; A = page + shift, carry clear -> now, later
        sta now+1
        adc #8
        sta later+1
.endmacro

.macro NEXT_LINE                ; yy + 1, and pf_ptr = its address. Keeps X.
        lda yy+1
        bne :+                  ; not on the screen yet
        lda pf_ptr
        clc
        adc stride
        sta pf_ptr
        bcc :+
        inc pf_ptr+1
:       inc yy
        bne :+
        inc yy+1
:
.endmacro

.bss
stride: .res 1

.code
; Build the tables from page X on.
setup:  lda #40
        sta stride
        lda #0
        sta now                 ; the pages are aligned: low bytes stay 0
        sta later
        sta tmp
        sta pf_ptr
        stx now+1
        txa
        clc
        adc #8
        sta later+1
        ldy #0
@id:    tya                     ; shift 0: the byte itself, and nothing
        sta (now),y
        lda #0
        sta (later),y
        iny
        bne @id
        ldx #7
@page:  lda now+1               ; each next page is one more shift
        sta tmp+1
        inc now+1
        lda later+1
        sta pf_ptr+1
        inc later+1
@byte:  lda (tmp),y
        lsr a
        sta (now),y
        lda (pf_ptr),y
        ror a
        sta (later),y
        iny
        bne @byte
        dex
        bne @page
        rts

pf_set_stride:
        sta stride
        rts

; A/X = x -> A = x / 8 rounded down, Y = the rest. Destroys tmp.
column: pha
        and #7
        tay
        pla
        lsr a
        lsr a
        lsr a
        sta tmp
        txa
        asl a
        asl a
        asl a
        asl a
        asl a
        ora tmp
        rts

; A = line -> pf_ptr = its address on the screen. Destroys tmp.
line:   sta tmp
        lda #0                  ; A:pf_ptr = line * stride
        sta pf_ptr
        ldx #8
@mul:   asl pf_ptr
        rol a
        asl tmp
        bcc :+
        pha
        lda pf_ptr
        clc
        adc stride
        sta pf_ptr
        pla
        adc #0
:       dex
        bne @mul
        tay
        lda pf_ptr
        clc
        adc screen
        sta pf_ptr
        tya
        adc screen+1
        sta pf_ptr+1
        rts

.rodata
startmask: .byte $FF,$7F,$3F,$1F,$0F,$07,$03,$01
endmask: .byte $00,$80,$C0,$E0,$F0,$F8,$FC,$FE,$FF
