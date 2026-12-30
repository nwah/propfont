/* propfont: fast proportional text for the CoCo's PMODE 4, 256x192, and with the library
   propfont-coco-all the CoCo 3's modes (cmoc) */
#ifndef PROPFONT_H
#define PROPFONT_H

#define PF_VERSION        "0.4.1"
#define PF_VERSION_MAJOR  0
#define PF_VERSION_MINOR  4
#define PF_VERSION_PATCH  1

#define PF_SCREEN_WIDTH   256
#define PF_SCREEN_HEIGHT  192

#define PF_OR      0  /* set text pixels, keep the background */
#define PF_COPY    1  /* text and its background box (fastest) */
#define PF_INVERT  2  /* as PF_COPY, inverted */
#define PF_XOR     3  /* flip text pixels */
#define PF_ERASE   4  /* clear text pixels, keep the background */

/* Call first, with the address given to pmode(4, ...). Builds the shift tables, resets
   mode and clip (the whole screen). */
void pf_init(void *screen);
/* Draw somewhere else from now on, for example another page. */
void pf_set_screen(void *screen);
/* Address of a line */
unsigned char *pf_line(unsigned char y);
/* A .pfc font, made from a .pf by tools/pfcol.py */
void pf_set_font(const void *font);
/* 1: all glyphs of the font have the same width, so measuring and wrapping can be faster. They take
   the space's, and count every character: use only those in the font. 0, as after pf_init: they
   can differ. Drawing is the same. */
void pf_set_fixed(unsigned char fixed);
void pf_set_mode(unsigned char mode);
/* Right and bottom are exclusive. The rectangle must lie on the screen. */
void pf_set_clip(unsigned left, unsigned char top, unsigned right, unsigned char bottom);
/* x, y: top left of the text; may be negative or off screen. */
void pf_draw(int x, int y, const char *text);
unsigned pf_text_width(const char *text);

/* Only with -lpropfont-coco-all: draw in PMODE 4 (0) or in HSCREEN 1 to 4 (1-4). pf_init sets 0,
   so call this after it. It clips to that whole screen and sets color 1 on 0. */
void pf_set_graphics(unsigned char mode);
/* The colors in HSCREEN 1, 2 and 4: 0-3, or 0-15 in 2 */
void pf_set_colors(unsigned char text, unsigned char background);

#endif
