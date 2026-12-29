/* propfont's word wrap (z88dk and SDCC): an optional module, which the linker leaves out of programs
   that don't use it. */
#ifndef PF_WRAP_H
#define PF_WRAP_H

/* Copy the next line of text, as much as fits in width pixels in the current font, to line,
   a buffer of size bytes (2-255). Returns where the rest of the text starts, or 0 when there
   was nothing left. Draw line, and go on with the rest:
       while (text = pf_wrap(line, sizeof line, text, 300)) { pf_draw(10, y, line); y += 12; }
   Lines break at spaces and '\n'. Words that don't fit on a line of their own are split. */
const char *pf_wrap(char *line, unsigned int size, const char *text,
                          unsigned int width) __smallc __z88dk_callee;

/* The same for the style that pf_set_style set: draw line with pf_draw_styled. */
const char *pf_wrap_styled(char *line, unsigned int size, const char *text,
                          unsigned int width) __smallc __z88dk_callee;

/* Wrap text and draw it in a box: as many lines as fit in height, each spacing pixels below
   the last (0: the font's height). Returns the rest of the text, for the next page, or 0 when
   all of it is drawn. Its lines have up to 127 characters. */
const char *pf_draw_box(int x, int y, unsigned int width, unsigned int height,
                          unsigned int spacing, const char *text) __smallc __z88dk_callee;

/* The same in the style that pf_set_style set */
const char *pf_draw_box_styled(int x, int y, unsigned int width, unsigned int height,
                          unsigned int spacing, const char *text) __smallc __z88dk_callee;

/* The number of lines that the last box took */
extern unsigned char pf_lines;

#endif
