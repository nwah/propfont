; One row of a strip: ROW_BEGIN completes the byte in A, ROW_END starts the next.
; H = table page, DE = glyph, BC = cur[]. With fewer tables, B = table page, HL = cur[], and
; ROW_BEGIN leaves the rotated byte in C.
IF PF_TABLES == 4
MACRO ROW_BEGIN
    ld a,(de)
    inc de
    ld l,a
    ld a,(bc)
    or (hl)
ENDM
MACRO ROW_END
    inc h
    ld a,(hl)
    ld (bc),a
    dec h
    inc c
ENDM
ELSE
IF PF_TABLES == 2
MACRO TURNED                        ; A = the glyph's row, rotated
    ld a,(de)
    inc de
    ld c,a
    ld a,(bc)
ENDM
ELSE
MACRO TURNED
    ld a,(de)
    inc de
    or a                            ; many are empty
    call nz,rotate
ENDM
ENDIF
MACRO ROW_BEGIN
    TURNED
    ld c,a
    and ixh
    or (hl)
ENDM
MACRO ROW_END
    ld a,c
    and ixl
    ld (hl),a
    inc l
ENDM
ENDIF
