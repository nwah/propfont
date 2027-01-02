/* The machine's own characters as a font. Include it in one .c file only:
     #include "pf_system.h"
     pf_system_init(PF_SYSTEM_PROPORTIONAL);
     pf_set_font(pf_system_font);
   or with one of the others:
     PF_SYSTEM_FIXED         as on the machine's text screen, all of one width
     PF_SYSTEM_PROPORTIONAL  the same pixels, without the blank columns around them
     PF_SYSTEM_SANS          proportional, with no serifs on i and l, and a shorter j
   On the MSX and Spectrum it is made from the ROM, so the program only has a buffer for it. Call it again to
   change to another. The ROM has to be switched in: under MSX-DOS it isn't. The Spectrum's l has no serif,
   and stays the same.
   The Adam's can't be read, so there the font is in the program, and changed in place: call it once.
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
#if defined(__MSX__)
#include "pf_system_msx_rom.h"
#elif defined(__SPECTRUM__)
#include "pf_system_zx_rom.h"
#else
#include "pf_system_adam_rom.h"
#endif
#define pf_system_init(style) ((void)0)

#else
/* Write the option's name in the call, not a variable: each has its own code, and the program only
   gets what it uses. */
#define pf_system_init(style) PF_SYSTEM_INIT_##style

#define PF_SYSTEM_ROWS 8
/* The rows of i and j, which are next to each other, and of l */
#define PF_SYSTEM_GLYPH(c) (pf_system_font + 4 + 96 + ((c) - 32) * PF_SYSTEM_ROWS)
#define PF_SYSTEM_WIDTH(c) pf_system_font[4 + (c) - 32]

#if defined(__MSX__) || defined(__SPECTRUM__)
#ifdef __MSX__
#define PF_SYSTEM_CHARSET (*(unsigned char **)4 + 256)
#else
#define PF_SYSTEM_CHARSET ((unsigned char *)0x3D00)
#endif
static unsigned char pf_system_font[PF_CHARSET_SIZE];
#define PF_SYSTEM_INIT_PF_SYSTEM_FIXED \
    (memcpy(pf_system_font, "\010\040\140\007", 4), memset(pf_system_font + 4, 8, 96), \
     memcpy(pf_system_font + 100, PF_SYSTEM_CHARSET, 768))
#else
/* With fixed width. Its glyphs are in the order of a character set, so it can be made from itself. */
#include "pf_system_adam.h"
#define PF_SYSTEM_CHARSET (pf_system_font + 100)
#define PF_SYSTEM_INIT_PF_SYSTEM_FIXED ((void)0)
#endif

#define PF_SYSTEM_INIT_PF_SYSTEM_PROPORTIONAL pf_from_charset(pf_system_font, PF_SYSTEM_CHARSET)

#if defined(__SPECTRUM__)
#define PF_SYSTEM_INIT_PF_SYSTEM_SANS \
    (PF_SYSTEM_INIT_PF_SYSTEM_PROPORTIONAL, \
     PF_SYSTEM_WIDTH('i') = 2, PF_SYSTEM_WIDTH('j') = 4, \
     memcpy(PF_SYSTEM_GLYPH('i'), \
         "\000\200\000\200\200\200\200\000" "\000\040\000\040\040\040\040\300", 16))
#else
#ifdef __MSX__
#define PF_SYSTEM_J "\040\000\140\040\040\040\040\300"
#else
#define PF_SYSTEM_J "\040\000\040\040\040\040\040\300"
#endif
#define PF_SYSTEM_INIT_PF_SYSTEM_SANS \
    (PF_SYSTEM_INIT_PF_SYSTEM_PROPORTIONAL, \
     PF_SYSTEM_WIDTH('i') = PF_SYSTEM_WIDTH('l') = 2, PF_SYSTEM_WIDTH('j') = 4, \
     memcpy(PF_SYSTEM_GLYPH('i'), "\200\000\200\200\200\200\200\000" PF_SYSTEM_J, 16), \
     memcpy(PF_SYSTEM_GLYPH('l'), "\200\200\200\200\200\200\200\000", 8))
#endif

#endif /* PF_SYSTEM_ROM */

#endif
