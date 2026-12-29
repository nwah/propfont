/* propfont's text styles (z88dk and SDCC): an optional module, which the linker leaves out of
   programs that don't use it. */
#ifndef PF_STYLE_H
#define PF_STYLE_H

#define PF_PLAIN      0
#define PF_BOLD       1  /* each glyph over itself 1 pixel to the right, and 1 wider */
#define PF_ITALIC     2  /* 1 pixel to the right for every 3 rows from the bottom */
#define PF_UNDERLINE  4  /* dotted, in the font's last row */
#define PF_STRIKE     8  /* a line through the middle row */
#define PF_OUTLINE    16 /* only the edge around each glyph, and 1 wider */
#define PF_DIM        32 /* every other pixel, as a checkerboard */

/* The styles for pf_draw_styled, added together: PF_BOLD + PF_ITALIC. pf_draw ignores them. */
void pf_set_style(unsigned char style) __z88dk_fastcall;
/* As pf_draw, in that style, the current font, mode and clip rectangle. */
void pf_draw_styled(int x, int y, const char *text) __smallc __z88dk_callee;
/* As pf_text_width, in that style. It includes the pixels that italics lean to the right,
   and an outline's left edge. */
unsigned int pf_styled_width(const char *text) __z88dk_fastcall;

#endif
