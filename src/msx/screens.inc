; Several of the MSX's screens, for ../z88dk/propfont.asm: calls into the module of the current one,
; pf_screen*.asm. Each has a table, see driver_end.inc, which pf_set_graphics puts into the code.

    PUBLIC pf_i_column, pf_i_mode, pf_i_rows, pf_i_n1, pf_i_n2, pf_i_n3, pf_i_index
    defc pf_i_column = column
    defc pf_i_mode   = mode
    defc pf_i_rows   = rows
    defc pf_i_n1     = n1
    defc pf_i_n2     = n2
    defc pf_i_n3     = n3
    defc pf_i_index  = index

; The one that pf_init sets: the first there is
IFDEF PF_SCREEN2
    defc FIRST_SCREEN = 2
ELSE
IFDEF PF_SCREEN5
    defc FIRST_SCREEN = 5
ELSE
IFDEF PF_SCREEN6
    defc FIRST_SCREEN = 6
ELSE
IFDEF PF_SCREEN7
    defc FIRST_SCREEN = 7
ELSE
    defc FIRST_SCREEN = 8
ENDIF
ENDIF
ENDIF
ENDIF

MACRO SCREEN_ENTER                  ; keep the other set and IY, which SCREEN 5 to 8 use
    exx
    push hl
    push de
    push bc
    push iy
    exx
ENDM
MACRO SCREEN_LEAVE
    call leave
    exx
    pop iy
    pop bc
    pop de
    pop hl
    exx
ENDM
MACRO CELL1
to_cell1:
    call 0
ENDM
MACRO CELL2
to_cell2:
    call 0
ENDM
MACRO CELL3
to_cell3:
    call 0
ENDM
MACRO NEXT_COLUMN
to_next_column:
    call 0
ENDM
MACRO SKIP_COLUMN
to_skip_column:
    call 0
ENDM

place:
    jp 0
read_strip:
    jp 0
write_strip:
    jp 0
leave:
    jp 0
pf_set_screen:
    ld (screen),hl
set_page:
    jp none                         ; until pf_init
set_up:
    jp 0
pf_set_colors:
    jp none
none:
    ret

; A = the SCREEN number: draw there from now on, in its usual colors. Clips to the whole screen
pf_set_graphics:
    ld b,a
    ld hl,screens
sg_find:
    ld a,(hl)
    or a
    ret z                           ; not one of them
    inc hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    cp b
    jr nz,sg_find
    ex de,hl                        ; its table
    ld de,slots
    ld b,(slots_end-slots)/2
sg_slot:
    ld a,(de)
    inc de
    ld c,a
    ld a,(de)
    inc de
    push de
    ld d,a
    ld e,c
    ld a,(hl)
    ld (de),a
    inc hl
    inc de
    ld a,(hl)
    ld (de),a
    inc hl
    pop de
    djnz sg_slot
    ld a,(hl)
    ld (direct1+1),a
    inc hl
    ld a,(hl)
    ld (direct2+1),a
    inc hl
    ld a,(hl)
    ld (pf_clip_b),a
    inc hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    ld (pf_clip_r),de
    ld hl,0
    ld (pf_clip_l),hl
    xor a
    ld (pf_clip_t),a
    call pf_set_clip
    ld hl,(screen)
    call set_page
    jr set_up

slots:                              ; in the order of the drivers' tables
    defw place+1, read_strip+1, write_strip+1, leave+1, set_page+1, set_up+1, pf_set_colors+1
    defw to_cell1+1, to_cell2+1, to_cell3+1, to_next_column+1, to_skip_column+1, to_strips+1
slots_end:

screens:
IFDEF PF_SCREEN2
    EXTERN pf_i_screen2
    defb 2
    defw pf_i_screen2
    defb 4
    defw pf_i_screen2
ENDIF
IFDEF PF_SCREEN5
    EXTERN pf_i_screen5
    defb 5
    defw pf_i_screen5
ENDIF
IFDEF PF_SCREEN6
    EXTERN pf_i_screen6
    defb 6
    defw pf_i_screen6
ENDIF
IFDEF PF_SCREEN7
    EXTERN pf_i_screen7
    defb 7
    defw pf_i_screen7
ENDIF
IFDEF PF_SCREEN8
    EXTERN pf_i_screen8
    defb 8
    defw pf_i_screen8
ENDIF
    defb 0
screen: defw 0
