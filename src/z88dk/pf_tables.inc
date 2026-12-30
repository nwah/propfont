; How many K of shift tables the library has, for more speed or more memory: assemble all
; of it with -DPF_TABLES=2 or 0, or neither.
;   4  page 2n is byte >> n, page 2n+1 is byte << (8-n), what is left for the next strip
;   2  page n is byte rotated right n times, which has both parts: masks take them apart
;   0  none: code rotates the byte
IFNDEF PF_TABLES
    defc PF_TABLES = 4
ENDIF
    ASSERT PF_TABLES == 4 || PF_TABLES == 2 || PF_TABLES == 0
    defc TABLE_PAGES = PF_TABLES*4
; Pages of tables for the colors of the MSX2's screens, after the rest: what the largest one needs
    INCLUDE "pf_modes.inc"
IFDEF PF_SCREEN5
    defc COLOR_PAGES = 8
ELSE
IFDEF PF_SCREEN7
    defc COLOR_PAGES = 8
ELSE
IFDEF PF_SCREEN6
    defc COLOR_PAGES = 4
ELSE
IFDEF PF_SCREEN8
    defc COLOR_PAGES = 1
ELSE
    defc COLOR_PAGES = 0
ENDIF
ENDIF
ENDIF
ENDIF
