; propfont: fast proportional text for GRAPHICS 8 (ANTIC F) on the Atari 8-bit, and optionally its
; other bitmap modes
; (Mad-Assembler version)
;
;       icl 'propfont.asm'      ; at any address, but in RAM: it modifies itself
;       icl 'pf_charset.asm'    ; optional: fonts from 8x8 character sets
;       icl 'pf_style.asm'      ; optional: bold, italic, underline, strikethrough, outline
;       icl 'pf_wrap.asm'       ; optional: word wrap
;       icl 'pf_box.asm'        ; optional: wrapped text in a box; needs pf_wrap.asm
;
; Include it once, before the others. Define these before it to change them:
;       PF_ZP                   ; 86 bytes of zero page, $80 if not defined
;       PF_BSS                  ; where the variables and tables go: 4180 bytes, or 4753 with all
;                               ; the optional files, best at a page boundary. If not defined, they
;                               ; are right after each file's code
;       PF_TABLES               ; K of shift tables: 4 if not defined. 2 is about 9% slower and
;                               ; 0, no tables, 25-55%
;       PF_ALL                  ; to draw in GRAPHICS 6, 7, 8, 14 and 15, see pf_set_graphics. This
;                               ; takes 3 more bytes of zero page and 1043 more at PF_BSS
;       PF_GR8, PF_GR15         ; one part of that: GRAPHICS 6, 8 and 14, or 7 and 15 in color
;
; Every routine destroys A, X and Y. Set the zero-page parameters, then JSR. Not reentrant.
;
;       pf_init                 ; pf_ptr = screen. Builds tables.
;       pf_set_screen           ; pf_ptr = screen; keeps the tables
;       pf_set_stride           ; A = bytes per line (max 48); pf_init sets 40
;       pf_set_graphics         ; A = 6, 7, 8, 14 or 15, the mode's GRAPHICS number: call it after
;                               ; pf_init, which sets 8. Clips to its whole screen
;       pf_set_colors           ; in 7 and 15, A = the text's color * 16 + the background's. pf_init
;                               ; sets $10
;       pf_line                 ; A = line, from 0 -> A/X = its address
;       pf_set_font             ; pf_ptr = font
;       pf_set_mode             ; A = PF_*
;       pf_set_fixed            ; A = 1: all glyphs of the font have the same width, so measuring
;                               ; and wrapping don't look each up. 0, as after pf_init: they can
;                               ; differ
;       pf_set_clip             ; uses pf_clip_l/r (words, right exclusive), pf_clip_t/b (bytes)
;       pf_draw                 ; pf_x, pf_y (signed words) = top left, pf_str = text, 0-ended
;       pf_text_width           ; pf_str = text -> A/X = width in pixels
;
; Text is in ATASCII: write strings in single quotes, or with .by or dta c. In MADS,
; .byte "text" makes screen codes.
;
; Fonts are .pf files, see docs/font-format.md. Everything that isn't listed here is in
; .local blocks (pf, pf_st, pf_ch, pf_wr, pf_bx), out of the way of your labels.

PF_VERSION_MAJOR = 0
PF_VERSION_MINOR = 4
PF_VERSION_PATCH = 0

PF_SCREEN_WIDTH  = 320
PF_SCREEN_HEIGHT = 192
PF_MAX_HEIGHT    = 16

PF_OR     = 0                   ; set text pixels, keep the background
PF_COPY   = 1                   ; text and its background box (fastest)
PF_INVERT = 2                   ; as PF_COPY, inverted
PF_XOR    = 3                   ; flip text pixels
PF_ERASE  = 4                   ; clear text pixels, keep the background

        .ifndef PF_ZP
PF_ZP = $80
        .endif

        .ifndef PF_TABLES
PF_TABLES = 4
        .endif
        ert PF_TABLES<>4&&PF_TABLES<>2&&PF_TABLES<>0

        .if .def PF_ALL || .def PF_GR15
PF_COLOR = 1                    ; 2 bits a pixel: GRAPHICS 15 and 7
        .else
PF_COLOR = 0
        .endif
        .if .def PF_ALL || .def PF_GR8 || PF_COLOR=0
PF_MONO = 1                     ; 1 bit: GRAPHICS 8, 14 and 6
        .else
PF_MONO = 0
        .endif

pf_ptr = PF_ZP
pf_str = PF_ZP+2
pf_x   = PF_ZP+4
pf_y   = PF_ZP+6

; How it works:
; Text is drawn a string at a time. cur[] holds the unfinished screen byte of
; each row; a byte goes to the screen once, when it is full. Shifts are table
; lookups: (now),y is the part of glyph byte Y that goes into this screen byte,
; (later),y what is left for the next one.
; Rows are unrolled from 15 down to 0 and entered at the font's height.
; This is ../cc65/propfont.s for one machine: keep the two alike.

        .local pf

        .macro COLUMN_OFFSET    ; Y = col -> its offset from dst
        .if PF_COLOR            ; 2 bytes a column
        tya
        asl @                   ; or NOP
        tay
        .endif
        .endm
        .macro SET_SHIFT        ; A = shift -> now or rotate, and later. Keeps X
        .if PF_TABLES=4
        clc
        adc #>tables
        sta now+1
        adc #8
        sta later+1
        .else
        tay
        .if PF_TABLES=2
        clc
        adc #>tables
        sta now+1
        .else
        lda turnlo,y
        sta rotate+1
        lda turnhi,y
        sta rotate+2
        .endif
        lda startmask,y         ; the pixels for this screen byte
        sta later
        eor #$FF                ; and for the next one
        sta later+1
        .endif
        .endm

ROWS    = PF_MAX_HEIGHT

dst     = PF_ZP+8               ; 2*ROWS: screen line of each row
cur     = dst+2*ROWS            ; ROWS
out     = cur+ROWS              ; ROWS
now     = out+ROWS              ; tables for the current shift: this screen byte's part
later   = now+2                 ; and the next one's. With fewer tables, both masks
shift   = later+2
nshift  = shift+1
col     = nshift+1
lcol    = col+1                 ; first and last column drawn, and their masks
rcol    = lcol+1
sidx    = rcol+1
keep    = sidx+1
piece   = keep+1                ; next piece of a wide glyph
tmp     = piece+1               ; a word
        .if PF_COLOR
tint    = tmp+2                 ; PF_OR, PF_ERASE: the color. PF_XOR: the bits not to flip
edge0   = tint+1                ; keep0 and keep1 of the pixels to put back
edge1   = edge0+1
        ert edge1+1>$100        ; PF_ZP is too high
        .else
        ert tmp+2>$100          ; PF_ZP is too high
        .endif

; ---------------------------------------------------------------- setup

        .def :pf_init = *
        jsr pf_set_screen
        jsr build_tables
        .if PF_COLOR
        .if PF_MONO
        lda #0
        jsr set_bits
        .endif
        jsr color_setup
        .endif
        lda #40
        sta stride

        lda #ROWS
        sta height
        lda #0
        sta count
        sta fixed
        sta pf_clip_l
        sta pf_clip_l+1
        sta pf_clip_t
        .if PF_MONO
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

        .def :pf_set_screen = *
        lda pf_ptr
        sta screen
        lda pf_ptr+1
        sta screen+1
        rts

        .def :pf_set_clip = *
        lda pf_clip_l           ; an empty rectangle draws nothing
        cmp pf_clip_r
        lda pf_clip_l+1
        sbc pf_clip_r+1
        bcc sc_ok
        lda #0
        sta pf_clip_t
        sta pf_clip_b
        sta rclip
        sta rmask
        rts
sc_ok   lda pf_clip_r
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

        .def :pf_set_font = *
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
sf_narrow                       ; pf_ptr + X = the widths. pf_style.asm comes in here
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
sf_row  lda inlo,x
        sta pf_ptr
        lda inhi,x
        sta pf_ptr+1
        jsr sf_patch
        lda crlo,x
        sta pf_ptr
        lda crhi,x
        sta pf_ptr+1
        jsr sf_patch
        lda tmp
        clc
        adc pieces
        sta tmp
        bcc @+
        inc tmp+1
@       inx
        cpx height
        bcc sf_row
        lda mode
        jmp pf_set_mode
sf_patch
        ldy #1
        lda tmp
        sta (pf_ptr),y
        iny
        lda tmp+1
        sta (pf_ptr),y
        rts

; Point the jumps at the font's first row (and at the mode's code).
        .macro ENTRY            ; jump, low bytes, high bytes
        lda :2-1,x
        sta :1+1
        lda :3-1,x
        sta :1+2
        .endm

        .def :pf_set_mode = *
        sta mode
        ldx height
        ENTRY toinside, inlo, inhi
        ENTRY tocross, crlo, crhi
        .if PF_COLOR && PF_MONO
        lda bits
        beq sm_first
        txa                     ; the second half of the tables
        clc
        adc #ROWS
        tax
sm_first
        .endif
        ENTRY tosave, svlo, svhi
        ENTRY torest, rslo, rshi
        lda mode
        .if PF_COLOR && PF_MONO
        ldx bits
        beq sm_mode
        clc
        adc #5
sm_mode
        .endif
        asl @                   ; 16 rows a mode
        asl @
        asl @
        asl @
        clc
        adc height
        tax
        ENTRY toflush, fllo, flhi
        ENTRY towide, fllo, flhi
        ENTRY toedge, fllo, flhi
        ENTRY toplain, fllo, flhi
        .if PF_COLOR
        jmp set_tint
        .else
        rts
        .endif

; ---------------------------------------------------------------- measure

        .def :pf_line = *
        jsr line
        lda pf_ptr
        ldx pf_ptr+1
        rts

        .def :pf_set_fixed = *
        sta fixed
        rts

; A = the width of all glyphs, that of the space; or 0 (and Z set) if they can differ, or there
; is no space to tell. Destroys tmp.
pitch   lda fixed
        beq pi_done
        lda #32
        sec
        sbc first
        cmp count
        bcs pi_none
        tay
        lda width+1
        sta tmp
        lda width+2
        sta tmp+1
        lda (tmp),y
        bpl pi_done
        jsr wide_width
        tay                     ; for Z
pi_done rts
pi_none lda #0
        rts

        .def :pf_text_width = *
        jsr pitch
        bne tw_fixed
        lda #0
        sta tmp
        sta tmp+1
        tay
tw_next lda (pf_str),y
        beq tw_done
        sec
        sbc first
        cmp count
        bcs tw_skip
        tax
measw = *+1
        lda $FFFF,x
        bpl @+
        jsr wide_width
@       clc
        adc tmp
        sta tmp
        bcc tw_skip
        inc tmp+1
tw_skip iny
        bne tw_next
        inc pf_str+1
        bne tw_next
tw_done lda tmp
        ldx tmp+1
        rts

tw_fixed                        ; the length times A
        sta keep
        ldy #0
        sty tmp
        sty tmp+1
        ldx #0                  ; X:Y = the length
tw_count
        lda (pf_str),y
        beq tw_times
        iny
        bne tw_count
        inc pf_str+1
        inx
        bne tw_count            ; always
tw_times
        sty pf_str
        stx pf_str+1
tw_bit  lsr keep
        bcc @+
        lda pf_str
        clc
        adc tmp
        sta tmp
        lda pf_str+1
        adc tmp+1
        sta tmp+1
@       asl pf_str
        rol pf_str+1
        lda keep
        bne tw_bit
        beq tw_done             ; always

; A = width byte of a wide glyph (128 + 8 + extra piece) -> A = its whole width.
; Keeps Y.
wide_width
        ldx #0
        stx piece
ww_next and #$7F
        sec
        sbc #8
        clc
        adc count
        tax
        lda piece
        clc
        adc #8
        sta piece
chainw = *+1
        lda $FFFF,x
        bmi ww_next
        clc
        adc piece
        rts

; ---------------------------------------------------------------- draw

        .def :pf_draw = *
        jsr lines
        lda #0
        sta sidx

; Whole glyphs left of the clip rectangle
dr_left lda pf_x
        cmp pf_clip_l
        lda pf_x+1
        sbc pf_clip_l+1
        bvc @+
        eor #$80
@       bpl dr_start
        ldy sidx
        lda (pf_str),y
        bne @+
        rts
@       sec
        sbc first
        cmp count
        bcs dr_drop
        tax
skipw = *+1
        lda $FFFF,x
        bpl @+
        jsr wide_width
@       clc
        adc pf_x
        sta tmp
        lda pf_x+1
        adc #0
        sta tmp+1
        lda pf_clip_l           ; reaches into the rectangle?
        cmp tmp
        lda pf_clip_l+1
        sbc tmp+1
        bvc @+
        eor #$80
@       bmi dr_start
        lda tmp
        sta pf_x
        lda tmp+1
        sta pf_x+1
dr_drop inc sidx
        bne dr_left
        inc pf_str+1
        bne dr_left

dr_start
        lda pf_x                ; all of it right of the rectangle?
        cmp pf_clip_r
        lda pf_x+1
        sbc pf_clip_r+1
        bvc @+
        eor #$80
@       bmi @+
        rts
@       lda pf_x                ; the left edge: the text's or the rectangle's
        ldx pf_x+1
        bmi dr_clip
        cmp pf_clip_l
        txa
        sbc pf_clip_l+1
        bcc dr_clip
        lda pf_x
        bcs dr_edge
dr_clip lda pf_clip_l
        ldx pf_clip_l+1
dr_edge jsr column
        sta lcol
        lda startmask,y
        sta lmask
        lda rclip
        sta rcol
        lda #$FF
        sta emask
        lda pf_x
        ldx pf_x+1
        jsr column
        sta col
        sty nshift
        lda #0
        ldx #ROWS-1
dr_clear
        sta cur,x
        dex
        bpl dr_clear

; ---- the loop over the string
advance lda nshift
        sta shift
        SET_SHIFT
next    ldy sidx
        lda (pf_str),y
        beq finish
        inc sidx
        beq wrap
glyph   sec
        sbc first
        cmp count
        bcs next
        tax
        lda shift
        clc
width   adc $FFFF,x
        cmp #8
        bcs @+
        sta nshift
toinside
        jmp $FFFF               ; the glyph ends in this byte
@       sbc #8
        bmi wide
        sta nshift
tocross jmp $FFFF               ; the glyph fills it

wrap    inc pf_str+1
        bne glyph

; ---- a full column in out[]
full    ldy col
        cpy lcol
        beq edge
        bcc edge
        cpy rcol
        bcs edge
double0 COLUMN_OFFSET
toflush jsr $FFFF
flushed inc col
        lda rcol
        cmp col
        bcs advance
        rts
edge    jsr masked
        jmp flushed

finish  ldx shift               ; what is left in cur[]
        beq fi_done
        lda endmask,x
        sta emask
        ldx #ROWS-1
fi_copy lda cur,x
        sta out,x
        dex
        bpl fi_copy
        ldy col
        jmp masked
fi_done rts

; ---- a whole byte of pixels with more to its right: A = 128 + shift + extra piece.
; The shift stays the same, so go straight on to the next piece.
wide    and #$7F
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
wide_full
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
double1 COLUMN_OFFSET
towide = *
        jsr $FFFF
wf_done inc col
        bmi wf_more             ; still left of the screen
        lda rcol
        cmp col
        bcc wf_end
wf_more ldx piece
        lda shift
        clc
        jmp width
wf_edge jsr masked
        jmp wf_done
wf_end  rts

; Draw column Y through the edge masks: draw it all, put back the rest.
masked  lda emask
        cpy lcol
        bcc m_none
        bne @+
        and lmask
@       cpy rcol
        beq m_right
        bcs m_none
        bcc m_mask
m_right and rmask
m_mask  eor #$FF
        beq m_plain
        sta keep
        .if PF_COLOR
        jsr set_edges
        .endif
double2 COLUMN_OFFSET
tosave = *
        jsr $FFFF
toedge = *
        jsr $FFFF
torest = *
        jmp $FFFF
m_plain
double3 COLUMN_OFFSET
toplain = *
        jmp $FFFF
m_none  rts

; Screen address of each row; rows outside the rectangle go to scratch.
lines   lda pf_y
        sta yy
        ldx pf_y+1
        stx yy+1
        bpl @+
        lda #0                  ; above the screen: rows start at line 0
@       jsr line
        ldx #0
ln_row  txa                     ; X = 2 * row
        lsr @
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
ln_hide lda #<scratch
        sta dst,x
        lda #>scratch
ln_set  sta dst+1,x
        lda yy+1                ; yy + 1, and pf_ptr = its address
        bne @+                  ; not on the screen yet
        lda pf_ptr
        clc
        adc stride
        sta pf_ptr
        bcc @+
        inc pf_ptr+1
@       inc yy
        bne @+
        inc yy+1
@       inx
        inx
        bne ln_row
ln_end  rts

; ---------------------------------------------------------------- screen

        .def :pf_set_stride = *
        sta stride
        rts

; A = line -> pf_ptr = its address on the screen. Destroys tmp.
line    sta tmp
        lda #0                  ; A:pf_ptr = line * stride
        sta pf_ptr
        ldx #8
line_mul
        asl pf_ptr
        rol @
        asl tmp
        bcc @+
        pha
        lda pf_ptr
        clc
        adc stride
        sta pf_ptr
        pla
        adc #0
@       dex
        bne line_mul
        tay
        lda pf_ptr
        clc
        adc screen
        sta pf_ptr
        tya
        adc screen+1
        sta pf_ptr+1
        rts

; PF_TABLES is how many K of tables there are, for more speed or more memory:
;   4  page n is byte >> n, page n+8 is byte << (8-n), what is left for the next
;      screen byte
;   2  page n is byte rotated right n times, which has both parts: masks take them apart
;   0  none: code rotates the byte
build_tables
        .if PF_TABLES=4
        lda #0
        sta now                 ; the pages are aligned: low bytes stay 0
        sta later
        sta tmp
        sta pf_ptr
        lda #>tables
        sta now+1
        lda #>tables+8
        sta later+1
        ldy #0
bt_id   tya                     ; shift 0: the byte itself, and nothing
        sta (now),y
        lda #0
        sta (later),y
        iny
        bne bt_id
        ldx #7
bt_page lda now+1               ; each next page is one more shift
        sta tmp+1
        inc now+1
        lda later+1
        sta pf_ptr+1
        inc later+1
bt_byte lda (tmp),y
        lsr @
        sta (now),y
        lda (pf_ptr),y
        ror @
        sta (later),y
        iny
        bne bt_byte
        dex
        bne bt_page
        .endif
        .if PF_TABLES=2
        lda #0
        sta now                 ; the pages are aligned: low bytes stay 0
        sta tmp
        ldx #>tables
        stx now+1
        tay
bt_id   tya                     ; shift 0: the byte itself
        sta (now),y
        iny
        bne bt_id
        ldx #7
bt_page lda now+1               ; each next page is turned one more
        sta tmp+1
        inc now+1
bt_byte lda (tmp),y
        lsr @
        bcc @+
        ora #$80
@       sta (now),y
        iny
        bne bt_byte
        dex
        bne bt_page
        .endif
        rts

        .if PF_TABLES=0
; Rotate A right by the current shift. Keeps X and Y.
rotate  jmp $FFFF
turn3   asl @                   ; 5 to the left: 1, and on to 4
        adc #0
turn4   asl @                   ; each three of these turn it 2 to the left
        adc #$80
        rol @
turn6   asl @
        adc #$80
        rol @
turn0   rts
turn5   asl @
        adc #$80
        rol @
turn7   asl @
        adc #0
        rts
turn2   lsr @
        bcc turn1
        ora #$80
turn1   lsr @
        bcc @+
        ora #$80
@       rts
        .endif

        .if PF_TABLES<>4
style_shift                     ; for pf_style.asm: A = shift. Keeps X
        SET_SHIFT
        rts
        .endif

; A/X = x -> A = x / 8 rounded down, Y = the rest. Destroys tmp.
column  pha
        and #7
        tay
        pla
        lsr @
        lsr @
        lsr @
        sta tmp
        txa
        asl @
        asl @
        asl @
        asl @
        asl @
        ora tmp
        rts

        .if PF_COLOR
; ---------------------------------------------------------------- colors

; 2 bits a pixel, so the 8 pixels of a column are 2 bytes. Tables turn them into two colors as
; they are drawn:
;   ink0, ink1    the left and right byte in the text's and the background's color
;   keep0, keep1  the bits that stay when only the text's pixels are drawn

; Build the tables that don't depend on the colors, and start with color 1 on 0
color_setup
        ldy #0
cs_byte tya
        and #$0F
        tax
        lda expand,x
        eor #$FF
        sta keep1,y
        tya
        lsr @
        lsr @
        lsr @
        lsr @
        tax
        lda expand,x
        eor #$FF
        sta keep0,y
        iny
        bne cs_byte
        lda #$10

        .def :pf_set_colors = *
        pha
        and #3
        tax
        lda fourfold,x
        sta paper
        pla
        lsr @
        lsr @
        lsr @
        lsr @
        and #3
        tax
        lda fourfold,x
        sta text
        eor paper
        sta tmp
        ldy #15                 ; 4 pixels
sc_four lda expand,y
        and tmp
        eor paper
        ldx sixteen,y
        :16 sta ink0+#,x
        sty tmp+1
        ldx tmp+1
        :16 sta ink1+16*#,x
        dey
        bpl sc_four
        ; go on to set_tint
set_tint                        ; for the mode
        lda text
        ldx mode
        beq st_set              ; PF_OR
        cpx #PF_XOR
        bne st_paper
        eor paper
        eor #$FF
        jmp st_set
st_paper
        lda paper
st_set  sta tint
        rts

set_edges                       ; keep = pixels to put back. Keeps Y
        ldx keep
        lda keep0,x
        sta edge0
        lda keep1,x
        sta edge1
        rts

expand  .byte $00,$03,$0C,$0F,$30,$33,$3C,$3F,$C0,$C3,$CC,$CF,$F0,$F3,$FC,$FF ; each bit twice
sixteen :16 .byte #*16
fourfold
        .byte $00,$55,$AA,$FF
        .endif

        .if .def PF_ALL || .def PF_GR8 || .def PF_GR15
; ---------------------------------------------------------------- graphics modes

; Also with 16 or 32 added: the mode's line length, and all of it to draw in
        .def :pf_set_graphics = *
        and #15
        ldx #MODES-1
sg_find cmp numbers,x
        beq sg_set
        dex
        bpl sg_find
        rts                     ; not one of them
sg_set  lda strides,x
        sta stride
        lda #0
        sta pf_clip_l
        sta pf_clip_l+1
        sta pf_clip_t
        sta pf_clip_r+1
        lda heights,x
        sta pf_clip_b
        lda widths,x
        sta pf_clip_r
        cmp #<320
        bne sg_160
        inc pf_clip_r+1
sg_160
        .if PF_COLOR && PF_MONO
        lda colored,x
        jsr set_bits
        .endif
        jsr pf_set_clip
        lda mode
        jmp pf_set_mode

numbers                         ; GRAPHICS
        .if PF_MONO
        .byte 6,8,14
        .endif
        .if PF_COLOR
        .byte 7,15
        .endif
MODES   = *-numbers
strides
        .if PF_MONO
        .byte 20,40,20
        .endif
        .if PF_COLOR
        .byte 40,40
        .endif
heights
        .if PF_MONO
        .byte 96,192,192
        .endif
        .if PF_COLOR
        .byte 96,192
        .endif
widths
        .if PF_MONO
        .byte 160,<320,160
        .endif
        .if PF_COLOR
        .byte 160,160
        .endif
        .if PF_COLOR && PF_MONO
colored .byte 0,0,0,1,1

set_bits                        ; A = 1 for 2 bits a pixel, 0 for 1. Keeps X
        sta bits
        tay
        lda doubling,y
        sta double0+1
        sta double1+1
        sta double2+1
        sta double3+1
        rts
doubling
        .byte $EA,$0A           ; NOP, ASL @
        .endif
        .endif

; ---------------------------------------------------------------- unrolled rows

; :1 counts from 0, for row 15, up to 15, for row 0. (A repeated macro must get a plain #:
; an expression with it is the same number every time.)

; With fewer tables, the byte is rotated. In a glyph that ends in this byte the part for
; the next one is empty, so only ROW_CROSS needs the masks.
        .macro TURNED           ; A = the glyph's row, shifted or rotated
        .if PF_TABLES<>0
        ldy $FFFF,x             ; the font's row, set by pf_set_font
        lda (now),y
        .else
        lda $FFFF,x
        beq empty               ; many are
        jsr rotate
empty
        .endif
        .endm
        .macro ROW_INSIDE       ; add the glyph's row to the unfinished byte
        TURNED
        ora cur+ROWS-1-:1
        sta cur+ROWS-1-:1
        .endm
        .macro ROW_CROSS        ; complete the byte, start the next one
        TURNED
        .if PF_TABLES=4
        ora cur+ROWS-1-:1
        sta out+ROWS-1-:1
        lda (later),y
        .else
        tay
        and later
        ora cur+ROWS-1-:1
        sta out+ROWS-1-:1
        tya
        and later+1
        .endif
        sta cur+ROWS-1-:1
        .endm
        .if PF_COLOR
        .macro ROW2_SAVE
        lda (dst+2*(ROWS-1-:1)),y
        sta saved+ROWS-1-:1
        iny
        lda (dst+2*(ROWS-1-:1)),y
        sta saved+ROWS+ROWS-1-:1
        dey
        .endm
        .macro ROW2_RESTORE      ; pixels in keep go back to what they were
        lda (dst+2*(ROWS-1-:1)),y
        eor saved+ROWS-1-:1
        and edge0
        eor saved+ROWS-1-:1
        sta (dst+2*(ROWS-1-:1)),y
        iny
        lda (dst+2*(ROWS-1-:1)),y
        eor saved+ROWS+ROWS-1-:1
        and edge1
        eor saved+ROWS+ROWS-1-:1
        sta (dst+2*(ROWS-1-:1)),y
        dey
        .endm
        .macro ROW2_COPY
        ldx out+ROWS-1-:1
        lda ink0,x
        sta (dst+2*(ROWS-1-:1)),y
        iny
        lda ink1,x
        sta (dst+2*(ROWS-1-:1)),y
        dey
        .endm
        .macro ROW2_INVERT
        lda out+ROWS-1-:1
        eor #$FF
        tax
        lda ink0,x
        sta (dst+2*(ROWS-1-:1)),y
        iny
        lda ink1,x
        sta (dst+2*(ROWS-1-:1)),y
        dey
        .endm
        .macro ROW2_OR           ; PF_ERASE too, in the other color
        ldx out+ROWS-1-:1
        beq none
        lda (dst+2*(ROWS-1-:1)),y
        eor tint
        and keep0,x
        eor tint
        sta (dst+2*(ROWS-1-:1)),y
        iny
        lda (dst+2*(ROWS-1-:1)),y
        eor tint
        and keep1,x
        eor tint
        sta (dst+2*(ROWS-1-:1)),y
        dey
none
        .endm
        .macro ROW2_XOR
        ldx out+ROWS-1-:1
        beq none
        lda keep0,x
        ora tint
        eor #$FF
        eor (dst+2*(ROWS-1-:1)),y
        sta (dst+2*(ROWS-1-:1)),y
        iny
        lda keep1,x
        ora tint
        eor #$FF
        eor (dst+2*(ROWS-1-:1)),y
        sta (dst+2*(ROWS-1-:1)),y
        dey
none
        .endm
        .endif
        .if PF_MONO
        .macro ROW_SAVE
        lda (dst+2*(ROWS-1-:1)),y
        sta saved+ROWS-1-:1
        .endm
        .macro ROW_RESTORE      ; bits in keep go back to what they were
        lda saved+ROWS-1-:1
        eor (dst+2*(ROWS-1-:1)),y
        and keep
        eor (dst+2*(ROWS-1-:1)),y
        sta (dst+2*(ROWS-1-:1)),y
        .endm
        .macro ROW_OR
        lda out+ROWS-1-:1
        ora (dst+2*(ROWS-1-:1)),y
        sta (dst+2*(ROWS-1-:1)),y
        .endm
        .macro ROW_COPY
        lda out+ROWS-1-:1
        sta (dst+2*(ROWS-1-:1)),y
        .endm
        .macro ROW_INVERT
        lda out+ROWS-1-:1
        eor #$FF
        sta (dst+2*(ROWS-1-:1)),y
        .endm
        .macro ROW_XOR
        lda out+ROWS-1-:1
        eor (dst+2*(ROWS-1-:1)),y
        sta (dst+2*(ROWS-1-:1)),y
        .endm
        .macro ROW_ERASE
        lda out+ROWS-1-:1
        eor #$FF
        and (dst+2*(ROWS-1-:1)),y
        sta (dst+2*(ROWS-1-:1)),y
        .endm
        .endif

        .if PF_TABLES=4         ; bytes a row
S_INSIDE  = 9
S_CROSS   = 13
        .endif
        .if PF_TABLES=2
S_INSIDE  = 9
S_CROSS   = 17
        .endif
        .if PF_TABLES=0
S_INSIDE  = 12
S_CROSS   = 20
        .endif
        .if PF_COLOR
S2_SAVE    = 12
S2_RESTORE = 26
S2_OR      = 28
S2_COPY    = 14
S2_INVERT  = 17
S2_XOR     = 28
        .endif
        .if PF_MONO
S_SAVE    = 5
S_RESTORE = 11
S_OR      = 6
S_COPY    = 4
S_INVERT  = 6
S_XOR     = 6
S_ERASE   = 8
        .endif

inside  :ROWS ROW_INSIDE #
        ert *-inside<>ROWS*S_INSIDE
        jmp advance
cross   :ROWS ROW_CROSS #
        ert *-cross<>ROWS*S_CROSS
crossed jmp full                ; or wide_full
        .if PF_MONO
save    :ROWS ROW_SAVE #
        ert *-save<>ROWS*S_SAVE
        rts
rest    :ROWS ROW_RESTORE #
        ert *-rest<>ROWS*S_RESTORE
        rts
f_or    :ROWS ROW_OR #
        ert *-f_or<>ROWS*S_OR
        rts
f_copy  :ROWS ROW_COPY #
        ert *-f_copy<>ROWS*S_COPY
        rts
f_inv   :ROWS ROW_INVERT #
        ert *-f_inv<>ROWS*S_INVERT
        rts
f_xor   :ROWS ROW_XOR #
        ert *-f_xor<>ROWS*S_XOR
        rts
f_era   :ROWS ROW_ERASE #
        ert *-f_era<>ROWS*S_ERASE
        rts
        .endif
        .if PF_COLOR
save2   :ROWS ROW2_SAVE #
        ert *-save2<>ROWS*S2_SAVE
        rts
rest2   :ROWS ROW2_RESTORE #
        ert *-rest2<>ROWS*S2_RESTORE
        rts
f_or2   :ROWS ROW2_OR #
        ert *-f_or2<>ROWS*S2_OR
        rts
f_copy2 :ROWS ROW2_COPY #
        ert *-f_copy2<>ROWS*S2_COPY
        rts
f_inv2  :ROWS ROW2_INVERT #
        ert *-f_inv2<>ROWS*S2_INVERT
        rts
f_xor2  :ROWS ROW2_XOR #
        ert *-f_xor2<>ROWS*S2_XOR
        rts
        .endif

        .if PF_TABLES=0
turnlo  .byte <turn0,<turn1,<turn2,<turn3,<turn4,<turn5,<turn6,<turn7
turnhi  .byte >turn0,>turn1,>turn2,>turn3,>turn4,>turn5,>turn6,>turn7
        .endif
startmask
        .byte $FF,$7F,$3F,$1F,$0F,$07,$03,$01
endmask .byte $00,$80,$C0,$E0,$F0,$F8,$FC,$FE,$FF

; Addresses of rows 0-15 in the unrolled code
inlo    :ROWS .byte <[inside+[ROWS-1-#]*S_INSIDE]
inhi    :ROWS .byte >[inside+[ROWS-1-#]*S_INSIDE]
crlo    :ROWS .byte <[cross+[ROWS-1-#]*S_CROSS]
crhi    :ROWS .byte >[cross+[ROWS-1-#]*S_CROSS]
; Those of the modes with 1 bit a pixel, then those with 2
svlo
        .if PF_MONO
        :ROWS .byte <[save+[ROWS-1-#]*S_SAVE]
        .endif
        .if PF_COLOR
        :ROWS .byte <[save2+[ROWS-1-#]*S2_SAVE]
        .endif
svhi
        .if PF_MONO
        :ROWS .byte >[save+[ROWS-1-#]*S_SAVE]
        .endif
        .if PF_COLOR
        :ROWS .byte >[save2+[ROWS-1-#]*S2_SAVE]
        .endif
rslo
        .if PF_MONO
        :ROWS .byte <[rest+[ROWS-1-#]*S_RESTORE]
        .endif
        .if PF_COLOR
        :ROWS .byte <[rest2+[ROWS-1-#]*S2_RESTORE]
        .endif
rshi
        .if PF_MONO
        :ROWS .byte >[rest+[ROWS-1-#]*S_RESTORE]
        .endif
        .if PF_COLOR
        :ROWS .byte >[rest2+[ROWS-1-#]*S2_RESTORE]
        .endif
fllo                            ; in PF_* order
        .if PF_MONO
        :ROWS .byte <[f_or+[ROWS-1-#]*S_OR]
        :ROWS .byte <[f_copy+[ROWS-1-#]*S_COPY]
        :ROWS .byte <[f_inv+[ROWS-1-#]*S_INVERT]
        :ROWS .byte <[f_xor+[ROWS-1-#]*S_XOR]
        :ROWS .byte <[f_era+[ROWS-1-#]*S_ERASE]
        .endif
        .if PF_COLOR
        :ROWS .byte <[f_or2+[ROWS-1-#]*S2_OR]
        :ROWS .byte <[f_copy2+[ROWS-1-#]*S2_COPY]
        :ROWS .byte <[f_inv2+[ROWS-1-#]*S2_INVERT]
        :ROWS .byte <[f_xor2+[ROWS-1-#]*S2_XOR]
        :ROWS .byte <[f_or2+[ROWS-1-#]*S2_OR]
        .endif
flhi
        .if PF_MONO
        :ROWS .byte >[f_or+[ROWS-1-#]*S_OR]
        :ROWS .byte >[f_copy+[ROWS-1-#]*S_COPY]
        :ROWS .byte >[f_inv+[ROWS-1-#]*S_INVERT]
        :ROWS .byte >[f_xor+[ROWS-1-#]*S_XOR]
        :ROWS .byte >[f_era+[ROWS-1-#]*S_ERASE]
        .endif
        .if PF_COLOR
        :ROWS .byte >[f_or2+[ROWS-1-#]*S2_OR]
        :ROWS .byte >[f_copy2+[ROWS-1-#]*S2_COPY]
        :ROWS .byte >[f_inv2+[ROWS-1-#]*S2_INVERT]
        :ROWS .byte >[f_xor2+[ROWS-1-#]*S2_XOR]
        :ROWS .byte >[f_or2+[ROWS-1-#]*S2_OR]
        .endif

; ---------------------------------------------------------------- variables

        .ifdef PF_BSS
code_end = *
        org PF_BSS
        .endif
        .if PF_TABLES<>0
tables  = [*+255]&$FF00         ; from the first page boundary
        org tables+PF_TABLES*1024
        .endif
        .def :pf_clip_l = *
        .ds 2
        .def :pf_clip_r = *
        .ds 2
        .def :pf_clip_t = *
        .ds 1
        .def :pf_clip_b = *
        .ds 1
screen  .ds 2
height  .ds 1
first   .ds 1
count   .ds 1
mode    .ds 1
fixed   .ds 1                   ; not 0: all glyphs have the same width
        .if PF_COLOR && PF_MONO
bits    .ds 1                   ; 0, or 1 in the modes with 2 bits a pixel
        .endif
lmask   .ds 1
rmask   .ds 1
emask   .ds 1
rclip   .ds 1                   ; last column of the clip rectangle
yy      .ds 2
pieces  .ds 1                   ; glyph columns in the font: count + extra pieces
stride  .ds 1
        .if PF_COLOR
saved   .ds 2*ROWS
ink0    .ds 256
ink1    .ds 256
keep0   .ds 256
keep1   .ds 256
text    .ds 1                   ; colors, four times
paper   .ds 1
        .else
saved   .ds ROWS
        .endif
scratch .ds 48                  ; clipped rows are drawn here: the longest line in bytes
        .ifdef PF_BSS
        .def :?pf_bss = *       ; the other files' variables go on from here
        org code_end
        .endif

        .endl
