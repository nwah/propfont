/* Wrapped text, with the ROM's characters: a heading, an indented paragraph in lines centered
   one by one, and a longer text that goes on from one box to the next:
   cl65 -t atari -I src/cc65 -Wl -D,__RESERVED_MEMORY__=0x2000 wrap.c propfont-atari.lib */
#include <atari.h>
#include <peekpoke.h>
#include "propfont.h"
#include "pf_style.h"
#include "pf_wrap.h"

#define SPACING  10

static unsigned char font[PF_CHARSET_SIZE];
static char line[64];

static const char quote[] =
    "It was the best of times, it was the worst of times, it was the age of wisdom, "
    "it was the age of foolishness";
static const char story[] =
    "Call me Ishmael. Some years ago - never mind how long precisely - having little or no "
    "money in my purse, and nothing particular to interest me on shore, I thought I would "
    "sail about a little and see the watery part of the world.\n\n"
    "It is a way I have of driving off the spleen and regulating the circulation.";

int main(void) {
    const char *text;
    int y;

    _graphics(8 + 16);
    POKE(709, 14);                      /* white on black */
    POKE(710, 0);
    pf_from_charset(font, (void *)0xE000);
    pf_init((void *)PEEKW(88));
    pf_set_font(font);

    /* line by line */
    text = quote;
    y = 8;
    pf_set_style(PF_ITALIC);
    while (text = pf_wrap_styled(line, sizeof line, text, 260)) {
        pf_draw_styled(160 - pf_styled_width(line) / 2, y, line);
        y += SPACING;
    }

    /* two columns: the second goes on where the first is full */
    text = pf_draw_box(8, 50, 144, 100, SPACING, story);
    if (text)
        pf_draw_box(168, 50, 144, 100, SPACING, text);
    for (;;) ;
}
