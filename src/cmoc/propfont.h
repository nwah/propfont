/* propfont: fast proportional text for the CoCo's PMODE 4, 256x192, and with PF_COCO3 defined as
   80 or 160 the CoCo 3's modes with that many bytes a line (cmoc) */
#ifndef PROPFONT_H
#define PROPFONT_H

#define PF_VERSION        "0.3.2"
#define PF_VERSION_MAJOR  0
#define PF_VERSION_MINOR  3
#define PF_VERSION_PATCH  2

#ifdef PF_COCO3
#define PF_SCREEN_WIDTH   (PF_COCO3 * 8)  /* in bits: pixels in 640x192 with 2 colors */
#else
#define PF_SCREEN_WIDTH   256
#endif
#define PF_SCREEN_HEIGHT  192  /* the CoCo 3 can have 200 or 225: use pf_set_clip */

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
void pf_set_mode(unsigned char mode);
/* Right and bottom are exclusive. The rectangle must lie on the screen. */
void pf_set_clip(unsigned left, unsigned char top, unsigned right, unsigned char bottom);
/* x, y: top left of the text; may be negative or off screen. */
void pf_draw(int x, int y, const char *text);
unsigned pf_text_width(const char *text);

#endif
