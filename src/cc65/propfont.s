; propfont core, for every cc65 target. Self-modifying: must run from RAM. Not reentrant.
; ../mads has the same code for MADS: what changes here should change there too.
;
; Text is drawn a string at a time. cur[] holds the unfinished screen byte of
; each row; a byte goes to the screen once, when it is full. Shifts are table
; lookups: (now),y is the part of glyph byte Y that goes into this screen byte,
; (later),y what is left for the next one.
; Rows are unrolled from 15 down to 0 and entered at the font's height.
;
; What depends on the machine's screen is in its screen.inc:
;   PIXELS, ALL, SCRATCH, TABLE_PAGES, startmask, endmask
;   setup, column, line, SET_SHIFT, NEXT_LINE
;   FIRST_COLUMN (A = the first column drawn; keeps Y), and COLUMN_OFFSET, which turns
;   Y = col into its offset from dst just before it is drawn

.include "propfont.inc"

ROWS = PF_MAX_HEIGHT
.ifndef PF_TABLES
PF_TABLES = 4                   ; K of shift tables: 4, 2 or 0. See pixels8.inc
.endif

; The Atari's graphics modes: GRAPHICS 8 without any of these
.if .defined(PF_ALL) .or .defined(PF_GR15)
COLOR = 1                       ; 2 bits a pixel: GRAPHICS 15 and 7
.else
COLOR = 0
.endif
.if .defined(PF_ALL) .or .defined(PF_GR8) .or .not COLOR
MONO = 1                        ; 1 bit: GRAPHICS 8, 14 and 6
.else
MONO = 0
.endif

.zeropage
pf_ptr: .res 2
pf_str: .res 2
pf_x:   .res 2
pf_y:   .res 2
dst:    .res 2*ROWS            ; screen line of each row
cur:    .res ROWS
out:    .res ROWS
now:    .res 2                 ; tables for the current shift: this screen byte's part
later:  .res 2                 ; and the next one's. With fewer tables, both masks
shift:  .res 1
nshift: .res 1
col:    .res 1
lcol:   .res 1                 ; first and last column drawn, and their masks
rcol:   .res 1
sidx:   .res 1
keep:   .res 1
piece:  .res 1                 ; next piece of a wide glyph
tmp:    .res 2

.if PF_TABLES <> 4
.export pf_i_set_shift = style_shift
.if PF_TABLES = 0
.export pf_i_rotate = rotate
.endif
.endif
; What the optional pf_style.s and pf_wrap.s need to know. They keep nothing in zero page.
.exportzp pf_zp_free = dst, pf_zp_now = now, pf_zp_later = later
.export pf_i_first = first, pf_i_count = count, pf_i_pieces = pieces, pf_i_height = height
.export pf_i_widths = width+1, pf_i_page = page, pf_i_set_widths = sf_narrow
.export pf_i_endmask = endmask, pf_i_wide_width = wide_width
.export pf_i_pitch = pitch

.if .defined(__ATARI__)
        .include "../atari/screen.inc"
.elseif .defined(__APPLE2__)
        .include "../apple2/screen.inc"
.elseif .defined(__C64__)
        .include "../c64/screen.inc"
.endif

.bss
pf_clip_l: .res 2
pf_clip_r: .res 2
pf_clip_t: .res 1
pf_clip_b: .res 1
screen: .res 2
height: .res 1
first:  .res 1
count:  .res 1
mode:   .res 1
fixed:  .res 1                 ; not 0: all glyphs have the same width
page:   .res 1                 ; first table page
lmask:  .res 1
rmask:  .res 1
emask:  .res 1
rclip:  .res 1                 ; last column of the clip rectangle
yy:     .res 2
pieces: .res 1                 ; glyph columns in the font: count + extra pieces
.if COLOR
saved:  .res 2*ROWS
.else
saved:  .res ROWS
.endif
.if COLOR .and MONO
bits:   .res 1                  ; 0, or 1 in the modes with 2 bits a pixel
.endif
scratch: .res SCRATCH           ; clipped rows are drawn here
.if TABLE_PAGES
tables: .res TABLE_PAGES*256+255 ; used from the first page boundary
.endif

.code

; ---------------------------------------------------------------- setup

pf_init:
        jsr pf_set_screen
.if TABLE_PAGES
        ldx #>(tables+255)
        stx page
.endif
        jsr setup

        lda #ROWS
        sta height
        lda #0
        sta count
        sta fixed
        sta pf_clip_l
        sta pf_clip_l+1
        sta pf_clip_t
.if MONO
        lda #<PF_SCREEN_WIDTH
        sta pf_clip_r
        lda #>PF_SCREEN_WIDTH
.else
        lda #160
        sta pf_clip_r
        lda #0
.endif
        sta pf_clip_r+1
        lda #PF_SCREEN_HEIGHT
        sta pf_clip_b
        jsr pf_set_clip
        lda #PF_COPY
        jmp pf_set_mode

pf_set_screen:
        lda pf_ptr
        sta screen
        lda pf_ptr+1
        sta screen+1
        rts

pf_set_clip:
        lda pf_clip_l           ; an empty rectangle draws nothing
        cmp pf_clip_r
        lda pf_clip_l+1
        sbc pf_clip_r+1
        bcc @ok
        lda #0
        sta pf_clip_t
        sta pf_clip_b
        sta rclip
        sta rmask
        rts
@ok:    lda pf_clip_r
        sec
        sbc #1
        pha
        lda pf_clip_r+1
        sbc #0
        tax
        pla
        jsr column
        sta rclip
        lda endmask+1,y
        sta rmask
        rts

pf_set_font:
        ldy #0
        lda (pf_ptr),y
        sta height
        iny
        lda (pf_ptr),y
        sta first
        iny
        lda (pf_ptr),y
        sta count
        sta pieces
        ldx #4                  ; header size
        lda height
        bpl sf_narrow
        and #$7F                ; wide variant: a fifth byte, the extra pieces
        sta height
        ldy #4
        lda (pf_ptr),y
        clc
        adc count
        sta pieces
        inx
sf_narrow:                      ; pf_ptr + X = the widths. pf_style.s comes in here
        txa
        clc
        adc pf_ptr
        sta width+1
        sta skipw
        sta measw
        sta chainw
        tax
        lda pf_ptr+1
        adc #0
        sta width+2
        sta skipw+1
        sta measw+1
        sta chainw+1
        tay
        txa                     ; rows follow the widths
        clc
        adc pieces
        sta tmp
        tya
        adc #0
        sta tmp+1

        ldx #0                  ; put each row's address into the glyph code
@row:   lda inlo,x
        sta pf_ptr
        lda inhi,x
        sta pf_ptr+1
        jsr @patch
        lda crlo,x
        sta pf_ptr
        lda crhi,x
        sta pf_ptr+1
        jsr @patch
        lda tmp
        clc
        adc pieces
        sta tmp
        bcc :+
        inc tmp+1
:       inx
        cpx height
        bcc @row
        lda mode
        jmp pf_set_mode
@patch: ldy #1
        lda tmp
        sta (pf_ptr),y
        iny
        lda tmp+1
        sta (pf_ptr),y
        rts

; Point the jumps at the font's first row (and at the mode's code).
.macro ENTRY jump, lo, hi
        lda lo-1,x
        sta jump+1
        lda hi-1,x
        sta jump+2
.endmacro

pf_set_mode:
        sta mode
        ldx height
        ENTRY toinside, inlo, inhi
        ENTRY tocross, crlo, crhi
.if COLOR .and MONO
        lda bits
        beq :+
        txa                     ; the second half of the tables
        clc
        adc #ROWS
        tax
:
.endif
        ENTRY tosave, svlo, svhi
        ENTRY torest, rslo, rshi
        lda mode
.if COLOR .and MONO
        ldx bits
        beq :+
        clc
        adc #5
:
.endif
        asl a                   ; 16 rows a mode
        asl a
        asl a
        asl a
        clc
        adc height
        tax
        ENTRY toflush, fllo, flhi
        ENTRY towide, fllo, flhi
        ENTRY toedge, fllo, flhi
        ENTRY toplain, fllo, flhi
.if COLOR
        jmp set_tint
.else
        rts
.endif

; ---------------------------------------------------------------- measure

pf_set_fixed:
        sta fixed
        rts

; A = the width of all glyphs, that of the space; or 0 (and Z set) if they can differ, or there
; is no space to tell. Destroys tmp.
pitch:  lda fixed
        beq @done
        lda #32
        sec
        sbc first
        cmp count
        bcs @none
        tay
        lda width+1
        sta tmp
        lda width+2
        sta tmp+1
        lda (tmp),y
        bpl @done
        jsr wide_width
        tay                     ; for Z
@done:  rts
@none:  lda #0
        rts

pf_line:
        jsr line
        lda pf_ptr
        ldx pf_ptr+1
        rts

pf_text_width:
        jsr pitch
        bne tw_fixed
        lda #0
        sta tmp
        sta tmp+1
        tay
tw_next:
        lda (pf_str),y
        beq tw_done
        sec
        sbc first
        cmp count
        bcs tw_skip
        tax
measw = *+1
        lda $FFFF,x
        bpl :+
        jsr wide_width
:       clc
        adc tmp
        sta tmp
        bcc tw_skip
        inc tmp+1
tw_skip:
        iny
        bne tw_next
        inc pf_str+1
        bne tw_next
tw_done:
        lda tmp
        ldx tmp+1
        rts

tw_fixed:                       ; the length times A
        sta keep
        ldy #0
        sty tmp
        sty tmp+1
        ldx #0                  ; X:Y = the length
@count: lda (pf_str),y
        beq @times
        iny
        bne @count
        inc pf_str+1
        inx
        bne @count              ; always
@times: sty pf_str
        stx pf_str+1
@bit:   lsr keep
        bcc :+
        lda pf_str
        clc
        adc tmp
        sta tmp
        lda pf_str+1
        adc tmp+1
        sta tmp+1
:       asl pf_str
        rol pf_str+1
        lda keep
        bne @bit
        beq tw_done             ; always

; A = width byte of a wide glyph (128 + PIXELS + extra piece) -> A = its whole width.
; Keeps Y.
wide_width:
        ldx #0
        stx piece
ww_next:  and #$7F
        sec
        sbc #PIXELS
        clc
        adc count
        tax
        lda piece
        clc
        adc #PIXELS
        sta piece
chainw = *+1
        lda $FFFF,x
        bmi ww_next
        clc
        adc piece
        rts

; ---------------------------------------------------------------- draw

pf_draw:
        jsr lines
        lda #0
        sta sidx

; Whole glyphs left of the clip rectangle
dr_left:
        lda pf_x
        cmp pf_clip_l
        lda pf_x+1
        sbc pf_clip_l+1
        bvc :+
        eor #$80
:       bpl dr_start
        ldy sidx
        lda (pf_str),y
        bne :+
        rts
:       sec
        sbc first
        cmp count
        bcs dr_drop
        tax
skipw = *+1
        lda $FFFF,x
        bpl :+
        jsr wide_width
:       clc
        adc pf_x
        sta tmp
        lda pf_x+1
        adc #0
        sta tmp+1
        lda pf_clip_l           ; reaches into the rectangle?
        cmp tmp
        lda pf_clip_l+1
        sbc tmp+1
        bvc :+
        eor #$80
:       bmi dr_start
        lda tmp
        sta pf_x
        lda tmp+1
        sta pf_x+1
dr_drop:
        inc sidx
        bne dr_left
        inc pf_str+1
        bne dr_left

dr_start:
        lda pf_x                ; all of it right of the rectangle?
        cmp pf_clip_r
        lda pf_x+1
        sbc pf_clip_r+1
        bvc :+
        eor #$80
:       bmi :+
        rts
:       lda pf_x                ; the left edge: the text's or the rectangle's
        ldx pf_x+1
        bmi dr_clip
        cmp pf_clip_l
        txa
        sbc pf_clip_l+1
        bcc dr_clip
        lda pf_x
        bcs dr_edge
dr_clip:
        lda pf_clip_l
        ldx pf_clip_l+1
dr_edge:
        jsr column
        sta lcol
        FIRST_COLUMN
        lda startmask,y
        sta lmask
        lda rclip
        sta rcol
        lda #ALL
        sta emask
        lda pf_x
        ldx pf_x+1
        jsr column
        sta col
        sty nshift
        lda #0
        ldx #ROWS-1
dr_clear:
        sta cur,x
        dex
        bpl dr_clear

; ---- the loop over the string
advance:
        lda nshift
        sta shift
        SET_SHIFT
next:   ldy sidx
        lda (pf_str),y
        beq finish
        inc sidx
        beq wrap
glyph:  sec
        sbc first
        cmp count
        bcs next
        tax
        lda shift
        clc
width:  adc $FFFF,x
        cmp #PIXELS
        bcs :+
        sta nshift
toinside:
        jmp $FFFF               ; the glyph ends in this byte
:       sbc #PIXELS
        bmi wide
        sta nshift
tocross:
        jmp $FFFF               ; the glyph fills it

wrap:   inc pf_str+1
        bne glyph

; ---- a full column in out[]
full:   ldy col
        cpy lcol
        beq edge
        bcc edge
        cpy rcol
        bcs edge
        COLUMN_OFFSET
toflush:
        jsr $FFFF
flushed:
        inc col
        lda rcol
        cmp col
        bcs advance
        rts
edge:   jsr masked
        jmp flushed

finish: ldx shift               ; what is left in cur[]
        beq @done
        lda endmask,x
        sta emask
        ldx #ROWS-1
@copy:  lda cur,x
        sta out,x
        dex
        bpl @copy
        ldy col
        jmp masked
@done:  rts

; ---- a whole byte of pixels with more to its right: A = 128 + shift + extra piece.
; The shift stays the same, so go straight on to the next piece.
wide:   and #$7F
        sec
        sbc shift
        clc
        adc count
        sta piece
        lda #<wide_full         ; come back here, not to full
        sta crossed+1
        lda #>wide_full
        sta crossed+2
        jmp tocross
wide_full:
        lda #<full
        sta crossed+1
        lda #>full
        sta crossed+2
        ldy col
        cpy lcol
        beq wf_edge
        bcc wf_edge
        cpy rcol
        bcs wf_edge
        COLUMN_OFFSET
towide = *
        jsr $FFFF
wf_done:  inc col
        bmi wf_more               ; still left of the screen
        lda rcol
        cmp col
        bcc wf_end
wf_more:  ldx piece
        lda shift
        clc
        jmp width
wf_edge:  jsr masked
        jmp wf_done
wf_end:   rts

; Draw column Y through the edge masks: draw it all, put back the rest.
masked: lda emask
        cpy lcol
        bcc m_none
        bne :+
        and lmask
:       cpy rcol
        beq m_right
        bcs m_none
        bcc m_mask
m_right:
        and rmask
m_mask: eor #ALL
        beq m_plain
.if ALL <> $FF                  ; no pixels: leave the spare bit alone too
        cmp #ALL
        beq m_none
.endif
        sta keep
.if COLOR
        jsr set_edges
.endif
        COLUMN_OFFSET
tosave = *
        jsr $FFFF
toedge = *
        jsr $FFFF
torest = *
        jmp $FFFF
m_plain:
        COLUMN_OFFSET
toplain = *
        jmp $FFFF
m_none: rts

; Screen address of each row; rows outside the rectangle go to scratch.
lines:  lda pf_y
        sta yy
        ldx pf_y+1
        stx yy+1
        bpl :+
        lda #0                  ; above the screen: rows start at line 0
:       jsr line
        ldx #0
ln_row:   txa                     ; X = 2 * row
        lsr a
        cmp height
        bcs ln_end
        lda yy+1
        bne ln_hide
        lda yy
        cmp pf_clip_t
        bcc ln_hide
        cmp pf_clip_b
        bcs ln_hide
        lda pf_ptr
        sta dst,x
        lda pf_ptr+1
        bne ln_set
ln_hide:  lda #<scratch
        sta dst,x
        lda #>scratch
ln_set:   sta dst+1,x
        NEXT_LINE
        inx
        inx
        bne ln_row
ln_end:   rts

.if PF_TABLES <> 4
style_shift:                    ; for pf_style.s: A = shift. Keeps X
        SET_SHIFT
        rts
.endif

; ---------------------------------------------------------------- unrolled rows

; With fewer tables, the byte is rotated. In a glyph that ends in this byte the part for
; the next one is empty, so only ROW_CROSS needs the masks.
.if PF_TABLES
.macro TURNED i                 ; A = the glyph's row, shifted or rotated
        ldy $FFFF,x             ; the font's row, set by pf_set_font
        lda (now),y
.endmacro
.else
.macro TURNED i
        .local empty
        lda $FFFF,x
        beq empty               ; many are
        jsr rotate
empty:
.endmacro
.endif
.macro ROW_INSIDE i             ; add the glyph's row to the unfinished byte
        TURNED i
        ora cur+(i)
        sta cur+(i)
.endmacro
.macro ROW_CROSS i              ; complete the byte, start the next one
        TURNED i
.if PF_TABLES = 4
        ora cur+(i)
        sta out+(i)
        lda (later),y
.else
        tay
        and later
        ora cur+(i)
        sta out+(i)
        tya
        and later+1
.endif
        sta cur+(i)
.endmacro
.if COLOR
.include "../atari/color.inc"
.code
.endif
.if MONO
.macro ROW_SAVE i
        lda (dst+2*(i)),y
        sta saved+(i)
.endmacro
.macro ROW_RESTORE i            ; bits in keep go back to what they were
        lda saved+(i)
        eor (dst+2*(i)),y
        and keep
        eor (dst+2*(i)),y
        sta (dst+2*(i)),y
.endmacro
.macro ROW_OR i
        lda out+(i)
        ora (dst+2*(i)),y
        sta (dst+2*(i)),y
.endmacro
.macro ROW_COPY i
        lda out+(i)
        sta (dst+2*(i)),y
.endmacro
.macro ROW_INVERT i
        lda out+(i)
        eor #ALL
        sta (dst+2*(i)),y
.endmacro
.macro ROW_XOR i
        lda out+(i)
        eor (dst+2*(i)),y
        sta (dst+2*(i)),y
.endmacro
.macro ROW_ERASE i
        lda out+(i)
        eor #$FF
        and (dst+2*(i)),y
        sta (dst+2*(i)),y
.endmacro
.endif

.macro UNROLL code
        .repeat ROWS, i
        code ROWS-1-i
        .endrepeat
.endmacro

.if PF_TABLES = 4                ; bytes a row
S_INSIDE  = 9
S_CROSS   = 13
.elseif PF_TABLES = 2
S_INSIDE  = 9
S_CROSS   = 17
.else
S_INSIDE  = 12
S_CROSS   = 20
.endif
.if MONO
S_SAVE    = 5
S_RESTORE = 11
S_OR      = 6
S_COPY    = 4
S_INVERT  = 6
S_XOR     = 6
S_ERASE   = 8
.endif

inside: UNROLL ROW_INSIDE
        .assert * - inside = ROWS*S_INSIDE, error
        jmp advance
cross:  UNROLL ROW_CROSS
        .assert * - cross = ROWS*S_CROSS, error
crossed:
        jmp full                ; or wide_full
.if MONO
save:   UNROLL ROW_SAVE
        .assert * - save = ROWS*S_SAVE, error
        rts
rest:   UNROLL ROW_RESTORE
        .assert * - rest = ROWS*S_RESTORE, error
        rts
f_or:   UNROLL ROW_OR
        .assert * - f_or = ROWS*S_OR, error
        rts
f_copy: UNROLL ROW_COPY
        .assert * - f_copy = ROWS*S_COPY, error
        rts
f_inv:  UNROLL ROW_INVERT
        .assert * - f_inv = ROWS*S_INVERT, error
        rts
f_xor:  UNROLL ROW_XOR
        .assert * - f_xor = ROWS*S_XOR, error
        rts
f_era:  UNROLL ROW_ERASE
        .assert * - f_era = ROWS*S_ERASE, error
        rts
.endif
.if COLOR
save2:  UNROLL ROW2_SAVE
        .assert * - save2 = ROWS*S2_SAVE, error
        rts
rest2:  UNROLL ROW2_RESTORE
        .assert * - rest2 = ROWS*S2_RESTORE, error
        rts
f_or2:  UNROLL ROW2_OR
        .assert * - f_or2 = ROWS*S2_OR, error
        rts
f_copy2:UNROLL ROW2_COPY
        .assert * - f_copy2 = ROWS*S2_COPY, error
        rts
f_inv2: UNROLL ROW2_INVERT
        .assert * - f_inv2 = ROWS*S2_INVERT, error
        rts
f_xor2: UNROLL ROW2_XOR
        .assert * - f_xor2 = ROWS*S2_XOR, error
        rts
.endif

.rodata
.macro LOW base, size           ; address of rows 0-15 in unrolled code
        .repeat ROWS, i
        .byte <(base+(ROWS-1-i)*size)
        .endrepeat
.endmacro
.macro HIGH base, size
        .repeat ROWS, i
        .byte >(base+(ROWS-1-i)*size)
        .endrepeat
.endmacro

inlo:   LOW inside, S_INSIDE
inhi:   HIGH inside, S_INSIDE
crlo:   LOW cross, S_CROSS
crhi:   HIGH cross, S_CROSS
; Those of the modes with 1 bit a pixel, then those with 2
svlo:
.if MONO
        LOW save, S_SAVE
.endif
.if COLOR
        LOW save2, S2_SAVE
.endif
svhi:
.if MONO
        HIGH save, S_SAVE
.endif
.if COLOR
        HIGH save2, S2_SAVE
.endif
rslo:
.if MONO
        LOW rest, S_RESTORE
.endif
.if COLOR
        LOW rest2, S2_RESTORE
.endif
rshi:
.if MONO
        HIGH rest, S_RESTORE
.endif
.if COLOR
        HIGH rest2, S2_RESTORE
.endif
fllo:                           ; in PF_* order
.if MONO
        LOW f_or, S_OR
        LOW f_copy, S_COPY
        LOW f_inv, S_INVERT
        LOW f_xor, S_XOR
        LOW f_era, S_ERASE
.endif
.if COLOR
        LOW f_or2, S2_OR
        LOW f_copy2, S2_COPY
        LOW f_inv2, S2_INVERT
        LOW f_xor2, S2_XOR
        LOW f_or2, S2_OR
.endif
flhi:
.if MONO
        HIGH f_or, S_OR
        HIGH f_copy, S_COPY
        HIGH f_inv, S_INVERT
        HIGH f_xor, S_XOR
        HIGH f_era, S_ERASE
.endif
.if COLOR
        HIGH f_or2, S2_OR
        HIGH f_copy2, S2_COPY
        HIGH f_inv2, S2_INVERT
        HIGH f_xor2, S2_XOR
        HIGH f_or2, S2_OR
.endif
