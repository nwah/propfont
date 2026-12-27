/* propfont: fast proportional text for 1-bit-per-pixel screens (cc65)
   For the Atari's GRAPHICS 8 and the Apple II's hi-res: cl65 -t says which. */
#ifndef PROPFONT_H
#define PROPFONT_H

#define PF_VERSION        "0.1.0"
#define PF_VERSION_MAJOR  0
#define PF_VERSION_MINOR  1
#define PF_VERSION_PATCH  0

#if defined(__ATARI__)
#define PF_SCREEN_WIDTH   320
#elif defined(__APPLE2__)
#define PF_SCREEN_WIDTH   280
#else
#error "propfont: no support for this target (use -t atari or -t apple2)"
#endif
#define PF_SCREEN_HEIGHT  192

#define PF_OR      0  /* set text pixels, keep the background */
#define PF_COPY    1  /* text and its background box (fastest) */
#define PF_INVERT  2  /* as PF_COPY, inverted */
#define PF_XOR     3  /* flip text pixels */
#define PF_ERASE   4  /* clear text pixels, keep the background */

/* Call first. Builds the shift tables, resets mode and clip (the whole screen). */
void __fastcall__ pf_init(void *screen);
/* Draw somewhere else from now on, for example another page. */
void __fastcall__ pf_set_screen(void *screen);
/* Address of a line, 0-191 */
unsigned char* __fastcall__ pf_line(unsigned char y);
/* Atari: a .pf font. Apple II: a .pf7 font, made from a .pf by tools/pf7.py */
void __fastcall__ pf_set_font(const void *font);
void __fastcall__ pf_set_mode(unsigned char mode);
/* Right and bottom are exclusive. The rectangle must lie on the screen. */
void __fastcall__ pf_set_clip(unsigned left, unsigned char top,
                              unsigned right, unsigned char bottom);
/* x, y: top left of the text; may be negative or off screen. */
void __fastcall__ pf_draw(int x, int y, const char *text);
unsigned __fastcall__ pf_text_width(const char *text);

#ifdef __ATARI__
/* Bytes per line, at most 48. pf_init sets 40: call this after it. */
void __fastcall__ pf_set_stride(unsigned char bytes_per_line);
#define PF_CHARSET_SIZE (4 + 96 + 96 * 8)
/* Make a proportional font from a 1K Atari character set (ROM: 0xE000). */
void __fastcall__ pf_from_charset(void *font, const void *charset);
#define PF_INTL_CHARSET_SIZE (4 + 128 + 128 * 8)
/* The same from an international character set (XL/XE ROM: 0xCC00): characters 1-128.
   Its a acute is code 0, which ends a string: write it as 128 ("\x80"). */
void __fastcall__ pf_from_intl_charset(void *font, const void *charset);
#endif

#endif
