/* propfont: fast proportional text for 256x192 Z80 machines (z88dk and SDCC)
   For the MSX's SCREEN 2, the ZX Spectrum and the Coleco Adam: zcc +msx, +zx or
   +coleco -subtype=adam says which. With SDCC, use -D__MSX__ or -D__SPECTRUM__. */
#ifndef PROPFONT_H
#define PROPFONT_H

#define PF_VERSION        "0.4.0"
#define PF_VERSION_MAJOR  0
#define PF_VERSION_MINOR  4
#define PF_VERSION_PATCH  0

#if defined(__MSX__) || defined(__ADAM__)
#define PF_SCREEN  ((void *)0x0000)     /* the pattern table in VRAM, or in SCREEN 5 to 8 page 0 */
#elif defined(__SPECTRUM__)
#define PF_SCREEN  ((void *)0x4000)     /* or 0xC000, for a 128's second screen */
#else
#error "propfont: no support for this target (use zcc +msx, +zx or +coleco -subtype=adam, or sdcc -D__MSX__ or -D__SPECTRUM__)"
#endif
#define PF_SCREEN_WIDTH   256
#define PF_SCREEN_HEIGHT  192

#define PF_OR      0  /* set text pixels, keep the background */
#define PF_COPY    1  /* text and its background box (fastest) */
#define PF_INVERT  2  /* as PF_COPY, inverted */
#define PF_XOR     3  /* flip text pixels */
#define PF_ERASE   4  /* clear text pixels, keep the background */

/* Call first. Builds the shift tables, resets mode and clip (the whole screen). */
void pf_init(void *screen) __z88dk_fastcall;
/* Draw somewhere else from now on, for example another page. */
void pf_set_screen(void *screen) __z88dk_fastcall;
/* A .pfc font, made from a .pf by tools/pfcol.py */
void pf_set_font(const void *font) __z88dk_fastcall;
/* 1: all glyphs of the font have the same width, so measuring and wrapping can be faster. They take
   the space's, and count every character: use only those in the font. 0, as after pf_init: they
   can differ. Drawing is the same. */
void pf_set_fixed(unsigned char fixed) __z88dk_fastcall;
void pf_set_mode(unsigned char mode) __z88dk_fastcall;
/* Right and bottom are exclusive. The rectangle must lie on the screen. */
void pf_set_clip(unsigned int left, unsigned int top,
                 unsigned int right, unsigned int bottom) __smallc __z88dk_callee;
/* x, y: top left of the text; may be negative or off screen. */
void pf_draw(int x, int y, const char *text) __smallc __z88dk_callee;
unsigned int pf_text_width(const char *text) __z88dk_fastcall;

#ifdef __MSX__
/* Only with propfont-msx-all.lib: draw in SCREEN 2, 4, 5, 6, 7 or 8. pf_init sets 2, so call this
   after it. It clips to that whole screen and sets the BIOS's colors. In SCREEN 5 to 8 the screen
   for pf_init and pf_set_screen is a page, (void *)0 to 3, or to 1 in 7 and 8. */
void pf_set_graphics(unsigned char mode) __z88dk_fastcall;
/* The colors in SCREEN 5 to 8: 0-15, 0-3 in 6 or 0-255 in 8 */
void pf_set_colors(unsigned char text, unsigned char background) __smallc __z88dk_callee;
#endif

#define PF_CHARSET_SIZE (4 + 96 + 96 * 8)
/* Make a proportional font from 8x8 characters 32-127, for example the ROM's:
   0x3D00 on the Spectrum, *(unsigned char **)4 + 256 on the MSX. The Adam has
   none in reach: use z88dk's font_8x8_coleco_adam_system. */
void pf_from_charset(void *font, const void *charset) __smallc __z88dk_callee;

#ifdef __MSX__
#define PF_FULL_CHARSET_SIZE (4 + 255 + 255 * 8)
/* The same from a whole character set of 2K, for example the ROM's, *(unsigned char **)4:
   characters 1-255, whatever the machine has there: accents, Cyrillic, kana... */
void pf_from_full_charset(void *font, const void *charset) __smallc __z88dk_callee;
#endif

#endif
