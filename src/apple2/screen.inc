; The Apple II's hi-res screen, for ../cc65/propfont.s: 7 pixels in a byte, the
; leftmost in bit 0, and lines that are not in order.
; Page n of the tables has (byte << n) & $7F in its lower half, and in its upper
; half byte >> (7-n), what is left for the next screen byte.

PIXELS      = 7                 ; in a byte
ALL         = $7F               ; a byte with all of them set
SCRATCH     = 40                ; longest line in bytes
TABLE_PAGES = 7
.assert PF_TABLES = 4, error, "PF_TABLES is for 8-pixel bytes: these tables are half the size already"

.macro SET_SHIFT                ; A = shift -> now, later
        clc
        adc page
        sta now+1
        sta later+1
.endmacro

.macro FIRST_COLUMN             ; a column is its own offset from dst
.endmacro
.macro COLUMN_OFFSET
.endmacro

.macro NEXT_LINE                ; yy + 1, and pf_ptr = its address. Keeps X.
        .local block, done
        inc yy
        bne :+
        inc yy+1
:       lda yy
        and #7
        beq block
        lda pf_ptr+1            ; within 8 lines, each is $400 after the last
        clc
        adc #4
        sta pf_ptr+1
        bne done
block:  lda yy
        jsr line
done:
.endmacro

.code
; Build the tables from page X on.
setup:  stx now+1
        stx later+1
        lda #0                  ; the pages are aligned: low bytes stay as they are
        sta now
        sta tmp
        lda #$80
        sta later
        sta pf_ptr
        ldy #$7F
@id:    tya                     ; shift 0: the byte itself, and nothing
        sta (now),y
        lda #0
        sta (later),y
        dey
        bpl @id
        ldx #6
@page:  lda now+1               ; each next page is one more shift
        sta tmp+1
        sta pf_ptr+1
        inc now+1
        inc later+1
        ldy #$7F
@byte:  lda (tmp),y
        asl a
        cmp #$80                ; the pixel that goes over the edge
        and #$7F
        sta (now),y
        lda (pf_ptr),y
        rol a
        sta (later),y
        dey
        bpl @byte
        dex
        bne @page
        rts

; A/X = x, -259 to 511 -> A = x / 7 rounded down, Y = the rest. Destroys tmp.
column: sta tmp
        ldy #0
        txa
        bpl @divide
        lda tmp                 ; 37 bytes to the right it is positive
        clc
        adc #<(37*7)
        sta tmp
        txa
        adc #>(37*7)
        ldy #<-37
@divide:
        sty tmp+1
        ldy #8
@bit:   asl tmp
        rol a
        cmp #7
        bcc :+
        sbc #7
        inc tmp
:       dey
        bne @bit
        tay
        lda tmp
        clc
        adc tmp+1
        rts

; A = line, 0-191 -> pf_ptr = its address on the screen. Keeps X.
line:   pha
        lsr a
        lsr a
        lsr a
        tay
        lda linelo,y
        sta pf_ptr
        pla
        and #7
        asl a
        asl a
        adc linehi,y
        adc screen+1
        sta pf_ptr+1
        rts

.rodata
startmask: .byte $7F,$7E,$7C,$78,$70,$60,$40
endmask: .byte $00,$01,$03,$07,$0F,$1F,$3F,$7F

linelo: .repeat 24, i           ; every eighth line, from the start of the screen
        .byte <((i & 7) * $80 + (i / 8) * 40)
        .endrepeat
linehi: .repeat 24, i
        .byte >((i & 7) * $80 + (i / 8) * 40)
        .endrepeat
