; For the screen.inc of machines with 8 pixels in a byte, the leftmost in bit 7: the
; Atari and the C64.
; Page n of the tables is byte >> n, page n+8 is byte << (8-n), what is left for
; the next screen byte.

PIXELS      = 8                 ; in a byte
ALL         = $FF               ; a byte with all of them set
TABLE_PAGES = 16

.macro SET_SHIFT                ; A = page + shift, carry clear -> now, later
        sta now+1
        adc #8
        sta later+1
.endmacro

.code
; Build the tables from page X on.
build_tables:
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

.rodata
startmask: .byte $FF,$7F,$3F,$1F,$0F,$07,$03,$01
endmask: .byte $00,$80,$C0,$E0,$F0,$F8,$FC,$FE,$FF
