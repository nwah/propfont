/* The machine's own characters as a font. Include it in one .c file only:
     #include "pf_system.h"
     pf_system_init(PF_SYSTEM_PROPORTIONAL);
     pf_set_font(pf_system_font);
   or with one of the others:
     PF_SYSTEM_FIXED         as on the machine's text screen, all of one width
     PF_SYSTEM_PROPORTIONAL  the same pixels, without the blank columns around them
     PF_SYSTEM_SANS          proportional, with no serifs on i and l, and a shorter j
   On the Atari and C64 it is made from the ROM, so the program only has a buffer for it. Call it again to
   change to another.
   The Apple II's can't be read, so there the font is in the program, and changed in place: call it once.
   It is the II and II+'s, which has no lowercase and is the same in PF_SYSTEM_SANS, or with -t apple2enh
   the enhanced IIe's. For the IIe's with -t apple2 too, define PF_SYSTEM_APPLE2E before the #include: it
   works on every Apple II.
   For a cartridge, this before the #include puts the finished font in the program as constants, and it takes
   no RAM. Then pf_system_init does nothing, and the font is the one named here, whatever the call says:
     #define PF_SYSTEM_ROM PF_SYSTEM_SANS */
#ifndef PF_SYSTEM_H
#define PF_SYSTEM_H

#include <string.h>
#include "propfont.h"

/* The options as numbers, for PF_SYSTEM_ROM. 1 is what -DPF_SYSTEM_ROM without one makes it. */
#define PF_SYSTEM_FIXED 2
#define PF_SYSTEM_PROPORTIONAL 3
#define PF_SYSTEM_SANS 4

#ifdef PF_SYSTEM_ROM
#if PF_SYSTEM_ROM != PF_SYSTEM_FIXED && PF_SYSTEM_ROM != PF_SYSTEM_PROPORTIONAL && PF_SYSTEM_ROM != PF_SYSTEM_SANS
#error PF_SYSTEM_ROM has to be PF_SYSTEM_FIXED, PF_SYSTEM_PROPORTIONAL or PF_SYSTEM_SANS
#endif
#if defined(__ATARI__)
#include "pf_system_atari_rom.h"
#elif defined(__C64__)
#include "pf_system_c64_rom.h"
#elif defined(__APPLE2ENH__) || defined(PF_SYSTEM_APPLE2E)
#include "pf_system_apple2e_rom.h"
#else
#include "pf_system_apple2_rom.h"
#endif
#define pf_system_init(style) ((void)0)

#else
/* Write the option's name in the call, not a variable: each has its own code, and the program only
   gets what it uses. */
#define pf_system_init(style) PF_SYSTEM_INIT_##style

/* cc65 leaves out the ones that aren't used, and says so at the end of the file */
#pragma warn (unused-func, off)

#if defined(__ATARI__) || defined(__C64__)
/* Made from the ROM */
static unsigned char pf_system_font[PF_CHARSET_SIZE];

#ifdef __ATARI__
#define PF_SYSTEM_CHARSET ((const unsigned char *)0xE000)
#define PF_SYSTEM_FIRST 32
#define PF_SYSTEM_GLYPHS 96

static void pf_system_fixed(void)
{
    static const unsigned char *from;
    static unsigned char *to;
    static unsigned char row, glyph;

    to = pf_system_font + 4 + PF_SYSTEM_GLYPHS;
    for (row = 0; row != 8; ++row) {
        from = PF_SYSTEM_CHARSET + row;
        for (glyph = 0; glyph != PF_SYSTEM_GLYPHS; ++glyph) {
            if (glyph == 64)
                from += 32 * 8;             /* past the graphics, to the lowercase */
            *to = *from;
            ++to;
            from += 8;
        }
    }
    memset(pf_system_font + 4, 8, PF_SYSTEM_GLYPHS);
    memcpy(pf_system_font, "\x08\x20\x60\x07", 4);
}
#else
#define PF_SYSTEM_CHARSET ((const unsigned char *)0xD800)
#define PF_SYSTEM_FIRST 0xA4
#define PF_SYSTEM_GLYPHS 187

static void pf_system_fixed(void)
{
    static unsigned char cell[8];
    static const unsigned char *from;
    static unsigned char *to;
    static unsigned char row, glyph, code;

    for (glyph = 0; glyph != PF_SYSTEM_GLYPHS; ++glyph) {
        code = glyph + PF_SYSTEM_FIRST;     /* PETSCII, to a screen code */
        pf_system_font[4 + glyph] = code < 0x20 ? 0 : 8;
        if (code == 0xFF)
            code = 0x5E;
        else if (code >= 0xC0)
            code &= 0x7F;
        else if (code >= 0xA4)
            code ^= 0xC0;
        else if (code >= 0x40)
            code &= 0x1F;
        from = PF_SYSTEM_CHARSET + code * 8;
        /* The ROM takes the place of the I/O, which interrupts need */
        __asm__("php");
        __asm__("sei");
        __asm__("lda $01");
        __asm__("pha");
        __asm__("and #$FB");
        __asm__("sta $01");
        for (row = 0; row != 8; ++row)
            cell[row] = from[row];
        __asm__("pla");
        __asm__("sta $01");
        __asm__("plp");
        to = pf_system_font + 4 + PF_SYSTEM_GLYPHS + glyph;
        for (row = 0; row != 8; ++row) {
            *to = pf_system_font[4 + glyph] ? cell[row] : 0;
            to += PF_SYSTEM_GLYPHS;
        }
    }
    memcpy(pf_system_font, "\x08\xA4\xBB\x07", 4);
}
#endif

#define PF_SYSTEM_LETTERS \
    3, 5, 3, \
    0, 0, 0, \
    192, 48, 192, \
    0, 0, 192, \
    192, 48, 192, \
    192, 48, 192, \
    192, 48, 192, \
    192, 48, 192, \
    0, 224, 0
#define PF_SYSTEM_INIT_PF_SYSTEM_FIXED pf_system_fixed()
#define PF_SYSTEM_INIT_PF_SYSTEM_PROPORTIONAL pf_from_charset(pf_system_font, PF_SYSTEM_CHARSET)

#else
/* In the program, with fixed width. The leftmost pixel is in bit 0. */
#define PF_SYSTEM_FIRST 32
#define PF_SYSTEM_GLYPHS 96
#if defined(__APPLE2ENH__) || defined(PF_SYSTEM_APPLE2E)
#include "pf_system_apple2e.h"
#define PF_SYSTEM_LETTERS \
    2, 4, 2, \
    1, 4, 1, \
    0, 0, 1, \
    1, 6, 1, \
    1, 4, 1, \
    1, 4, 1, \
    1, 4, 1, \
    1, 4, 1, \
    0, 3, 0
#else
#include "pf_system_apple2.h"
#endif

static void pf_system_trim(void)
{
    static unsigned char *at;
    static unsigned char glyph, row, used, shift, width;

    for (glyph = 0; glyph != PF_SYSTEM_GLYPHS; ++glyph) {
        used = 0;
        at = pf_system_font + 4 + PF_SYSTEM_GLYPHS + glyph;
        for (row = 0; row != 8; ++row) {
            used |= *at;
            at += PF_SYSTEM_GLYPHS;
        }
        shift = 0;
        width = glyph ? 0 : 4;              /* the space, or a character there isn't */
        if (used) {
            for (; !(used & 1); used >>= 1)
                ++shift;
            for (width = 1; used; used >>= 1)
                ++width;
            if (width == 8)
                width = 7;                  /* no room for a gap */
        }
        pf_system_font[4 + glyph] = width;
        at = pf_system_font + 4 + PF_SYSTEM_GLYPHS + glyph;
        for (row = 0; row != 8; ++row) {
            *at >>= shift;
            at += PF_SYSTEM_GLYPHS;
        }
    }
}

#define PF_SYSTEM_INIT_PF_SYSTEM_FIXED ((void)0)
#define PF_SYSTEM_INIT_PF_SYSTEM_PROPORTIONAL pf_system_trim()
#endif

#ifdef PF_SYSTEM_LETTERS
static void pf_system_patch(void)
{
    /* The widths of i, j and l, then their rows */
    static const unsigned char letters[] = { PF_SYSTEM_LETTERS };
    static unsigned char *to;
    static unsigned char n;

    to = pf_system_font + 4 + (unsigned char)('i' - PF_SYSTEM_FIRST);
    n = 0;
    do {
        to[0] = letters[n];
        ++n;
        to[1] = letters[n];
        ++n;
        to[3] = letters[n];
        ++n;
        to += PF_SYSTEM_GLYPHS;
    } while (n != sizeof letters);
}
#define PF_SYSTEM_INIT_PF_SYSTEM_SANS (PF_SYSTEM_INIT_PF_SYSTEM_PROPORTIONAL, pf_system_patch())
#else
#define PF_SYSTEM_INIT_PF_SYSTEM_SANS PF_SYSTEM_INIT_PF_SYSTEM_PROPORTIONAL
#endif

#endif /* PF_SYSTEM_ROM */

#endif
