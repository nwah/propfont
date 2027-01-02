/* The machine's own characters as a font. Include it in one .c file only:
     #include "pf_system.h"
     pf_system_init(PF_SYSTEM_PROPORTIONAL);
     pf_set_font(pf_system_font);
   or with one of the others:
     PF_SYSTEM_FIXED         as on the machine's text screen, all of one width
     PF_SYSTEM_PROPORTIONAL  the same pixels, without the blank columns around them
     PF_SYSTEM_SANS          proportional, with no serifs on i and l, and a shorter j
   The font is in the program, as the video chip's can't be read, and changed in place: call it once.
   It is the CoCo 1 and 2's, which has no lowercase and is the same in PF_SYSTEM_SANS. For another, which works
   on every CoCo too, define one of these before the #include:
     PF_SYSTEM_COCO2B        the later CoCo 2's, with lowercase, 9 rows
     PF_SYSTEM_COCO3         the CoCo 3's, with lowercase
   For a cartridge, this before the #include puts the finished font in the program as constants, and it takes
   no RAM. Then pf_system_init does nothing, and the font is the one named here, whatever the call says:
     #define PF_SYSTEM_ROM PF_SYSTEM_SANS */
#ifndef PF_SYSTEM_H
#define PF_SYSTEM_H

#include <cmoc.h>
#include "propfont.h"

/* The options as numbers, for PF_SYSTEM_ROM. 1 is what -DPF_SYSTEM_ROM without one makes it. */
#define PF_SYSTEM_FIXED 2
#define PF_SYSTEM_PROPORTIONAL 3
#define PF_SYSTEM_SANS 4

#ifdef PF_SYSTEM_ROM
#if PF_SYSTEM_ROM != PF_SYSTEM_FIXED && PF_SYSTEM_ROM != PF_SYSTEM_PROPORTIONAL && PF_SYSTEM_ROM != PF_SYSTEM_SANS
#error PF_SYSTEM_ROM has to be PF_SYSTEM_FIXED, PF_SYSTEM_PROPORTIONAL or PF_SYSTEM_SANS
#endif
#if defined(PF_SYSTEM_COCO3)
#include "pf_system_coco3_rom.h"
#elif defined(PF_SYSTEM_COCO2B)
#include "pf_system_coco2b_rom.h"
#else
#include "pf_system_coco_rom.h"
#endif
#define pf_system_init(style) ((void)0)

#else
/* Write the option's name in the call, not a variable: each has its own code, and the program only
   gets what it uses. */
#define pf_system_init(style) PF_SYSTEM_INIT_##style

#if defined(PF_SYSTEM_COCO3)
#include "pf_system_coco3.h"
#define PF_SYSTEM_ROWS 8
#define PF_SYSTEM_I "\x00\x80\x00\x80\x80\x80\x80\x00"
#define PF_SYSTEM_J "\x00\x10\x00\x10\x10\x10\x10\xE0"
#define PF_SYSTEM_L "\x80\x80\x80\x80\x80\x80\x80\x00"
#elif defined(PF_SYSTEM_COCO2B)
#include "pf_system_coco2b.h"
#define PF_SYSTEM_ROWS 9
#define PF_SYSTEM_I "\x80\x00\x80\x80\x80\x80\x80\x00\x00"
#define PF_SYSTEM_J "\x10\x00\x10\x10\x10\x10\x10\xE0\x00"
#define PF_SYSTEM_L "\x80\x80\x80\x80\x80\x80\x80\x00\x00"
#else
#include "pf_system_coco.h"
#define PF_SYSTEM_ROWS 8
#endif

/* The rows of i and j, which are next to each other, and of l */
#define PF_SYSTEM_GLYPH(c) (pf_system_font + 4 + 96 + ((unsigned int)(c) - 32) * PF_SYSTEM_ROWS)
#define PF_SYSTEM_WIDTH(c) pf_system_font[4 + (c) - 32]

static void pf_system_trim(void)
{
    unsigned char *at = pf_system_font + 4 + 96;
    unsigned char glyph, row, used, shift, width;

    for (glyph = 0; glyph != 96; ++glyph) {
        used = 0;
        for (row = 0; row != PF_SYSTEM_ROWS; ++row)
            used |= at[row];
        shift = 0;
        width = glyph ? 0 : 4;              /* the space, or a character there isn't */
        if (used) {
            for (; !(used & 0x80); used <<= 1)
                ++shift;
            for (width = 1; used; used <<= 1)
                ++width;
            if (width == 9)
                width = 8;                  /* no room for a gap */
        }
        pf_system_font[4 + glyph] = width;
        for (row = 0; row != PF_SYSTEM_ROWS; ++row)
            at[row] = at[row] << shift;
        at += PF_SYSTEM_ROWS;
    }
}

#define PF_SYSTEM_INIT_PF_SYSTEM_FIXED ((void)0)
#define PF_SYSTEM_INIT_PF_SYSTEM_PROPORTIONAL pf_system_trim()
#ifdef PF_SYSTEM_I
#define PF_SYSTEM_INIT_PF_SYSTEM_SANS \
    (pf_system_trim(), \
     PF_SYSTEM_WIDTH('i') = PF_SYSTEM_WIDTH('l') = 2, PF_SYSTEM_WIDTH('j') = 5, \
     memcpy(PF_SYSTEM_GLYPH('i'), PF_SYSTEM_I PF_SYSTEM_J, 2 * PF_SYSTEM_ROWS), \
     memcpy(PF_SYSTEM_GLYPH('l'), PF_SYSTEM_L, PF_SYSTEM_ROWS))
#else
#define PF_SYSTEM_INIT_PF_SYSTEM_SANS pf_system_trim()
#endif

#endif /* PF_SYSTEM_ROM */

#endif
