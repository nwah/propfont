/* The smallest propfont program, with a font made from the ROM's characters:
   zcc +zx -Isrc/z88dk -Lbuild -lpropfont-zx -create-app -o hello demos/z88dk/hello.c
   zcc +msx -Isrc/z88dk -Lbuild -lpropfont-msx -create-app -o hello demos/z88dk/hello.c
   zcc +coleco -subtype=adam -Isrc/z88dk -Lbuild -lpropfont-adam -create-app -o hello demos/z88dk/hello.c */
#include <string.h>
#ifdef __MSX__
#include <msx.h>
#elif defined(__ADAM__)
#include <font/font.h>
#endif
#include "propfont.h"

static unsigned char font[PF_CHARSET_SIZE];

int main(void) {
#ifdef __MSX__
    msx_set_mode(mode_2);
    pf_from_charset(font, *(unsigned char **)4 + 256);
#elif defined(__ADAM__)                 /* already in its graphics mode */
    pf_from_charset(font, &font_8x8_coleco_adam_system);
#else
    memset(PF_SCREEN, 0, 6144);
    pf_from_charset(font, (void *)0x3D00);
#endif
    pf_init(PF_SCREEN);
    pf_set_font(font);
    pf_draw(128 - pf_text_width("Hello from C!") / 2, 92, "Hello from C!");
    for (;;) ;
}
