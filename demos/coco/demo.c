/* propfont demo for the CoCo: proportional text in PMODE 4, from a font of 8-12 rows.
   Shows the drawing modes, clipping and one-pixel positions, and times itself.
   make cocodemo FONT=file.pf */
#include <cmoc.h>
#include <coco.h>
#include "propfont.h"

#define SCREEN  ((unsigned char *)0x0E00)
#define PASSES  8                       /* enough to take a few seconds */

extern const unsigned char font[];      /* demo_font.asm */

static const char title[] = "  propfont: proportional text for the CoCo";
static const char body[]  = "It was the best of times, it was the worst of times";
static const char body2[] = "Pack my box with five dozen liquor jugs, says Jack";

static unsigned char height;
static char line[80];

static void text(unsigned char mode, int x, int y, const char *string) {
    pf_set_mode(mode);
    pf_draw(x, y, string);
}

/* 16 lines: dots on the left, solid on the right */
static void stripes(unsigned char top) {
    unsigned char y, *to;
    for (y = top; y < top + 16; ++y) {
        to = pf_line(y);
        memset(to, y & 1 ? 0 : 0x88, 23);       /* every fourth pixel */
        memset(to + 23, 0xFF, 9);
    }
}

/* Fill the screen with text PASSES times; return the number of characters drawn */
static unsigned long fill(void) {
    unsigned char pass, y;
    unsigned long characters = 0;
    for (pass = 0; pass < PASSES; ++pass)
        for (y = 0; y + height <= PF_SCREEN_HEIGHT; y += height) {
            pf_draw(0, y, pass & 1 ? body2 : body);
            characters += pass & 1 ? sizeof body2 - 1 : sizeof body - 1;
        }
    return characters;
}

/* "This machine draws N characters a second." in line[], timed by Basic's count of
   video fields, 60 a second */
static void rate(void) {
    unsigned start, ticks;
    unsigned long characters;
    start = getTimer();
    while (getTimer() == start) ;       /* start right after a tick */
    start = getTimer();
    characters = fill();
    ticks = getTimer() - start;
    characters = characters * 60 / ticks;
    strcpy(line, "This machine draws ");
    ultoa10(characters, line + strlen(line));
    strcat(line, " characters a second.");
}

int main(void) {
    unsigned char i, y, stairs, top, end;
    unsigned x;

    initCoCoSupport();
    height = font[0] & 127;
    pf_init(SCREEN);
    pf_set_font(font);
    pmode(4, SCREEN);
    pcls(0);
    screen(1, 1);                       /* graphics, black and white */

    rate();
    pcls(0);
    end = 190 - height;
    text(PF_COPY, 6, end, line);

    text(PF_INVERT, 0, 0, title);
    for (x = pf_text_width(title); x < PF_SCREEN_WIDTH; x += pf_text_width(" "))
        pf_draw(x, 0, " ");
    y = height + 6;
    text(PF_COPY, 6, y, "The quick brown fox jumps over the lazy dog.");
    y += height + 2;
    pf_draw(6, y, "Will it fit? Illinois, little, William: narrow");
    y += height + 2;
    pf_draw(6, y, "MMMM WWWW: wide ones");

    y += height + 8;
    pf_draw(6, y, "Drawing modes");
    y += height + 2;
    stripes(y);
    i = y + (16 - height) / 2;
    text(PF_OR, 10, i, "OR");
    text(PF_COPY, 44, i, "COPY");
    text(PF_INVERT, 90, i, " INVERT ");
    text(PF_XOR, 150, i, "XOR");
    text(PF_ERASE, 202, i, "ERASE");

    y += 24;
    text(PF_COPY, 6, y, "Any pixel position");
    pf_draw(132, y, "Clipped to a window");
    top = y + height + 4;
    stairs = (end - 2 - top) / height;
    for (i = 0; i < stairs; ++i)        /* one pixel right each line */
        pf_draw(6 + i, top + i * height, "One pixel at a time");

    pf_set_clip(133, top + 1, 247, top + stairs * height - 1);
    pf_set_mode(PF_INVERT);
    for (i = 0; i <= stairs; ++i)       /* starts left of the window and leaves it right */
        pf_draw(133 - i * 4, top - 3 + i * height,
                "This line is wider than the window it is drawn in");
    for (;;) ;
    return 0;
}
