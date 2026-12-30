/* Text in color, in GRAPHICS 15: 160x192 in four colors, with ordinary fonts and
   propfont-atari-all.lib. x and widths count pixels, and pf_set_colors takes the text's color
   and its background's. make colordemo builds build/color.xex */
#include <atari.h>
#include <peekpoke.h>
#include <string.h>
#include "propfont.h"
#include "pf_style.h"
#include "pf_wrap.h"

#define BYTES_PER_LINE 40
#define WIDTH          160              /* in GRAPHICS 15 */

/* The colors, as palette entries */
#define BLUE   0
#define ORANGE 1
#define GREEN  2
#define WHITE  3

extern const unsigned char title[], body[];

static void center(unsigned char y, const char *text) {
    pf_draw((WIDTH - pf_text_width(text)) / 2, y, text);
}

/* Fill lines with one color: a byte is 4 pixels of 2 bits each */
static void band(unsigned char top, unsigned char height, unsigned char color) {
    while (height--)
        memset(pf_line(top++), color * 0x55, BYTES_PER_LINE);
}

/* Draw in this color on the background; return where the text ends */
static int word(int x, unsigned char y, unsigned char color, unsigned char style,
                const char *text) {
    pf_set_colors(color, BLUE);
    pf_set_style(style);
    pf_draw_styled(x, y, text);
    return x + pf_styled_width(text);
}

int main(void) {
    static const char same[] = "The same line in three colors.";
    unsigned char color;
    int x;

    _graphics(15 + 16);
    POKE(712, 0x90);                    /* color 0, the background: dark blue */
    POKE(708, 0x28);                    /* color 1: orange */
    POKE(709, 0xCA);                    /* color 2: green */
    POKE(710, 0x0E);                    /* color 3: white */
    pf_init((void *)PEEKW(88));
    pf_set_graphics(15);

    pf_set_font(title);
    pf_set_colors(WHITE, BLUE);
    center(4, "Proportional color");

    pf_set_font(body);
    for (color = ORANGE; color <= WHITE; color++) {
        pf_set_colors(color, BLUE);
        center(12 + color * 11, same);
    }

    /* text on a colored background */
    pf_set_colors(BLUE, ORANGE);
    pf_draw(10, 60, " on orange ");
    pf_set_colors(BLUE, GREEN);
    pf_draw(61, 60, " on green ");
    pf_set_colors(BLUE, WHITE);
    pf_draw(108, 60, " on white ");

    x = word(17, 75, ORANGE, PF_BOLD, "Bold, ");
    x = word(x, 75, GREEN, PF_UNDERLINE, "underlined");
    word(x, 75, WHITE, PF_BOLD + PF_UNDERLINE, " and both");

    /* wrapped text on a panel */
    band(90, 45, WHITE);
    pf_set_colors(BLUE, WHITE);
    pf_draw_box(6, 93, 148, 40, 10,
                "It was the best of times, it was the worst of times, it was the age of "
                "wisdom, it was the age of foolishness, it was the epoch of belief...");

    /* PF_OR draws only the text's pixels, in any color over any other */
    band(141, 30, ORANGE);
    pf_set_mode(PF_OR);
    pf_set_colors(WHITE, BLUE);
    center(146, "White text over a band,");
    pf_set_colors(BLUE, BLUE);
    center(156, "and blue, with nothing erased");

    pf_set_mode(PF_INVERT);             /* the colors the other way around */
    pf_set_colors(GREEN, BLUE);
    center(178, " An inverted line ");
    for (;;) ;
}
