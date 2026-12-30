* Which modes the library draws in: assemble all of it with -DPF_ALL, or with some of
*   -DPF_PMODE4     PMODE 4, 256x192
*   -DPF_HSCREEN1   HSCREEN 1, 320x192, 4 colors
*   -DPF_HSCREEN2   HSCREEN 2, 320x192, 16 colors
*   -DPF_HSCREEN3   HSCREEN 3, 640x192, 2 colors
*   -DPF_HSCREEN4   HSCREEN 4, 640x192, 4 colors
* With none of them it only has PMODE 4, and is smaller.
        IFDEF PF_ALL
PF_PMODE4 equ   1
PF_HSCREEN1 equ 1
PF_HSCREEN2 equ 1
PF_HSCREEN3 equ 1
PF_HSCREEN4 equ 1
        ENDC
CPAGES  set     0               ; pages of color tables
        IFDEF PF_HSCREEN4
PF_MULTI set    1
COLOR   set     1
COLOR160 set    1
CPAGES  set     8
PF_START set     4               ; what pf_init sets: the last of these that is there
        ENDC
        IFDEF PF_HSCREEN3
PF_MULTI set    1
MONO    set     1
LINES80 set     1
PF_START set     3
        ENDC
        IFDEF PF_HSCREEN2
PF_MULTI set    1
COLOR   set     1
COLOR160 set    1
CPAGES  set     8
PF_START set     2
        ENDC
        IFDEF PF_HSCREEN1
PF_MULTI set    1
COLOR   set     1
COLOR80 set     1
CPAGES  set     8
PF_START set     1
        ENDC
        IFDEF PF_PMODE4
PF_MULTI set    1
MONO    set     1
LINES32 set     1
PF_START set     0
        ENDC
        IFNDEF PF_MULTI
MONO    set     1
LINES32 set     1
        ENDC
