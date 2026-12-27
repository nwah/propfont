/* propfont demo for the Apple II: proportional text in hi-res, from a font of 8-12 rows.
   Shows the drawing modes, clipping and one-pixel positions, and on a IIe times itself.
   make apple2demo FONT=file.pf */
#include <apple2.h>
#include <peekpoke.h>
#include <stdlib.h>
#include <string.h>
#include "propfont.h"

#define SCREEN  ((unsigned char *)0x2000)
#define PASSES  8
#define PAL_FRAME 1550                  /* 12-cycle units: 1419 at 60 Hz, 1690 at 50 */

extern const unsigned char font[];      /* demo_font.s */
unsigned __fastcall__ frame_rest(void); /* demo_frame.s */

static const char title[] = "  propfont: proportional text for the Apple II";
static const char body[]  = "It was the best of times, it was the worst of times";
static const char body2[] = "Pack my box with five dozen liquor jugs, says Jack";
static const unsigned char dots[] = { 0x44, 0x08, 0x11, 0x22 };     /* every fourth pixel */

static unsigned char height;
static unsigned frame;                  /* length of a frame, as frame_rest() counts */
static char line[80];

static void text(unsigned char mode, int x, int y, const char *string) {
    pf_set_mode(mode);
    pf_draw(x, y, string);
}

static void clear(void) {
    unsigned char y;
    for (y = 0; y < PF_SCREEN_HEIGHT; ++y) memset(pf_line(y), 0, 40);
}

/* 16 lines: dots on the left, solid on the right */
static void stripes(unsigned char top) {
    unsigned char x, y, *to;
    for (y = top; y < top + 16; ++y) {
        to = pf_line(y);
        for (x = 0; x < 29; ++x) to[x] = y & 1 ? 0 : dots[x & 3];
        memset(to + 29, 0x7F, 11);
    }
}

/* Fill the screen with text 8 times */
static void fill(void) {
    unsigned char pass, y;
    for (pass = 0; pass < PASSES; ++pass)
        for (y = 0; y + height <= PF_SCREEN_HEIGHT; y += height)
            pf_draw(0, y, pass & 1 ? body2 : body);
}

/* Time to draw a line. There is no clock, only the start of each vertical blank: draw
   from one, and see how much is left until another. That leaves out whole frames, so
   start with a quarter of the line, which takes less than one, and double it twice. */
static unsigned duration(const char *string) {
    unsigned char length = strlen(string), part = 2;
    unsigned time = 0, most;
    for (;; --part) {
        strcpy(line, string);
        line[length >> part] = 0;
        most = part == 2 ? frame : 2 * time + frame / 4;
        frame_rest();
        pf_draw(0, 0, line);
        time = frame - frame_rest();
        while (time + frame <= most) time += frame;
        if (!part) return time;
    }
}

/* "This machine draws N characters a second." in line[] */
static void rate(void) {
    unsigned long characters = sizeof body + sizeof body2 - 2;
    unsigned time;
    if ((get_ostype() & 0xF0) != APPLE_IIE) {
        strcpy(line, "The speed is only shown on an Apple IIe.");
        return;
    }
    frame_rest();
    frame = frame_rest();
    time = duration(body) + duration(body2);
    characters = characters * frame * (frame > PAL_FRAME ? 50 : 60) / time;
    strcpy(line, "This machine draws ");
    ultoa(characters, line + strlen(line), 10);
    strcat(line, " characters a second.");
}

int main(void) {
    unsigned char i, y, stairs, top, end;
    unsigned x;

    height = font[0] & 127;
    pf_init(SCREEN);
    pf_set_font(font);
    clear();
    POKE(0xC057, 0);                    /* hi-res, page 1, no text lines, graphics on */
    POKE(0xC054, 0);
    POKE(0xC052, 0);
    POKE(0xC050, 0);

    fill();
    rate();
    clear();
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
    text(PF_OR, 14, i, "OR");
    text(PF_COPY, 52, i, "COPY");
    text(PF_INVERT, 104, i, " INVERT ");
    text(PF_XOR, 168, i, "XOR");
    text(PF_ERASE, 218, i, "ERASE");

    y += 24;
    text(PF_COPY, 6, y, "Any pixel position");
    pf_draw(146, y, "Clipped to a window");
    top = y + height + 4;
    stairs = (end - 2 - top) / height;
    for (i = 0; i < stairs; ++i)        /* one pixel right each line */
        pf_draw(6 + i, top + i * height, "One pixel at a time");

    pf_set_clip(147, top + 1, 267, top + stairs * height - 1);
    pf_set_mode(PF_INVERT);
    for (i = 0; i <= stairs; ++i)       /* starts left of the window and leaves it right */
        pf_draw(147 - i * 4, top - 3 + i * height,
                "This line is wider than the window it is drawn in");
    for (;;) ;                          /* BASIC's zero page is gone: see propfont.cfg */
}
