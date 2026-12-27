/* The smallest propfont program: 
   cl65 -t atari -I src/cc65 -Wl -D,__RESERVED_MEMORY__=0x2000 hello.c propfont-atari.lib */
#include <atari.h>
#include <peekpoke.h>
#include "propfont.h"

static unsigned char font[PF_CHARSET_SIZE];

int main(void) {
    _graphics(8 + 16);
    pf_from_charset(font, (void *)0xE000);
    pf_init((void *)PEEKW(88));
    pf_set_font(font);
    pf_draw(160 - pf_text_width("Hello from C!") / 2, 92, "Hello from C!");
    for (;;) ;
}
