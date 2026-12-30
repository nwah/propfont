; Which of the MSX's screens the library draws in, chosen at run time by pf_set_graphics: assemble all
; of it with -DPF_ALL, or with some of -DPF_SCREEN2 (and 4), PF_SCREEN5, 6, 7 and 8. With none of
; them it only has SCREEN 2 and 4, and is smaller and faster there.
IFNDEF PF_MODES_INC
    DEFINE PF_MODES_INC
IFDEF PF_ALL
    DEFINE PF_SCREEN2
    DEFINE PF_SCREEN5
    DEFINE PF_SCREEN6
    DEFINE PF_SCREEN7
    DEFINE PF_SCREEN8
ENDIF
IFDEF PF_SCREEN2
    DEFINE PF_MULTI
ENDIF
IFDEF PF_SCREEN5
    DEFINE PF_MULTI
ENDIF
IFDEF PF_SCREEN6
    DEFINE PF_MULTI
ENDIF
IFDEF PF_SCREEN7
    DEFINE PF_MULTI
ENDIF
IFDEF PF_SCREEN8
    DEFINE PF_MULTI
ENDIF
ENDIF
