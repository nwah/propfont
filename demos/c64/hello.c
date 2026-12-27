/* The smallest propfont program:
   cl65 -t c64 -C src/c64/propfont.cfg -I src/cc65 hello.c propfont-c64.lib */
#include <peekpoke.h>
#include <string.h>
#include "propfont.h"

#define COLORS  ((unsigned char *)0x8C00)
#define SCREEN  ((unsigned char *)0xA000)

static unsigned char font[PF_CHARSET_SIZE];

int main(void) {
    memset(SCREEN, 0, 8000);
    memset(COLORS, 0x10, 1000);                 /* white on black */
    POKE(0xD020, 0);
    POKE(0xDD00, (PEEK(0xDD00) & 0xFC) | 1);    /* the VIC sees $8000-$BFFF */
    POKE(0xD018, 0x38);                         /* colors at $8C00, bitmap at $A000 */
    POKE(0xD011, 0x3B);                         /* bitmap mode */

    pf_from_charset(font, (void *)0xD800);
    pf_init(SCREEN);
    pf_set_font(font);
    pf_draw(160 - pf_text_width("Hello from C!") / 2, 96, "Hello from C!");
    for (;;) ;
}
