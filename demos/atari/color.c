/* Text in color, in GRAPHICS 15: 160x192 in four colors. A pixel is 2 bits, so the fonts are
   stretched to match by tools/pfstretch.py, one for each color, and x and widths count bits:
   320 to a line. make colordemo builds build/color.xex */
#include <atari.h>
#include <peekpoke.h>
#include <string.h>
#include "propfont.h"
#include "pf_wrap.h"

#define BYTES_PER_LINE 40

extern const unsigned char title[], orange[], green[], white[];
#define PIXEL 2

/* Draw in the middle of the line, at a whole pixel */
static void center(unsigned char y, const char *text) {
    pf_draw((160 - pf_text_width(text) / 2) & -PIXEL, y, text);
}

/* Fill lines with a byte, that is, with one color */
static void band(unsigned char top, unsigned char height, unsigned char color) {
    while (height--)
        memset(pf_line(top++), color, BYTES_PER_LINE);
}

int main(void) {
    _graphics(15 + 16);
    POKE(712, 0x90);                    /* color 0, the background: dark blue */
    POKE(708, 0x28);                    /* color 1: orange */
    POKE(709, 0xCA);                    /* color 2: green */
    POKE(710, 0x0E);                    /* color 3: white */
    pf_init((void *)PEEKW(88));

    pf_set_font(title);
    center(5, "Proportional color");
    pf_set_font(orange);
    center(25, "The same line in color 1.");
    pf_set_font(green);
    center(36, "The same line in color 2.");
    pf_set_font(white);
    center(47, "The same line in color 3.");

    pf_set_font(green);
    pf_draw_box(8, 65, 304, 50, 10,
                "It was the best of times, it was the worst of times, it was the age of "
                "wisdom, it was the age of foolishness, it was the epoch of belief, it was "
                "the epoch of incredulity...");

    band(122, 34, 0x55);                /* color 1 all over */
    pf_set_mode(PF_OR);
    pf_set_font(white);                 /* all bits of color 3 cover any color */
    center(127, "White text over a band");
    /* another color over a color: clear its pixels with color 3, then set them */
    pf_set_mode(PF_ERASE);
    center(142, "and dark blue text too");

    pf_set_mode(PF_INVERT);             /* color 0 on color 3 */
    center(170, " An inverted line ");
    for (;;) ;
}
