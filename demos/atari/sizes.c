/* A line in each of several fonts, of any height up to 16 rows, for the Atari:
   make sizesdemo FONTS="one.pf two.pf ...", which puts them in build/sizes/fonts.s */
#include <atari.h>
#include <peekpoke.h>
#include <string.h>
#include "propfont.h"

#define LEFT   8
#define RIGHT  (PF_SCREEN_WIDTH - 8)

extern const unsigned char *const fonts[];      /* ends with a 0 */
extern const char *const names[];
static const char sample[] = ": the quick brown fox jumps over the lazy dog";
static char text[100];

/* The font's name, and as many whole words of the sample as fit */
static void compose(const char *name) {
    char *word;
    strcpy(text, name);
    strcat(text, sample);
    while (pf_text_width(text) > RIGHT - LEFT && (word = strrchr(text, ' ')) != 0) *word = 0;
}

int main(void) {
    unsigned char i, gap;
    unsigned rows = 0, y;

    _graphics(8 + 16);
    POKE(709, 14);                      /* white on black */
    POKE(710, 0);
    pf_init((void *)PEEKW(88));

    for (i = 0; fonts[i]; ++i) rows += fonts[i][0] & 127;
    gap = rows < PF_SCREEN_HEIGHT ? (PF_SCREEN_HEIGHT - rows) / (i + 1) : 0;
    y = gap;
    for (i = 0; fonts[i]; ++i) {
        pf_set_font(fonts[i]);
        compose(names[i]);
        pf_draw(LEFT, y, text);
        y += (fonts[i][0] & 127) + gap;
    }
    for (;;) ;
}
