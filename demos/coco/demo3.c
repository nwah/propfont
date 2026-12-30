/* propfont demo for the CoCo 3: proportional text in the GIME's 640x192 mode with 2 colors, at
   1.79 MHz, from a font of 8-12 rows. Shows 80-column paragraphs and wider, styles, the
   drawing modes, clipping and one-pixel positions, and times itself. It needs an RGB monitor.
   make coco3demo FONT=file.pf */
#include <cmoc.h>
#include <coco.h>
#include "propfont.h"                  /* link with -lpropfont-coco-all */
#include "pf_style.h"
#include "pf_wrap.h"

#define BYTE(address)  (*(unsigned char *)(address))  /* cmoc has no volatile, and does not need it */

/* The screen is in the 8K blocks $30 and $31, where Basic has its HSCREEN pictures. While we
   draw, they are at $8000-$BFFF instead of Basic, which is in blocks $3C and $3D. */
#define SCREEN  ((unsigned char *)0x8000)
#define WIDTH   640                     /* of HSCREEN 3, pf_set_graphics(3) */
#define STRIDE  80                      /* bytes a line */
#define SIZE    (STRIDE * PF_SCREEN_HEIGHT)
#define PASSES  16                      /* enough to take a few seconds */

#define BACKGROUND  0x08                /* RGB: dark blue */
#define INK         0x3F                /* white */

extern const unsigned char font[];      /* demo3_font.asm */

static const char title[] = "  propfont: proportional text on the CoCo 3, 640x192";
static const char paragraph[] =
    "A proportional font gives each letter the room that it needs: an i is narrow, an m is wide, "
    "and words look as they do in a book. In this mode a line holds well over a hundred characters "
    "of small type, where the 32 column text screen holds 32, and even the 80 column screen only 80.\n"
    "propfont draws a whole string at a time. It writes each byte of the screen once, when the byte "
    "is full, so that text is quick at any pixel position, clipped or not, in any of five modes.";
static const char *const sample[] = { "It was the best of times, it was ",
                                      "Pack my box with five dozen jugs. " };

static unsigned char height;
static char line[80];

static void mapScreen(void) {
    asm { orcc #$50 }                   /* Basic's interrupt handler is mapped out */
    BYTE(0xFFA4) = 0x30;
    BYTE(0xFFA5) = 0x31;
}

static void unmapScreen(void) {
    BYTE(0xFFA4) = 0x3C;
    BYTE(0xFFA5) = 0x3D;
    asm { andcc #$AF }
}

static void video(void) {
    BYTE(0xFF90) = 0x4C;                /* CoCo 3 mode: MMU on, $FE00 page constant */
    BYTE(0xFF98) = 0x80;                /* graphics */
    BYTE(0xFF99) = 0x14;                /* 192 lines, 80 bytes a line, 2 colors */
    BYTE(0xFF9A) = BACKGROUND;          /* border */
    BYTE(0xFF9C) = 0;                   /* no scrolling */
    *(unsigned *)0xFF9D = 0xC000;  /* physical address $60000 / 8: block $30 */
    BYTE(0xFF9F) = 0;
    BYTE(0xFFB0) = BACKGROUND;
    BYTE(0xFFB1) = INK;
}

static void text(unsigned char mode, int x, int y, const char *string) {
    pf_set_mode(mode);
    pf_draw(x, y, string);
}

/* 16 lines: dots on the left, solid on the right */
static void stripes(unsigned char top) {
    unsigned char y, *to;
    for (y = top; y < top + 16; ++y) {
        to = pf_line(y);
        memset(to, y & 1 ? 0 : 0x80, 56);       /* every eighth pixel */
        memset(to + 56, 0xFF, STRIDE - 56);
    }
}

/* The field sync flag of the first PIA: set 60 times a second, cleared by reading $FF02.
   Interrupts are off while the screen is mapped, so it is polled. */
static void clearField(void) {
    asm { lda $FF02 }                   /* cmoc drops a load that is not used */
}

static unsigned char fieldPassed(void) {
    if (!(BYTE(0xFF03) & 0x80))
        return 0;
    clearField();
    return 1;
}

/* "This machine draws N characters a second." in line[]: fill the screen PASSES times. A
   string takes less than a field to draw, so no field goes uncounted. */
static void rate(void) {
    unsigned char pass, y, column, which;
    unsigned ticks = 0;
    unsigned long characters = 0;
    unsigned char length[2];
    length[0] = (unsigned char) strlen(sample[0]);
    length[1] = (unsigned char) strlen(sample[1]);
    clearField();
    while (!fieldPassed()) ;            /* start right after a field */
    for (pass = 0; pass < PASSES; ++pass)
        for (y = 0; y + height <= PF_SCREEN_HEIGHT; y += height)
            for (column = 0; column < 2; ++column) {
                which = (pass + column) & 1;
                pf_draw(column * 320, y, sample[which]);
                characters += length[which];
                if (fieldPassed())
                    ++ticks;
            }
    characters = characters * 60 / ticks;
    strcpy(line, "This machine draws ");
    ultoa10(characters, line + strlen(line));
    strcat(line, " characters a second.");
}

static void styled(unsigned char style, int *x, int y, const char *string) {
    pf_set_style(style);
    pf_draw_styled(*x, y, string);
    *x += pf_styled_width(string) + 14;
}

int main(void) {
    unsigned char i, y, stairs, top, end, pitch;
    unsigned x;
    int at;

    initCoCoSupport();
    height = font[0] & 127;
    pitch = height + 1;
    BYTE(0xFFD9) = 0;                   /* 1.79 MHz */
    mapScreen();
    memset(SCREEN, 0, SIZE);
    pf_init(SCREEN);
    pf_set_graphics(3);
    pf_set_font(font);
    video();

    rate();
    memset(SCREEN, 0, SIZE);
    end = PF_SCREEN_HEIGHT - 1 - height;

    text(PF_INVERT, 0, 0, title);
    for (x = pf_text_width(title); x < WIDTH; x += pf_text_width(" "))
        pf_draw(x, 0, " ");

    pf_set_mode(PF_COPY);
    y = height + 3;
    pf_draw_box(8, y, 624, 6 * pitch, pitch, paragraph);
    y += pf_lines * pitch + 3;

    at = 8;
    styled(PF_PLAIN, &at, y, "Plain,");
    styled(PF_BOLD, &at, y, "bold,");
    styled(PF_ITALIC, &at, y, "italic,");
    styled(PF_UNDERLINE, &at, y, "underlined,");
    styled(PF_STRIKE, &at, y, "struck out,");
    styled(PF_OUTLINE, &at, y, "outlined,");
    styled(PF_DIM, &at, y, "dim,");
    styled(PF_BOLD + PF_ITALIC + PF_UNDERLINE, &at, y, "and all at once.");
    y += pitch + 4;

    stripes(y);
    i = y + (16 - height) / 2;
    text(PF_COPY, 8, i, " Drawing modes: ");
    text(PF_OR, 130, i, "OR");
    text(PF_COPY, 190, i, "COPY");
    text(PF_INVERT, 260, i, " INVERT ");
    text(PF_XOR, 370, i, "XOR");
    text(PF_ERASE, 540, i, "ERASE");
    y += 20;

    top = y + pitch + 2;
    stairs = (end - 3 - top) / height;
    text(PF_COPY, 8, y, "Any pixel position:");
    pf_draw(330, y, "Clipped to a window:");
    for (i = 0; i < stairs; ++i)        /* one pixel right each line */
        pf_draw(8 + i, top + i * height, "Each line starts one pixel to the right of the last");

    /* a frame, and lines that don't fit in it */
    memset(pf_line(top - 1) + 41, 0xFF, 37);
    memset(pf_line(top + stairs * height) + 41, 0xFF, 37);
    pf_set_clip(330, top, 622, top + stairs * height);
    pf_set_mode(PF_COPY);
    for (i = 0; i < stairs; ++i)        /* starts left of the window and leaves it right */
        pf_draw(328 - i * 6, top + i * height,
                "This line is much wider than the window that it is drawn in, so both of its ends are cut off");
    pf_set_clip(0, 0, WIDTH, PF_SCREEN_HEIGHT);

    text(PF_COPY, 8, end, line);
    unmapScreen();
    for (;;) ;
    return 0;
}
