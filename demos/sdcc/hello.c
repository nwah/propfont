/* The smallest propfont program for SDCC: an MSX cartridge, with a font made from the ROM's
   characters. make sdccdemo builds it, as build/hello-sdcc.rom. */
#include "propfont.h"

static unsigned char font[PF_CHARSET_SIZE];

static void screen2(void) __naked {
    __asm__("jp 0x0072");               /* the BIOS's INIGRP; it keeps no registers */
}

void main(void) {
    screen2();
    pf_from_charset(font, *(unsigned char **)4 + 256);
    pf_init(PF_SCREEN);
    pf_set_font(font);
    pf_draw(128 - pf_text_width("Hello from SDCC!") / 2, 92, "Hello from SDCC!");
    for (;;) ;
}
