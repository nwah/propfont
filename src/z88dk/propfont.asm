; propfont core, for every z88dk target. Self-modifying: must run from RAM. Not reentrant.
;
; The screen is made of 8x8 cells, 32 or 64 across, so a strip of text 8 pixels wide
; is written downwards, a cell at a time. cur[] holds the unfinished strip. When
; a glyph fills it, each row is finished, sent to the screen and started again in
; one go. Only strips at the edges, and modes the machine can't draw directly,
; go through a buffer.
; Shifts are table lookups: page 2n is byte >> n, page 2n+1 is byte << (8-n). There can be
; fewer tables, or none: see pf_tables.inc. Then a byte is rotated, and IXH and IXL are the
; masks of its parts for this strip and the next.
;
; What depends on the machine's screen is in its screen.inc, or for the MSX2's in ../msx/pf_screen*.asm,
; which ../msx/screens.inc switches between:
;   DIRECT_FROM, DIRECT_MODES   the modes that can be drawn directly
;   strips          for each mode, the size of a row's code and 8 rows of it
;   pf_set_screen   HL = screen
;   place           A = line: the strips to come start there
;   CELL1-CELL3     go to the strip's first, second and third cell
;   NEXT_COLUMN, SKIP_COLUMN   after a strip drawn directly, and any other
;   read_strip      screen -> BG
;   write_strip     OUTB -> screen
;   SCREEN_ENTER, SCREEN_LEAVE   around it all

    INCLUDE "propfont.inc"
    INCLUDE "pf_tables.inc"
    EXTERN PF_WORK

    defc TAB   = PF_WORK/256        ; TABLE_PAGES pages of shifts
    defc GT    = TAB+TABLE_PAGES             ; glyph widths, address low, address high
    defc CUR   = PF_WORK+TABLE_PAGES*256+$300 ; 16 bytes each
    defc OUTB  = CUR+16
    defc BG    = CUR+32
    defc ROWS  = 16                 ; pf_style.asm uses the rest of the last page

; What the optional pf_style.asm and pf_wrap.asm need to know
    PUBLIC pf_i_height, pf_i_first1, pf_i_first2, pf_i_first3
    PUBLIC pf_i_count1, pf_i_count3, pf_i_count4, pf_i_wide_width, pf_i_pitch
    defc pf_i_pitch = pitch
    defc pf_i_wide_width = wide_width
    defc pf_i_height = height
    defc pf_i_first1 = first1+1
    defc pf_i_first2 = first2+1
    defc pf_i_first3 = first3+1
    defc pf_i_count1 = count1+1
    defc pf_i_count3 = count3+1
    defc pf_i_count4 = count4+1

IF PF_TABLES == 0
    PUBLIC pf_i_rotate, pf_i_turn
    defc pf_i_rotate = rotate
    defc pf_i_turn = turn
ENDIF
IF PF_TABLES != 4
    PUBLIC pf_i_startmask
    defc pf_i_startmask = startmask
    defc AFTER = next_shift         ; where to go on after a glyph
ELSE
    defc AFTER = next
ENDIF

    INCLUDE "pf_rows.inc"

IFDEF PF_MULTI
    INCLUDE "../msx/screens.inc"
ELSE
IFDEF __MSX__
    INCLUDE "../msx/screen.inc"
ELSE
IFDEF __SPECTRUM__
    INCLUDE "../zx/screen.inc"
ELSE
IFDEF __ADAM__
    INCLUDE "../adam/screen.inc"
ELSE
    ERROR "propfont: no support for this target (assemble with -D__MSX__, -D__SPECTRUM__ or -D__ADAM__)"
ENDIF
ENDIF
ENDIF
ENDIF

; ---------------------------------------------------------------- setup

pf_init:
    xor a
    ld (fixed+1),a
IFDEF PF_MULTI
    ld (screen),hl
ELSE
    call pf_set_screen
ENDIF
IF PF_TABLES == 4
    ld hl,PF_WORK
    ld c,0                          ; shift
in_byte:
    ld d,l
    ld e,0
    ld b,c
    inc b
    jr in_test
in_shift:
    srl d
    rr e
in_test:
    djnz in_shift
    ld (hl),d
    inc h
    ld (hl),e
    dec h
    inc l
    jr nz,in_byte
    inc h
    inc h
    inc c
    bit 3,c
    jr z,in_byte
ENDIF
IF PF_TABLES == 2
    ld l,0
in_byte:
    ld h,TAB
    ld a,l
    ld b,8
in_page:
    ld (hl),a
    rrca
    inc h
    djnz in_page
    inc l
    jr nz,in_byte
ENDIF
IFDEF PF_MULTI
    ld a,FIRST_SCREEN
    call pf_set_graphics
ELSE
    ld hl,0
    ld (pf_clip_l),hl
    inc h
    ld (pf_clip_r),hl
    xor a
    ld (pf_clip_t),a
    ld a,PF_SCREEN_HEIGHT
    ld (pf_clip_b),a
    call pf_set_clip
ENDIF
    ld a,PF_COPY
    ; fall into pf_set_mode

pf_set_mode:
    ld (mode),a
    add a,a
    ld e,a
    ld d,0
    ld hl,blends
    add hl,de
    ld e,(hl)
    inc hl
    ld d,(hl)
    ld (toblend+1),de
    ret

pf_set_clip:
    ld hl,(pf_clip_r)
    ld de,(pf_clip_l)
    scf
    sbc hl,de                       ; right - left - 1
    jr c,sc_empty
IFDEF PF_MULTI
    ld de,(pf_clip_r)
    dec de
    ld a,e
ELSE
    ld a,(pf_clip_r)
    dec a
    ld e,a
ENDIF
    and 7
    ld hl,endmask+1
    call index
    ld (rmask),a
IFDEF PF_MULTI
    ld a,d
    rra
    ld a,e
    rra
    rrca
    rrca
    and 63
ELSE
    ld a,e
    rrca
    rrca
    rrca
    and 31
ENDIF
    ld (rcol),a
    ret
sc_empty:
    xor a
    ld (pf_clip_t),a
    ld (pf_clip_b),a
    ret

index:                              ; A = (HL+A)
    add a,l
    ld l,a
    jr nc,ix_same
    inc h
ix_same:
    ld a,(hl)
    ret

pf_set_font:
    ld a,(hl)
    ld c,a
    and $7F
    ld (height),a
    inc hl
    ld a,(hl)
    ld (first1+1),a
    ld (first2+1),a
    ld (first3+1),a
    inc hl
    ld a,(hl)
    ld (count1+1),a
    ld (count2+1),a
    ld (count3+1),a
    ld (count4+1),a
    ld (count5+1),a
    inc hl
    inc hl
    ld b,a
    bit 7,c
    jr z,sf_narrow
    add a,(hl)                      ; the extra pieces come after the glyphs
    inc hl
    ld b,a
sf_narrow:
    push bc
    ld c,b
    ld b,0
    ld de,GT*256
    ldir
    pop bc
    ld a,(height)
    ld c,a
    ex de,hl                        ; DE = glyph bytes
    ld hl,(GT+1)*256
sf_glyph:
    ld (hl),e
    inc h
    ld (hl),d
    dec h
    inc l
    ld a,e
    add a,c
    ld e,a
    jr nc,sf_same
    inc d
sf_same:
    djnz sf_glyph
    ret

; ---------------------------------------------------------------- measure

pf_set_fixed:
    ld (fixed+1),a
    ret

; A = the width of all glyphs, that of the space; or 0 if they can differ, or there is no space
; to tell. Destroys BC, DE and HL.
pitch:
fixed:
    ld a,0                          ; set by pf_set_fixed
    or a
    ret z
    ld a,32
    ld hl,first1+1
    sub (hl)
    ld hl,count1+1
    cp (hl)
    jr nc,pi_none
    ld e,a
    ld d,GT
    ld a,(de)
    or a
    call m,wide_width
    ret
pi_none:
    xor a
    ret

pf_text_width:
    push hl
    call pitch
    pop hl
    or a
    jr nz,tw_fixed
    ex de,hl
    ld hl,0
tw_next:
    ld a,(de)
    inc de
    or a
    ret z
first1:
    sub 0
count1:
    cp 0
    jr nc,tw_next
    push de
    ld e,a
    ld d,GT
    ld a,(de)
    or a
    call m,wide_width
    ld e,a
    ld d,0
    add hl,de
    pop de
    jr tw_next

tw_fixed:                           ; the length times A
    ld e,a
    xor a
    ld b,a
    ld c,a
    cpir                            ; BC = -1 - length
    ld a,b
    cpl
    ld b,a
    ld a,c
    cpl
    ld c,a
    ld hl,0
tw_bit:
    srl e
    jr nc,tw_double
    add hl,bc
tw_double:
    sla c
    rl b
    ld a,e
    or a
    jr nz,tw_bit
    ret

; A = width byte of a wide glyph -> A = its whole width. Destroys BC, DE.
wide_width:
    ld b,0
ww_next:
    ld c,a
    ld a,b
    add a,8
    ld b,a
    ld a,c
    and $7F
    sub 8
count2:
    add a,0
    ld e,a
    ld d,GT
    ld a,(de)
    or a
    jp m,ww_next
    add a,b
    ret

; ---------------------------------------------------------------- draw

pf_draw:
    push ix
    SCREEN_ENTER
    push hl
    pop ix
    ld (dr_x+1),de

; Rows inside the clip rectangle: skip = first one, rows = how many
    ld a,(pf_clip_t)
    ld l,a
    ld h,0
    or a
    sbc hl,bc
    jp p,dr_top
    ld hl,0
dr_top:
    ld a,h
    or a
    jp nz,quit
    ld a,(height)
    ld e,a
    ld a,l
    cp e
    jp nc,quit
    ld (skip),a
    ld d,a
    ld a,(pf_clip_b)
    ld l,a
    ld h,0
    or a
    sbc hl,bc
    jp m,quit
    ld a,h
    or a
    jr nz,dr_all
    ld a,l
    cp e
    jr c,dr_some
dr_all:
    ld a,e
dr_some:
    sub d
    jp c,quit
    jp z,quit
    ld (rows),a
    ld a,c
    add a,d
    ld (top),a

; Whole glyphs left of the rectangle. HL = x - left edge
dr_x:
    ld hl,0
    ld de,(pf_clip_l)
    or a
    sbc hl,de
    jp p,dr_start
dr_left:
    ld a,(ix+0)
    or a
    jp z,quit
first2:
    sub 0
count3:
    cp 0
    jr nc,dr_drop
    ld e,a
    ld d,GT
    ld a,(de)
    or a
    call m,wide_width
    ld e,a
    ld d,0
    ld b,h
    ld c,l
    add hl,de
    bit 7,h
    jr nz,dr_drop
    ld a,h
    or l
    jr nz,dr_reach
    inc ix                          ; ends right at the edge
    jr dr_start
dr_drop:
    inc ix
    jr dr_left
dr_reach:
    ld h,b
    ld l,c

dr_start:
    ld a,h                          ; the left edge: the text's or the rectangle's
    ld de,(pf_clip_l)
    add hl,de
    rlca
IFDEF PF_MULTI
    ld b,d                          ; all 9 bits of it, in BC
    ld c,e
    jr c,dr_edge
    ld b,h
    ld c,l
dr_edge:
ELSE
    ld a,e
    jr c,dr_edge
    ld a,l
dr_edge:
    ld c,a
ENDIF
    ld de,(pf_clip_r)
    push hl
    or a
    sbc hl,de
    pop hl
    jp p,quit                       ; all of it right of the rectangle
    ld a,l
    and 7
IF PF_TABLES == 4
    call set_shift
ELSE
    ld (shift+1),a
    ld (text+1),ix                  ; the masks go there
ENDIF
    sra h                           ; column = x / 8
    rr l
    sra h
    rr l
    sra h
    rr l
    ld a,l
    ld (column+1),a
    ld a,c
    and 7
    ld hl,startmask
    call index
    ld (lmask),a
IFDEF PF_MULTI
    ld a,b
    rra
    ld a,c
    rra
    rrca
    rrca
    and 63
ELSE
    ld a,c
    rrca
    rrca
    rrca
    and 31
ENDIF
    ld (lcol),a

; In a mode that can be, columns lcol+1 to rcol-1 are drawn directly
    ld b,a
    inc a
    ld (inner1+1),a
    ld a,(mode)
IFDEF PF_MULTI
direct1:
    sub 0                           ; both set by pf_set_graphics
direct2:
    cp 0
ELSE
    sub DIRECT_FROM
    cp DIRECT_MODES
ENDIF
    ld a,0
    jr nc,dr_inner
    ld a,(rcol)
    sub b
    jr z,dr_inner
    dec a
dr_inner:
    ld (inner2+1),a

; Split the rows where the 8-line cells meet
    ld a,(top)
    call place
    ld a,(top)
    and 7
    ld b,a
    ld a,(rows)
    ld c,a
    ld a,8
    sub b
    cp c
    jr c,dr_two
    ld a,c
dr_two:
    ld (n1),a
    ld b,a
    ld a,c
    sub b
    ld c,a                          ; left for the second and third cell
    ld a,b
    call strip
    ld (seg1+1),hl
    ld a,c
    cp 8
    jr c,dr_three
    ld a,8
dr_three:
    ld (n2),a
    ld b,a
    ld a,c
    sub b
    ld (n3),a
    ld c,a
    ld a,b
    call strip
    ld (seg2+1),hl
    ld a,c
    call strip
    ld (seg3+1),hl
    ld a,(n2)
    call branch
    ld (more2),a
    ld a,(n3)
    call branch
    ld (more3),a

; Enter the unrolled code at the number of rows
    ld a,(rows)
    ld e,a
    ld a,ROWS
    sub e
    ld e,a
    ld d,0
    ld hl,inside
    ld b,S_INSIDE
    call times
    ld (toinside+1),hl
    ld hl,compose
    ld b,S_COMPOSE
    call times
    ld (tocompose+1),hl
    ld a,(skip)
    ld (inskip+1),a
    ld (crskip+1),a
    ld hl,cross
    or a
    jr z,dr_whole
    ld hl,(toinside+1)              ; step over hidden rows first
    ld (inskipped+1),hl
    ld hl,inskip
    ld (toinside+1),hl
    ld hl,crskip
dr_whole:
    ld (tocross+1),hl
    ld (tocross2+1),hl
    ld hl,AFTER
    ld (after+1),hl
    ld hl,CUR
    ld b,ROWS
    xor a
dr_clear:
    ld (hl),a
    inc l
    djnz dr_clear

; ---- the loop over the string
IF PF_TABLES != 4
next_shift:                         ; rotate by the glyph's shift, and set the masks
    ld a,(shift+1)
IF PF_TABLES == 2
    ld c,a
    add a,TAB
    ld (page+1),a
    ld a,c
ELSE
    call turn
ENDIF
    ld hl,startmask
    add a,l
    ld l,a
    jr nc,ns_same
    inc h
ns_same:
    ld a,(hl)
    ld ixh,a
    cpl
    ld ixl,a
ENDIF
next:
IF PF_TABLES == 4
    ld a,(ix+0)
    inc ix
ELSE
text:
    ld hl,0
    ld a,(hl)
    inc hl
    ld (text+1),hl
ENDIF
    or a
    jp z,finish
first3:
    sub 0
count4:
    cp 0
    jr nc,next
    ld l,a
glyph:
    ld h,GT
    ld a,(hl)
    inc h
    ld e,(hl)
    inc h
    ld d,(hl)
shift:
    add a,0
    cp 8
    jr nc,crosses
    ld (shift+1),a                  ; the glyph ends in this strip
IF PF_TABLES == 4
    add a,a
    add a,TAB
page:
    ld h,0
    ld (page+1),a
    ld bc,CUR
ELSE
IF PF_TABLES == 2
    ld a,(page+1)
    ld b,a
ENDIF
    ld hl,CUR
ENDIF
toinside:
    jp 0
crosses:                            ; the glyph fills it
    sub 8
    jp m,wide
    ld (shift+1),a
IF PF_TABLES == 4
    add a,a
    add a,TAB
    ld hl,page+1
    ld b,(hl)
    ld (hl),a
    ld h,b
ENDIF
tocross:
    jp 0

inskip:
    ld a,0
    add a,e
    ld e,a
    jr nc,inskipped
    inc d
inskipped:
    jp 0
crskip:
    ld a,0
    add a,e
    ld e,a
    jr nc,cross
    inc d

; Finish the strip. DE = glyph, H = table page if there are all
cross:
IF PF_TABLES == 4
    ld bc,CUR
ELSE
IF PF_TABLES == 2
page:
    ld b,0
ENDIF
    ld hl,CUR
ENDIF
column:
    ld a,0
inner1:
    sub 0
inner2:
    cp 0
    jr nc,slow
    CELL1
seg1:
    call 0
more2:
    jr moved                        ; or ld l,n (cp n) when there is a second cell
    CELL2
seg2:
    call 0
more3:
    jr moved                        ; or the same
    CELL3
seg3:
    call 0
moved:
    NEXT_COLUMN
    ld hl,column+1
    inc (hl)
after:
    jp next                         ; or wide_more

; The same through the buffer, for edges and for modes that read the screen
slow:
tocompose:
    call 0
    ld a,$FF
    call masked
    SKIP_COLUMN
    ld a,(column+1)
    inc a
    jp m,moved                      ; still left of the screen
    ld b,a
    ld a,(rcol)
    cp b
    jr nc,moved
quit:
    SCREEN_LEAVE
    pop ix
    ret

finish:                             ; what is left in cur[]
    ld a,(shift+1)
    or a
    jr z,quit
    ld hl,endmask
    call index
    ld hl,CUR
    ld de,OUTB
    ld bc,ROWS
    ldir
    call masked
    jr quit

; An 8-pixel piece with more to its right: A = 128 + shift + extra piece.
; The shift stays the same, so go straight on to the next piece.
wide:
    and $7F
    ld hl,shift+1
    sub (hl)
count5:
    add a,0
    ld (piece+1),a
    ld hl,wide_more
    ld (after+1),hl
IF PF_TABLES == 4
    ld a,(page+1)
    ld h,a
ENDIF
tocross2:
    jp 0
wide_more:
    ld hl,AFTER
    ld (after+1),hl
piece:
    ld l,0
    jp glyph

IF PF_TABLES == 4
; A = shift: set it and its table page
set_shift:
    ld (shift+1),a
    add a,a
    add a,TAB
    ld (page+1),a
    ret
ENDIF
IF PF_TABLES == 0
; A = shift -> rotate turns by it. Only destroys HL and F.
turn:
    push af
    ld hl,turns
    add a,l
    ld l,a
    jr nc,tu_same
    inc h
tu_same:
    ld a,(hl)
    ld (rotate+1),a
    pop af
    ret

; Rotate A right by the current shift. Only destroys F.
rotate:
    jr turn0
turn4:
    rrca
turn3:
    rrca
turn2:
    rrca
turn1:
    rrca
turn0:
    ret
turn5:                              ; or the shorter way, to the left
    rlca
turn6:
    rlca
turn7:
    rlca
    ret
turns:
    defb turn0-rotate-2, turn1-rotate-2, turn2-rotate-2, turn3-rotate-2
    defb turn4-rotate-2, turn5-rotate-2, turn6-rotate-2, turn7-rotate-2
ENDIF

; HL = HL + B * DE
times:
    add hl,de
    djnz times
    ret

; A = rows in a cell -> HL = the code that draws them
strip:
    ld e,a
    ld a,8
    sub e
    ld e,a
    ld d,0
    ld a,(mode)
    ld b,a
    add a,a
    add a,b
IFDEF PF_MULTI
to_strips:
    ld hl,0
ELSE
    ld hl,strips
ENDIF
    call index
    ld b,a
    inc hl
    ld a,(hl)
    inc hl
    ld h,(hl)
    ld l,a
    jr times

branch:                             ; A = opcode for more2 and more3
    or a
IF PF_TABLES == 4
    ld a,$2E                        ; ld l,n
ELSE
    ld a,$FE                        ; cp n: L is in use
ENDIF
    ret nz
    ld a,$18                        ; jr
    ret

; Draw outb[] in the current column through the masks. A = mask
masked:
    ld c,a
    ld a,(column+1)
    or a
    ret m
    ld b,a
    ld hl,lcol
    cp (hl)
    ret c
    jr nz,ma_right
    ld a,(lmask)
    and c
    ld c,a
ma_right:
    ld a,(rcol)
    cp b
    ret c
    jr nz,ma_mask
    ld a,(rmask)
    and c
    ld c,a
ma_mask:
    ld a,c
    or a
    ret z
    inc a
    jr nz,ma_read
    ld a,(mode)                     ; whole bytes, copied: no need to read
    dec a
    cp 2
    jr c,ma_blend
ma_read:
    push bc
    call read_strip
    pop bc
ma_blend:
    ld a,(rows)
    ld b,a
    ld hl,OUTB
    ld de,BG
toblend:
    call 0
    jp write_strip

; Combine outb[] at HL with the background at DE: B rows, C = mask
blend_or:
    ld a,(hl)
    and c
    ex de,hl
    or (hl)
    ex de,hl
    ld (hl),a
    inc l
    inc e
    djnz blend_or
    ret
blend_copy:
    ld a,(de)
    xor (hl)
    and c
    ex de,hl
    xor (hl)
    ex de,hl
    ld (hl),a
    inc l
    inc e
    djnz blend_copy
    ret
blend_invert:
    ld a,(de)
    xor (hl)
    cpl
    and c
    ex de,hl
    xor (hl)
    ex de,hl
    ld (hl),a
    inc l
    inc e
    djnz blend_invert
    ret
blend_xor:
    ld a,(hl)
    and c
    ex de,hl
    xor (hl)
    ex de,hl
    ld (hl),a
    inc l
    inc e
    djnz blend_xor
    ret
blend_erase:
    ld a,(hl)
    and c
    cpl
    ex de,hl
    and (hl)
    ex de,hl
    ld (hl),a
    inc l
    inc e
    djnz blend_erase
    ret

; ---------------------------------------------------------------- unrolled rows

IF PF_TABLES == 4
    defc S_INSIDE    = 7            ; bytes a row
    defc S_COMPOSE   = 15
ELSE
    defc S_INSIDE    = 9-PF_TABLES   ; 7 or 9
    defc S_COMPOSE   = 20-PF_TABLES  ; 18 or 20
ENDIF

inside:                             ; add the glyph's row to the unfinished byte
    REPT 16
IF PF_TABLES == 4
    ld a,(de)
    inc de
    ld l,a
    ld a,(bc)
    or (hl)
    ld (bc),a
    inc c
ELSE
    TURNED                          ; the glyph ends here: no part for the next one
    or (hl)
    ld (hl),a
    inc l
ENDIF
    ENDR
inside_end:
    jp AFTER

compose:                            ; complete the byte into outb[], start the next
    REPT 16
    ROW_BEGIN
IF PF_TABLES == 4
    set 4,c
    ld (bc),a
    res 4,c
ELSE
    set 4,l
    ld (hl),a
    res 4,l
ENDIF
    ROW_END
    ENDR
compose_end:
    ret

    ASSERT inside_end-inside == 16*S_INSIDE
    ASSERT compose_end-compose == 16*S_COMPOSE

blends:    defw blend_or, blend_copy, blend_invert, blend_xor, blend_erase
startmask: defb $FF,$7F,$3F,$1F,$0F,$07,$03,$01
endmask:   defb $00,$80,$C0,$E0,$F0,$F8,$FC,$FE,$FF

pf_clip_l: defw 0
pf_clip_r: defw 0
pf_clip_t: defb 0
pf_clip_b: defb 0
mode:      defb 0
height:    defb 1
skip:      defb 0
rows:      defb 0
top:       defb 0
n1:        defb 0                   ; rows in each cell
n2:        defb 0
n3:        defb 0
lcol:      defb 0                   ; first and last column, and their masks
rcol:      defb 0
lmask:     defb 0
rmask:     defb 0
