/* propfont: fast proportional text for 1-bit-per-pixel screens (cc65)
   For the Atari's GRAPHICS 8, the Apple II's hi-res and the C64's bitmap mode:
   cl65 -t says which. */
#ifndef PROPFONT_H
#define PROPFONT_H

#define PF_VERSION        "0.5.0"
#define PF_VERSION_MAJOR  0
#define PF_VERSION_MINOR  5
#define PF_VERSION_PATCH  0

#if defined(__ATARI__)
#define PF_SCREEN_WIDTH   320
#elif defined(__APPLE2__)
#define PF_SCREEN_WIDTH   280
#elif defined(__C64__)
#define PF_SCREEN_WIDTH   320
#define PF_SCREEN_HEIGHT  200
#else
#error "propfont: no support for this target (use -t atari, -t apple2 or -t c64)"
#endif
#ifndef PF_SCREEN_HEIGHT
#define PF_SCREEN_HEIGHT  192
#endif

#define PF_OR      0  /* set text pixels, keep the background */
#define PF_COPY    1  /* text and its background box (fastest) */
#define PF_INVERT  2  /* as PF_COPY, inverted */
#define PF_XOR     3  /* flip text pixels */
#define PF_ERASE   4  /* clear text pixels, keep the background */

/* Call first. Builds the shift tables, resets mode and clip (the whole screen). */
void __fastcall__ pf_init(void *screen);
/* Draw somewhere else from now on, for example another page. */
void __fastcall__ pf_set_screen(void *screen);
/* Address of a line, from 0. On the C64, the bytes of a line are 8 apart. */
unsigned char* __fastcall__ pf_line(unsigned char y);
/* Atari: a .pf font. C64: the same, in PETSCII order, made by tools/pfpet.py. Apple II: a .pf7 font, made from a .pf by tools/pf7.py */
void __fastcall__ pf_set_font(const void *font);
/* 1: all glyphs of the font have the same width, so measuring and wrapping can be faster. They take
   the space's, and count every character: use only those in the font. 0, as after pf_init: they
   can differ. Drawing is the same. */
void __fastcall__ pf_set_fixed(unsigned char fixed);
void __fastcall__ pf_set_mode(unsigned char mode);
/* Right and bottom are exclusive. The rectangle must lie on the screen. */
void __fastcall__ pf_set_clip(unsigned left, unsigned char top,
                              unsigned right, unsigned char bottom);
/* x, y: top left of the text; may be negative or off screen.
   On the C64 cc65 makes strings PETSCII, so use a font in that order: see tools/pfpet.py. */
void __fastcall__ pf_draw(int x, int y, const char *text);
unsigned __fastcall__ pf_text_width(const char *text);

#if defined(__ATARI__) || defined(__C64__)
#ifdef __C64__
#define PF_CHARSET_SIZE (4 + 187 + 187 * 8)
#else
#define PF_CHARSET_SIZE (4 + 96 + 96 * 8)
#endif
/* Make a proportional font from a character set in the machine's own order. Atari: 1K
   (ROM: 0xE000). C64: one with lowercase (ROM: 0xD800, read with interrupts off); the
   font is in PETSCII order. */
void __fastcall__ pf_from_charset(void *font, const void *charset);
#endif

#ifdef __ATARI__
/* Bytes per line, at most 48. pf_init sets 40: call this after it. */
void __fastcall__ pf_set_stride(unsigned char bytes_per_line);

/* Only with propfont-atari-all.lib: draw in GRAPHICS 6, 7, 8, 14 or 15. pf_init sets 8, so call
   this after it. It clips to that mode's whole screen. */
void __fastcall__ pf_set_graphics(unsigned char mode);
/* The colors in GRAPHICS 7 and 15, 0-3. pf_init sets 1 on 0. */
void __fastcall__ pf_set_colors(unsigned char text, unsigned char background);

#define PF_INTL_CHARSET_SIZE (4 + 128 + 128 * 8)
/* The same from an international character set (XL/XE ROM: 0xCC00): characters 1-128.
   Its a acute is code 0, which ends a string: write it as 128 ("\x80"). */
void __fastcall__ pf_from_intl_charset(void *font, const void *charset);
#endif

#endif
