/* Text styles, from the optional module pf_style, with the ROM's characters:
   cl65 -t atari -I src/cc65 -Wl -D,__RESERVED_MEMORY__=0x2000 styles.c propfont-atari.lib */
#include <atari.h>
#include <peekpoke.h>
#include "propfont.h"
#include "pf_style.h"

static unsigned char font[PF_CHARSET_SIZE];
static const char *const names[] = {
    "Plain", "Bold", "Italic", "Underline", "Strikethrough", "Outline", "Dim",
    "Four at once"
};
static const unsigned char styles[] = {
    PF_PLAIN, PF_BOLD, PF_ITALIC, PF_UNDERLINE, PF_STRIKE, PF_OUTLINE, PF_DIM,
    PF_BOLD + PF_ITALIC + PF_UNDERLINE + PF_STRIKE
};

int main(void) {
    unsigned char i;
    _graphics(8 + 16);
    pf_from_charset(font, (void *)0xE000);
    pf_init((void *)PEEKW(88));
    pf_set_font(font);
    for (i = 0; i < sizeof styles; ++i) {
        pf_set_style(styles[i]);
        pf_draw_styled(160 - pf_styled_width(names[i]) / 2, 24 + 20 * i, names[i]);
    }
    for (;;) ;
}
