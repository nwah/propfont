/* propfont demo for the C64: proportional text in bitmap mode, from a font of 8-12 rows.
   Shows the drawing modes, clipping and one-pixel positions, and times itself.
   make c64demo FONT=file.pf */
#include <peekpoke.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "propfont.h"

#define COLORS  ((unsigned char *)0x8C00)
#define SCREEN  ((unsigned char *)0xA000)
#define PASSES  10
#define TICKS   60                      /* a second, on PAL too: the KERNAL's interrupt */

extern const unsigned char font[];      /* demo_font.s */

static const char title[] = "  propfont: proportional text for the Commodore 64";
static const char body[]  = "It was the best of times, it was the worst of times, it was all";
static const char body2[] = "Pack my box with five dozen liquor jugs, says Jack, and then";

static unsigned char height;
static char line[80];

static void text(unsigned char mode, int x, int y, const char *string) {
    pf_set_mode(mode);
    pf_draw(x, y, string);
}

static void clear(void) {
    memset(SCREEN, 0, 8000);
}

/* 16 lines: dots on the left, solid on the right. The bytes of a line are 8 apart. */
static void stripes(unsigned char top) {
    unsigned char x, y, *to;
    for (y = top; y < top + 16; ++y) {
        to = pf_line(y);
        for (x = 0; x < 40; ++x, to += 8)
            *to = x >= 29 ? 0xFF : y & 1 ? 0 : 0x88;
    }
}

/* Fill the screen with text PASSES times, and put "This machine draws N characters a
   second." in line[] */
static void fill(void) {
    unsigned char pass, y;
    unsigned long characters = 0;
    clock_t start = clock();
    for (pass = 0; pass < PASSES; ++pass)
        for (y = 0; y + height <= PF_SCREEN_HEIGHT; y += height) {
            pf_draw(0, y, pass & 1 ? body2 : body);
            characters += pass & 1 ? sizeof body2 - 1 : sizeof body - 1;
        }
    characters = characters * TICKS / (clock() - start);
    strcpy(line, "This machine draws ");
    ultoa(characters, line + strlen(line), 10);
    strcat(line, " characters a second.");
}

int main(void) {
    unsigned char i, y, stairs, top, end;
    unsigned x;

    clear();
    memset(COLORS, 0x10, 1000);                 /* white on black */
    POKE(0xD020, 0);
    POKE(0xDD00, (PEEK(0xDD00) & 0xFC) | 1);    /* the VIC sees $8000-$BFFF */
    POKE(0xD018, 0x38);                         /* colors at $8C00, bitmap at $A000 */
    POKE(0xD011, 0x3B);                         /* bitmap mode */

    height = font[0] & 127;
    pf_init(SCREEN);
    pf_set_font(font);

    fill();
    clear();
    end = 198 - height;
    text(PF_COPY, 8, end, line);

    text(PF_INVERT, 0, 0, title);
    for (x = pf_text_width(title); x < PF_SCREEN_WIDTH; x += pf_text_width(" "))
        pf_draw(x, 0, " ");
    y = height + 6;
    text(PF_COPY, 8, y, "The quick brown fox jumps over the lazy dog.");
    y += height + 2;
    pf_draw(8, y, "Will it fit? Illinois, little, William: narrow");
    y += height + 2;
    pf_draw(8, y, "MMMM WWWW: wide ones");

    y += height + 8;
    pf_draw(8, y, "Drawing modes");
    y += height + 2;
    stripes(y);
    i = y + (16 - height) / 2;
    text(PF_OR, 16, i, "OR");
    text(PF_COPY, 64, i, "COPY");
    text(PF_INVERT, 128, i, " INVERT ");
    text(PF_XOR, 196, i, "XOR");
    text(PF_ERASE, 256, i, "ERASE");

    y += 24;
    text(PF_COPY, 8, y, "Any pixel position");
    pf_draw(168, y, "Clipped to a window");
    top = y + height + 4;
    stairs = (end - 2 - top) / height;
    for (i = 0; i < stairs; ++i)        /* one pixel right each line */
        pf_draw(8 + i, top + i * height, "One pixel at a time");

    pf_set_clip(169, top + 1, 305, top + stairs * height - 1);
    pf_set_mode(PF_INVERT);
    for (i = 0; i <= stairs; ++i)       /* starts left of the window and leaves it right */
        pf_draw(169 - i * 4, top - 3 + i * height,
                "This line is wider than the window it is drawn in");
    for (;;) ;                          /* BASIC's zero page is gone: see propfont.cfg */
}
