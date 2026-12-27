; Text in the MSX's own character sets, in a cartridge: make msxintldemo. It shows the
; international set, or with -DBRAZILIAN or -DRUSSIAN another, in the font from build.inc's
; FONTFILE, or else in the machine's ROM characters.
    INCLUDE "propfont.inc"
    INCLUDE "build.inc"
    PUBLIC PF_WORK
    defc PF_WORK = $C000

start:
    call demo_screen
    ld hl,PF_SCREEN
    call pf_init
IFNDEF FONTFILE
    ld hl,($0004)                   ; the BIOS's pointer to its characters
    ld de,font
    call pf_from_full_charset
ENDIF
    ld hl,font
    call pf_set_font
    ld hl,lines
    ld bc,8                         ; y
line:
    push bc
    push hl
    ld de,8
    call pf_draw
    pop hl
    pop bc
    ld a,c
    add a,15
    ld c,a
skip:                               ; to the next line; an empty one leaves a gap
    ld a,(hl)
    inc hl
    or a
    jr nz,skip
    ld a,(hl)
    cp $FF                          ; no line starts with it
    jr nz,line
stop:
    halt
    jr stop

    INCLUDE "demo.inc"
    defb 0                          ; ends demo.inc's title

lines:
IFDEF RUSSIAN
; Русские буквы
    defm $F2, $D5, $D3, $D3, $CB, $C9, $C5, " ", $C2, $D5, $CB, $D7, $D9, 0
    defb 0
; Съешь еще этих мягких французских
    defm $F3, $DF, $C5, $DB, $D8, " ", $C5, $DD, $C5, " ", $DC, $D4, $C9, $C8, " ", $CD, $D1, $C7, $CB, $C9, $C8, " ", $C6, $D2, $C1, $CE, $C3, $D5, $DA, $D3, $CB, $C9, $C8, 0
; булок, да выпей же чаю.
    defm $C2, $D5, $CC, $CF, $CB, ", ", $C4, $C1, " ", $D7, $D9, $D0, $C5, $CA, " ", $D6, $C5, " ", $DE, $C1, $C0, ".", 0
    defb 0
; АБВГДЕЖЗИЙКЛМНОПРСТ
    defm $E1, $E2, $F7, $E7, $E4, $E5, $F6, $FA, $E9, $EA, $EB, $EC, $ED, $EE, $EF, $F0, $F2, $F3, $F4, 0
; УФХЦЧШЩЫЬЭЮЯ
    defm $F5, $E6, $E8, $E3, $FE, $FB, $FD, $F9, $F8, $FC, $E0, $F1, 0
; абвгдежзийклмнопрст
    defm $C1, $C2, $D7, $C7, $C4, $C5, $D6, $DA, $C9, $CA, $CB, $CC, $CD, $CE, $CF, $D0, $D2, $D3, $D4, 0
; уфхцчшщъыьэюя
    defm $D5, $C6, $C8, $C3, $DE, $DB, $DD, $DF, $D9, $D8, $DC, $C0, $D1, 0
ELSE
IFDEF BRAZILIAN
; Caracteres brasileiros
    defm "Caracteres brasileiros", 0
    defb 0
; À noite, vovô Kowalsky vê o ímã
    defm $8F, " noite, vov", $93, " Kowalsky v", $88, " o ", $A1, "m", $B1, 0
; cair no pé do pinguim queixoso
    defm "cair no p", $82, " do pinguim queixoso", 0
; e vovó põe açúcar no chá de
    defm "e vov", $A2, " p", $B5, "e a", $87, $A3, "car no ch", $A0, " de", 0
; tâmaras do jabuti feliz. Não é?
    defm "t", $83, "maras do jabuti feliz. N", $B1, "o ", $82, "?", 0
    defb 0
; Á À Â Ã É Ê Í Ó Ô Õ Ú Ü Ç
    defm $84, " ", $8F, " ", $8C, " ", $B0, " ", $90, " ", $8D, " ", $89, " ", $8A, " ", $8E, " ", $B4, " ", $8B, " ", $9A, " ", $80, 0
; á à â ã é ê í ó ô õ ú ü ç
    defm $A0, " ", $85, " ", $83, " ", $B1, " ", $82, " ", $88, " ", $A1, " ", $A2, " ", $93, " ", $B5, " ", $A3, " ", $81, " ", $87, 0
ELSE
; International characters
    defm "International characters", 0
    defb 0
; Français: Où est le café de la forêt?
    defm "Fran", $87, "ais: O", $97, " est le caf", $82, " de la for", $88, "t?", 0
; Español: ¡Mañana será otro año! ¿Sí?
    defm "Espa", $A4, "ol: ", $AD, "Ma", $A4, "ana ser", $A0, " otro a", $A4, "o! ", $A8, "S", $A1, "?", 0
; Deutsch: Ärger mit Öl, Übung, Füße
    defm "Deutsch: ", $8E, "rger mit ", $99, "l, ", $9A, "bung, F", $81, $E1, "e", 0
; Italiano: Perché no? Così è la città
    defm "Italiano: Perch", $82, " no? Cos", $8D, " ", $8A, " la citt", $85, 0
; Português: Não, são três irmãs
    defm "Portugu", $88, "s: N", $B1, "o, s", $B1, "o tr", $88, "s irm", $B1, "s", 0
; Svenska: Ångström, smörgås
    defm "Svenska: ", $8F, "ngstr", $94, "m, sm", $94, "rg", $86, "s", 0
    defb 0
; Ç ü é â ä à å ç ê ë è ï î ì Ä Å É æ Æ ô ö ò
    defm $80, " ", $81, " ", $82, " ", $83, " ", $84, " ", $85, " ", $86, " ", $87, " ", $88, " ", $89, " ", $8A, " ", $8B, " ", $8C, " ", $8D, " ", $8E, " ", $8F, " ", $90, " ", $91, " ", $92, " ", $93, " ", $94, " ", $95, 0
; û ù ÿ Ö Ü á í ó ú ñ Ñ Ã ã Õ õ ß ª º ¿ ¡ « »
    defm $96, " ", $97, " ", $98, " ", $99, " ", $9A, " ", $A0, " ", $A1, " ", $A2, " ", $A3, " ", $A4, " ", $A5, " ", $B0, " ", $B1, " ", $B4, " ", $B5, " ", $E1, " ", $A6, " ", $A7, " ", $A8, " ", $AD, " ", $AE, " ", $AF, 0
; ¢ £ ¥ ƒ § ¶ ± ÷ ° µ π
    defm $9B, " ", $9C, " ", $9D, " ", $9F, " ", $BF, " ", $BE, " ", $F1, " ", $F6, " ", $F8, " ", $E6, " ", $E3, 0
ENDIF
ENDIF
    defb $FF

font:
IFDEF FONTFILE
    INCBIN "font.pfc"
ELSE
    defs PF_FULL_CHARSET_SIZE
ENDIF
