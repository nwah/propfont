/* The Atari's international characters, from the ROM of an XL or XE: make build/intl.xex
   In another font: make intldemo FONT=file.pf, which puts it in build/intl/font.s */
#include <atari.h>
#include <peekpoke.h>
#include "propfont.h"

#ifdef FONTFILE
extern const unsigned char font[];
#else
static unsigned char font[PF_INTL_CHARSET_SIZE];
#endif

/* a acute is \x80, as its own code, 0, ends a string. A string is split where the
   letter after an escape would be read as part of it. */
static const char *const lines[] = {
    "International characters",
    "",
    "Fran\x04" "ais:  O\x01 est le caf\x14 de la for\x17t?",
    "Espa\x16ol:  \x60" "Ma\x16" "ana ser\x80 otro a\x16o!",
    "Deutsch:  \x7Brger mit \x0Cl, \x10" "bung f\x0Ar K\x0Fnige",
    "Italiano:  Perch\x14 no? Cos\x07 \x15 la citt\x19",
    "Svenska:  \x1Angstr\x0Fm, sm\x18 b\x0B" "ckar",
    "",
    "\x80 \x01 \x02 \x03 \x04 \x05 \x06 \x07 \x08 \x09 \x0A \x0B \x0C \x0D",
    "\x0E \x0F \x10 \x11 \x12 \x13 \x14 \x15 \x16 \x17 \x18 \x19 \x1A \x60 \x7B"
};

int main(void) {
    unsigned char i;

    _graphics(8 + 16);
    POKE(709, 14);                      /* white on black */
    POKE(710, 0);
    pf_init((void *)PEEKW(88));
#ifndef FONTFILE
    pf_from_intl_charset(font, (void *)0xCC00);
#endif
    pf_set_font(font);
    for (i = 0; i < sizeof(lines) / sizeof(lines[0]); ++i)
        pf_draw(16, 20 + i * 14, lines[i]);
    for (;;) ;
}
