/* What the text styles do to a font: each one next to the plain text, and in the ROM's
   characters: make stylesdemo FONT=file.pf (up to 16 rows, ASCII; narrow ones
   fit best), which puts the font and its name in build/styles/font.s */
#include <atari.h>
#include <peekpoke.h>
#include "propfont.h"
#include "pf_style.h"

#define PLAIN_X   8
#define STYLED_X  112
#define ROM_X     216
#define TOP       22
#define SPACING   16

extern const unsigned char font[];
extern const char font_name[];

static unsigned char rom_font[PF_CHARSET_SIZE];

static const struct {
    unsigned char style;
    const char *name;
} rows[] = {
    { PF_BOLD, "Bold" },
    { PF_ITALIC, "Italic" },
    { PF_UNDERLINE, "Underline" },
    { PF_STRIKE, "Strike" },
    { PF_OUTLINE, "Outline" },
    { PF_DIM, "Dim" },
    { PF_BOLD + PF_ITALIC, "Bold italic" },
    { PF_BOLD + PF_OUTLINE, "Bold outline" },
    { PF_ITALIC + PF_UNDERLINE, "Italic link" }
};

/* Draw text in a style; return where the next text goes */
static int put(int x, int y, unsigned char style, const char *text) {
    pf_set_style(style);
    pf_draw_styled(x, y, text);
    return x + pf_styled_width(text);
}

int main(void) {
    unsigned char i, y;
    int x;

    _graphics(8 + 16);
    POKE(709, 14);                      /* white on black */
    POKE(710, 0);
    pf_from_charset(rom_font, (void *)0xE000);
    pf_init((void *)PEEKW(88));

    pf_set_font(font);
    pf_draw(PLAIN_X, 2, font_name);
    pf_draw(STYLED_X, 2, "With the style");
    for (i = 0, y = TOP; i < sizeof rows / sizeof rows[0]; ++i, y += SPACING) {
        pf_draw(PLAIN_X, y, rows[i].name);
        put(STYLED_X, y, rows[i].style, rows[i].name);
    }
    x = put(PLAIN_X, y, PF_PLAIN, "Styles can ");
    x = put(x, y, PF_BOLD, "mix");
    x = put(x, y, PF_PLAIN, " in a line: ");
    x = put(x, y, PF_ITALIC, "emphasis,");
    x = put(x, y, PF_PLAIN, " or ");
    x = put(x, y, PF_UNDERLINE, "a link");
    put(x, y, PF_PLAIN, ".");

    pf_set_font(rom_font);              /* on the same baselines: font[3] is the ascent */
    pf_draw(ROM_X, 2 + font[3] - rom_font[3], "ROM font");
    for (i = 0, y = TOP + font[3] - rom_font[3]; i < sizeof rows / sizeof rows[0]; ++i, y += SPACING)
        put(ROM_X, y, rows[i].style, rows[i].name);
    for (;;) ;
}
