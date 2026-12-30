; The start of a screen's module, pf_screen*.asm: what it uses of the core
    DEFINE PF_DRIVER
    INCLUDE "propfont.inc"
    INCLUDE "pf_tables.inc"
    EXTERN PF_WORK, pf_i_column, pf_i_mode, pf_i_rows, pf_i_n1, pf_i_n2, pf_i_n3, pf_i_index
    defc column = pf_i_column
    defc mode   = pf_i_mode
    defc rows   = pf_i_rows
    defc n1     = pf_i_n1
    defc n2     = pf_i_n2
    defc n3     = pf_i_n3
    defc index  = pf_i_index
IF PF_TABLES == 0
    EXTERN pf_i_rotate
    defc rotate = pf_i_rotate
ENDIF
    defc OUTB   = PF_WORK+TABLE_PAGES*256+$310
    defc BG     = OUTB+16
    INCLUDE "pf_rows.inc"
