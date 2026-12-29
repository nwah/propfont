; For the screen.inc of machines with 8 pixels in a byte, the leftmost in bit 7: the
; Atari and the C64.
; PF_TABLES is how many K of them there are, for more speed or more memory:
;   4  page n is byte >> n, page n+8 is byte << (8-n), what is left for the next
;      screen byte
;   2  page n is byte rotated right n times, which has both parts: masks take them apart
;   0  none: code rotates the byte

PIXELS      = 8                 ; in a byte
ALL         = $FF               ; a byte with all of them set
TABLE_PAGES = PF_TABLES*4

.if PF_TABLES = 4
.macro SET_SHIFT                ; A = shift -> now, later. Keeps X
        clc
        adc page
        sta now+1
        adc #8
        sta later+1
.endmacro
.else
.macro SET_SHIFT                ; A = shift -> now or rotate, and the masks in later. Keeps X
        tay
.if PF_TABLES = 2
        clc
        adc page
        sta now+1
.else
        lda turnlo,y
        sta rotate+1
        lda turnhi,y
        sta rotate+2
.endif
        lda startmask,y         ; the pixels for this screen byte
        sta later
        eor #ALL                ; and for the next one
        sta later+1
.endmacro
.endif

.code
; Build the tables from page X on.
build_tables:
.if PF_TABLES = 4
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
.elseif PF_TABLES = 2
        lda #0
        sta now                 ; the pages are aligned: low bytes stay 0
        sta tmp
        stx now+1
        tay
@id:    tya                     ; shift 0: the byte itself
        sta (now),y
        iny
        bne @id
        ldx #7
@page:  lda now+1               ; each next page is turned one more
        sta tmp+1
        inc now+1
@byte:  lda (tmp),y
        lsr a
        bcc :+
        ora #$80
:       sta (now),y
        iny
        bne @byte
        dex
        bne @page
.endif
        rts

.if PF_TABLES = 0
; Rotate A right by the current shift. Keeps X and Y.
rotate: jmp $FFFF
turn3:  asl a                   ; 5 to the left: 1, and on to 4
        adc #0
turn4:  asl a                   ; each three of these turn it 2 to the left
        adc #$80
        rol a
turn6:  asl a
        adc #$80
        rol a
turn0:  rts
turn5:  asl a
        adc #$80
        rol a
turn7:  asl a
        adc #0
        rts
turn2:  lsr a
        bcc turn1
        ora #$80
turn1:  lsr a
        bcc :+
        ora #$80
:       rts
.endif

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
.if PF_TABLES = 0
turnlo: .byte <turn0,<turn1,<turn2,<turn3,<turn4,<turn5,<turn6,<turn7
turnhi: .byte >turn0,>turn1,>turn2,>turn3,>turn4,>turn5,>turn6,>turn7
.endif
startmask: .byte $FF,$7F,$3F,$1F,$0F,$07,$03,$01
endmask: .byte $00,$80,$C0,$E0,$F0,$F8,$FC,$FE,$FF
