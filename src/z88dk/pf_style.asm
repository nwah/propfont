; propfont's text styles, for every z88dk target. Self-modifying: must run from RAM.
; Not reentrant.
;
; The text is put together in STRIP, 16 columns of 8 pixels, a column at a time. A column
; gets the styles when it is full. The columns are glyphs 0-15 of a font that takes the
; place of the current one while pf_draw puts them on the screen: with the current mode
; and clipping.
; Bold, outline and italic delay pixels: what they push out of a column waits in SMEAR,
; EDGE1, EDGE2 and SLIP for the next one. The shifts are the core's tables.
; An outline is 1 pixel to the right of where it would be, to have its left edge in the
; text, and in fonts of up to 14 rows it gets a row above the font and one below.

    INCLUDE "propfont.inc"
    INCLUDE "pf_style.inc"
    INCLUDE "pf_tables.inc"
    EXTERN PF_WORK
    EXTERN pf_i_height, pf_i_first1, pf_i_first2, pf_i_first3
    EXTERN pf_i_count1, pf_i_count3, pf_i_count4

; For pf_wrap_styled.asm
    PUBLIC pf_i_get_style, pf_i_extra, pf_i_lead, pf_i_lean
    defc pf_i_get_style = get_style
    defc pf_i_extra = extra
    defc pf_i_lead = lead
    defc pf_i_lean = lean

; As in propfont.asm, which leaves the last page of its work RAM free from $30
    defc TAB     = PF_WORK/256
    defc GT      = TAB+TABLE_PAGES
    defc LAST    = PF_WORK+TABLE_PAGES*256+$300
    defc PART    = LAST+$40    ; the unfinished column; 16 bytes each
    defc OUTC    = PART+16          ; a full one
    defc SMEAR   = PART+32
    defc SLIP    = PART+48
    defc GLYPHS  = PART+64          ; what goes into the glyph table for STRIP: widths,
    defc STRING  = GLYPHS+48        ; addresses low, high. And its columns as text: 1, 2...
    defc EDGE1   = STRING+17
    defc EDGE2   = EDGE1+16
    defc MID     = EDGE2+17         ; the shape that the outline goes around, between empty rows
; From IX, which goes along the rows
    defc MIDDLE  = $90              ; where in the page it starts
    defc TO_OUT  = $50-MIDDLE
    defc TO_EDGE1 = $C1-MIDDLE
    defc TO_EDGE2 = $D1-MIDDLE
    defc TO_MID  = $E2-MIDDLE
    defc COLUMNS = 16
    defc DOTS    = $55              ; the underline, at odd screen positions; dim starts with them

IF PF_TABLES != 4
    EXTERN pf_i_startmask
IF PF_TABLES == 2
MACRO TURN_L                        ; A = pixels, H = table page -> L = A rotated
    ld l,a
    ld l,(hl)
ENDM
ELSE
    EXTERN pf_i_rotate, pf_i_turn
MACRO TURN_L                        ; A = pixels -> L = A rotated
    call pf_i_rotate
    ld l,a
ENDM
ENDIF

; A = shift: get ready for TURN_L -> A = the mask of the part for the next column.
; Keeps BC and DE.
set_turn:
    push af
    ld hl,pf_i_startmask
    add a,l
    ld l,a
    jr nc,st_same
    inc h
st_same:
    ld a,(hl)
    cpl
    ld l,a
    pop af
IF PF_TABLES == 2
    add a,TAB
    ld h,a
ELSE
    push hl
    call pf_i_turn
    pop hl
ENDIF
    ld a,l
    ret
ENDIF

pf_set_style:
    ld (style),a
    ret

; ---------------------------------------------------------------- measure

pf_styled_width:
    push hl
    call pf_text_width
    pop de
    ld a,h                          ; nothing to draw, nothing to add
    or l
    ret z
    push hl
    call get_style
    pop hl
    ld a,(extra)
    or a
    jr z,sw_ends
    ld b,GT
sw_next:                            ; more for each glyph
    ld a,(de)
    inc de
    or a
    jr z,sw_ends
    push hl
    ld hl,pf_i_first1
    sub (hl)
    ld hl,pf_i_count1
    cp (hl)
    pop hl
    jr nc,sw_next
    ld c,a
    ld a,(bc)
    or a
    jr z,sw_next
    ld a,(extra)
    call add_hl
    jr sw_next
sw_ends:
    ld a,(lean)
    call add_hl
    ld a,(lead)
add_hl:                             ; HL = HL + A
    add a,l
    ld l,a
    ret nc
    inc h
    ret

; Work out what the style does to the current font. Destroys A, B, C, HL.
get_style:
    ld a,(pf_i_height)
    ld c,a
    ld a,(style)
    ld b,a
    and PF_BOLD
    ld (bold),a
    ld h,a
    xor a
    ld l,a                          ; H = extra, L = pad
    bit 4,b                         ; PF_OUTLINE
    jr z,gs_lead
    inc h
    ld a,c
    cp 15                           ; there must be room for a row above and one below
    jr nc,gs_full
    inc l
gs_full:
    ld a,1
gs_lead:
    ld (lead),a
    ld a,h
    ld (extra),a
    ld a,l
    ld (pad),a
    add a,c
    ld c,0
    bit 1,b                         ; PF_ITALIC
    jr z,gs_lean
    dec a                           ; (height + pad - 1) / 3
    dec c
gs_three:
    inc c
    sub 3
    jr nc,gs_three
gs_lean:
    ld a,c
    ld (lean),a
    ret

; ---------------------------------------------------------------- draw

pf_draw_styled:
    ld a,(style)
    or a
    jp z,pf_draw
    ld (text+1),hl
    push bc
    ld (left+1),de
    ld a,e
    rrca
    ld a,DOTS                       ; they stay in step with the screen
    jr nc,ds_even
    cpl
ds_even:
    ld (dots+1),a
    call in_reach
    pop hl
    ret nc
    push ix

    push hl
    call get_style
    pop hl
    ld a,(pad)
    ld e,a
    ld d,0
    or a
    sbc hl,de
    ld (top+1),hl
    ld hl,PART
    add hl,de
    ld (part1+1),hl
    ld (part2+1),hl
    ld hl,pf_i_height               ; STRIP has the rows around the font too
    ld a,(hl)
    ld (height),a
    add a,e
    add a,e
    ld (hl),a
    ld a,(pf_i_first1)
    ld (first+1),a
    ld a,(pf_i_count1)
    ld (count+1),a
    ld hl,PART
    ld b,4*16
    xor a
ds_clear:
    ld (hl),a
    inc l
    djnz ds_clear
    ld (some+1),a
    ld (shift+1),a
    ld (column+1),a
    ld b,COLUMNS                    ; HL = GLYPHS
ds_widths:
    ld (hl),8
    inc l
    djnz ds_widths
    ld de,STRIP
    ld b,COLUMNS
ds_glyphs:
    ld (hl),e
    ld a,l
    add a,COLUMNS
    ld l,a
    ld (hl),d
    sub COLUMNS-1
    ld l,a
    ld a,e
    add a,16
    ld e,a
    jr nc,ds_same
    inc d
ds_same:
    djnz ds_glyphs
    ld hl,STRING
    ld a,1
ds_string:
    ld (hl),a
    inc l
    inc a
    cp COLUMNS+1
    jr nz,ds_string
    ld (hl),0
    ld hl,EDGE1
    ld b,16+17+17
    xor a
ds_edges:
    ld (hl),a
    inc l
    djnz ds_edges

next:
text:
    ld hl,0
    ld a,(hl)
    or a
    jp z,finish
    inc hl
    ld (text+1),hl
first:
    sub 0
count:
    cp 0
    jr nc,next
    ld e,a
    ld d,GT
    ld a,(de)
    or a
    jr z,next
    ld (some+1),a
piece:                              ; E = its number, A = its width
    ld d,GT+1
    ld c,0
    or a
    jp p,narrow
    and $7F                         ; 8 pixels, and on to an extra piece
    sub 8
    ld hl,count+1
    add a,(hl)
    ld c,a
    ld a,8
    jr advance
narrow:
    ld hl,extra
    add a,(hl)
advance:
    ld b,a
    ld a,c
    ld (chain+1),a
    ld a,(de)
    ld c,a
    inc d
    ld a,(de)
    ld d,a
    ld e,c                          ; DE = the glyph's pixels
    ld a,(height)
    ld ixl,a
shift:
    ld a,0
    ld c,a
IF PF_TABLES == 4
    add a,a
    add a,TAB
    ld h,a
ELSE
    call set_turn
    ld (fi_rest1+1),a
    ld (fi_rest2+1),a
ENDIF
    ld a,c
    add a,b
part1:
    ld bc,0
    cp 8
    jr nc,fills
    ld (shift+1),a
in_row:                             ; the glyph ends in this column
    ld a,(de)
    inc de
IF PF_TABLES == 4
    ld l,a
    ld a,(bc)
    or (hl)
ELSE
    TURN_L
    ld a,(bc)
    or l
ENDIF
    ld (bc),a
    inc c
    dec ixl
    jr nz,in_row
added:
chain:
    ld e,0
    ld a,e
    or a
    jr z,next
    ld d,GT
    ld a,(de)
    jr piece
fills:                              ; or fills it: the full one goes to OUTC
    sub 8
    ld (shift+1),a
    ld a,(pf_i_height)              ; the rows around the font are empty
    ld bc,OUTC-1
    add a,c
    ld c,a
    xor a
    ld (bc),a
    ld (OUTC),a
part2:
    ld bc,0
fi_row:
    ld a,(de)
    inc de
IF PF_TABLES == 4
    ld l,a
    ld a,(bc)
    or (hl)
    set 4,c
    ld (bc),a
    res 4,c
    inc h
    ld a,(hl)
    ld (bc),a
    dec h
ELSE
    TURN_L
    ld a,(bc)
    xor l                           ; only the pixels already there come from PART
fi_rest1:
    and 0
    xor l
    set 4,c
    ld (bc),a
    res 4,c
    ld a,l
fi_rest2:
    and 0
    ld (bc),a
ENDIF
    inc c
    dec ixl
    jr nz,fi_row
    ld a,$FF
    call put_column
    jr nc,done
    ld a,(shift+1)
    sub 8                           ; the extra pixels can fill the next one too
    jr c,added
    ld (shift+1),a
    call take_part
    ld a,$FF
    call put_column
    jr c,added
done:
    ld a,(height)
    ld (pf_i_height),a
    pop ix
    ret

; The end of the text: what is left in PART, and room for the lean
finish:
some:
    ld a,0
    or a
    jr z,done
    call take_part
    ld hl,shift+1
    ld a,(lead)
    add a,(hl)
    ld c,a                          ; pixels inside the text; with 8 of them, 1 is lead
    ld a,(lean)
    add a,c
    jr z,fn_flush
    cp 9
    jr c,fn_last
    sub 8
    ld (hl),a
    call put_last
    jr nc,done
    call take_part                  ; empty
    ld c,a
    ld a,(shift+1)
fn_last:
    ld b,a
    ld a,(column+1)
    ld hl,GLYPHS
    add a,l
    ld l,a
    ld (hl),b
    call put_last
    jr nc,done
fn_flush:
    ld a,(column+1)
    or a
    jr z,done
    ld hl,STRING
    add a,l
    ld l,a
    ld (hl),0
    call flush
    jr done

; PART -> OUTC, and clear PART. Returns A = 0.
take_part:
    ld hl,PART
    ld b,16
tp_row:
    ld a,(hl)
    ld (hl),0
    set 4,l
    ld (hl),a
    res 4,l
    inc l
    djnz tp_row
    xor a
    ret

; put_column with C pixels inside the text
put_last:
    ld b,c
    inc b
    xor a
    jr pl_test
pl_pixel:
    scf
    rra
pl_test:
    djnz pl_pixel
    ; fall into put_column

; Style OUTC and put it in STRIP. A = its pixels that are inside the text.
; Carry clear: the rest is right of the clip rectangle.
put_column:
    ld (extent+1),a
    ld a,(pf_i_height)
    ld ixl,a
    ld a,(bold)
    or a
    jr z,pc_edge
    ld de,OUTC
    ld hl,SMEAR
pc_bold:
    ld a,(de)
    ld c,a
    ld b,0
    srl a
    rr b
    or c
    or (hl)
    ld (hl),b
    ld (de),a
    inc e
    inc l
    dec ixl
    jr nz,pc_bold
pc_edge:
    ld a,(lead)
    or a
    jr z,pc_lines
    ld ix,LAST+MIDDLE
    ld a,(pf_i_height)
    ld b,a
pc_shape:                           ; the shape, 1 pixel to the right
    ld a,(ix+TO_OUT)
    ld c,0
    srl a
    rr c
    or (ix+TO_EDGE1)
    ld (ix+TO_MID),a
    ld (ix+TO_EDGE1),c
    inc ix
    djnz pc_shape
    ld ix,LAST+MIDDLE
    ld a,(pf_i_height)
    ld b,a
pc_around:
    ld a,(ix+TO_MID)
    ld e,a
    ld c,0
    srl a
    rr c
    or (ix+TO_EDGE2)                ; the pixels right of it,
    or (ix+TO_OUT)                  ; left,
    or (ix+TO_MID-1)                ; below and above,
    or (ix+TO_MID+1)
    or e                            ; and without its own
    xor e
    ld (ix+TO_OUT),a
    ld (ix+TO_EDGE2),c
    inc ix
    djnz pc_around
pc_lines:
    ld a,(style)
    ld b,a
    ld a,(pf_i_height)
    ld ixl,a
    ld c,a
    ld a,(height)
extent:
    ld e,0
    bit 3,b                         ; PF_STRIKE
    jr z,pc_dim
    srl a
    call pc_line
    ld a,(hl)
    or e
    ld (hl),a
pc_dim:
    bit 5,b                         ; PF_DIM
    jr z,pc_under
    ld a,(top+1)                    ; the dots of the last row stay in step with the screen,
    add a,c
    dec a
    rrca
    ld a,(dots+1)
    jr nc,pc_even
    cpl
pc_even:
    ld d,a
    call first_band
    ld ixh,a
    ld hl,OUTC-1
    ld a,l
    add a,c
    ld l,a
pc_dots:
    ld a,(hl)
    and d
    ld (hl),a
    ld a,l
    dec l
    and 15                          ; OUTC is 16 bytes, aligned
    jr z,pc_under
    dec ixh
    jr z,pc_leans
    ld a,d                          ; and each row up has the other ones
    cpl
    ld d,a
    jr pc_dots
pc_leans:                           ; but where the lean moves it a pixel, the same
    ld ixh,3
    jr pc_dots
pc_under:
    ld a,(height)
    dec a
    call pc_line
    bit 2,b                         ; PF_UNDERLINE
    jr z,pc_store
dots:
    ld a,0
    and e
    or (hl)
    ld (hl),a
pc_store:
    dec c
    ld hl,OUTC
    ld a,l
    add a,c
    ld l,a                          ; the last row
    call first_band
    ld ixh,a                        ; rows before the next shift
    push hl
column:
    ld a,0
    add a,a
    add a,a
    add a,a
    add a,a
    add a,c
    ld e,a
    ld d,0
    ld hl,STRIP
    add hl,de
    ex de,hl
    pop bc
IF PF_TABLES == 4
    ld h,TAB
ELSE
    xor a
    ld (pc_shift+1),a
    call pc_turn
ENDIF
pc_row:                             ; upwards. BC = row in OUTC, DE = in STRIP
    ld a,(bc)
IF PF_TABLES == 4
    ld l,a
    set 5,c                         ; in SLIP
    ld a,(bc)
    or (hl)
    ld (de),a
    inc h
    ld a,(hl)
    ld (bc),a
    dec h
ELSE
    TURN_L
    set 5,c                         ; in SLIP
    ld a,(bc)
    xor l
pc_rest1:
    and 0
    xor l
    ld (de),a
    ld a,l
pc_rest2:
    and 0
    ld (bc),a
ENDIF
    res 5,c
    dec c
    dec de
    dec ixh
    jr nz,pc_same
    ld ixh,3
IF PF_TABLES == 4
    inc h
    inc h
ELSE
pc_shift:
    ld a,0
    inc a
    ld (pc_shift+1),a
    call pc_turn
ENDIF
pc_same:
    dec ixl
    jr nz,pc_row
    ld hl,column+1
    inc (hl)
    ld a,(hl)
    cp COLUMNS
    ret c
    jr flush

IF PF_TABLES != 4
pc_turn:                            ; A = shift of the rows to come
    call set_turn
    ld (pc_rest1+1),a
    ld (pc_rest2+1),a
    ret
ENDIF

first_band:                         ; B = style -> A = rows from the last one up to where
    ld a,b                          ; italics move over by a pixel; 0 is 256
    and PF_ITALIC
    ret z
    ld a,(pad)                      ; the row below the font moves with the last three
    add a,3
    ret

pc_line:                            ; A = row of the font -> HL = where in OUTC
    ld hl,pad
    add a,(hl)
    ld hl,OUTC
    add a,l
    ld l,a
    ret

; Draw STRIP
flush:
    xor a
    ld (column+1),a
    ld bc,$100+COLUMNS
    call swap
left:
    ld de,0
top:
    ld bc,0
    ld hl,STRING
    call pf_draw
    ld a,(first+1)
    ld b,a
    ld a,(count+1)
    ld c,a
    call swap
    ld hl,(left+1)
    ld de,COLUMNS*8
    add hl,de
    ld (left+1),hl
; Carry clear: left is at or beyond the right of the clip rectangle
in_reach:
    ld hl,(left+1)
    ld de,(pf_clip_r)
    or a
    sbc hl,de
    add hl,hl
    ret

; Exchange the current font and STRIP's. B, C = first character and count of the new one
swap:
    ld a,b
    ld (pf_i_first2),a
    ld (pf_i_first3),a
    ld a,c
    ld (pf_i_count3),a
    ld (pf_i_count4),a
    ld hl,GLYPHS
    ld d,GT
sw_page:
    ld e,0
    ld b,COLUMNS
sw_byte:
    ld a,(de)
    ld c,(hl)
    ld (hl),a
    ld a,c
    ld (de),a
    inc l
    inc e
    djnz sw_byte
    inc d
    ld a,d
    cp GT+3
    jr nz,sw_page
    ret

style:  defb PF_PLAIN
bold:   defb 0                      ; 1 or 0
lead:   defb 0                      ; the same for outline
extra:  defb 0                      ; pixels that a glyph gets wider: bold + lead
pad:    defb 0                      ; empty rows above and below the font: 1 or 0
lean:   defb 0                      ; pixels that the top row leans to the right
height: defb 0                      ; of the font

    SECTION bss_user
STRIP:
    defs COLUMNS*16
