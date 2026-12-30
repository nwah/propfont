/* propfont demo for the CoCo 3: proportional text in the GIME's 320x192 mode with 16 colors, at
   1.79 MHz. Ordinary 1-bit fonts drawn in any two of the colors, styles, wrapped text, the
   drawing modes, and it times itself. It needs an RGB monitor.
   make color3demo */
#include <cmoc.h>
#include <coco.h>
#include "propfont.h"                  /* link with -lpropfont-coco-all */
#include "pf_style.h"
#include "pf_wrap.h"

#define BYTE(address)  (*(unsigned char *)(address))  /* cmoc has no volatile, and does not need it */

/* The screen is 30K in the 8K blocks $30-$33, where Basic has its HSCREEN pictures. While we
   draw, they are at $8000-$FDFF instead of Basic, which is in blocks $3C-$3F. The program,
   its fonts and the library's tables stay below $8000. */
#define SCREEN  ((unsigned char *)0x8000)
#define WIDTH   320                     /* of HSCREEN 2, pf_set_graphics(2) */
#define SIZE    (160 * PF_SCREEN_HEIGHT)    /* 160 bytes a line */
#define PASSES  8                       /* enough to take a few seconds */

/* A color of the RGB monitor, each of red, green and blue 0-3 */
#define RGB(r, g, b)  ((((r) & 2) << 4) | (((g) & 2) << 3) | (((b) & 2) << 2) | \
                       (((r) & 1) << 2) | (((g) & 1) << 1) | ((b) & 1))

enum { NAVY, WHITE, SILVER, SLATE, BLACK, RED, ORANGE, YELLOW,
       GREEN, FOREST, CYAN, SKY, BLUE, PURPLE, PINK, BROWN };

static const unsigned char palette[16] = {
    RGB(0, 0, 1), RGB(3, 3, 3), RGB(2, 2, 2), RGB(1, 1, 1),
    RGB(0, 0, 0), RGB(2, 0, 0), RGB(3, 2, 0), RGB(3, 3, 0),
    RGB(1, 3, 1), RGB(0, 1, 0), RGB(0, 3, 3), RGB(1, 2, 3),
    RGB(0, 0, 3), RGB(2, 0, 2), RGB(3, 1, 2), RGB(1, 1, 0) };

extern const unsigned char titlefont[], bodyfont[];   /* color3_font.asm */

static const char title[] = "propfont in 16 colors, 320x192";
static const char sample[] = "Pack my box with five dozen jugs.";
static const char paragraph[] =
    "A font is one bit a pixel, and pf_set_colors says which two of the sixteen colors it is "
    "drawn in: no second copy for each color, and no conversion before you start. Wrapped text, "
    "styles and clipping work as they do in two colors.";

static char line[64];

static void mapScreen(void) {
    asm { orcc #$50 }                   /* Basic's interrupt handler is mapped out */
    BYTE(0xFFA4) = 0x30;
    BYTE(0xFFA5) = 0x31;
    BYTE(0xFFA6) = 0x32;
    BYTE(0xFFA7) = 0x33;
}

static void unmapScreen(void) {
    BYTE(0xFFA4) = 0x3C;
    BYTE(0xFFA5) = 0x3D;
    BYTE(0xFFA6) = 0x3E;
    BYTE(0xFFA7) = 0x3F;
    asm { andcc #$AF }
}

static void video(void) {
    unsigned char i;
    BYTE(0xFF90) = 0x4C;                /* CoCo 3 mode: MMU on, $FE00 page constant */
    BYTE(0xFF98) = 0x80;                /* graphics */
    BYTE(0xFF99) = 0x1E;                /* 192 lines, 160 bytes a line, 16 colors */
    for (i = 0; i < 16; ++i)
        BYTE(0xFFB0 + i) = palette[i];
    BYTE(0xFF9A) = palette[NAVY];       /* border */
    BYTE(0xFF9C) = 0;                   /* no scrolling */
    *(unsigned *)0xFF9D = 0xC000;       /* physical address $60000 / 8: block $30 */
    BYTE(0xFF9F) = 0;
}

/* A rectangle of one color; x and width must be even, 2 pixels to a byte */
static void fill(unsigned x, unsigned char y, unsigned width, unsigned char height,
                 unsigned char color) {
    for (; height; --height, ++y)
        memset(pf_line(y) + x / 2, color * 0x11, width / 2);
}

static void text(unsigned char color, unsigned char background, int x, int y,
                 const char *string) {
    pf_set_colors(color, background);
    pf_draw(x, y, string);
}

static void styled(unsigned char style, unsigned char color, int *x, int y,
                   const char *string) {
    pf_set_colors(color, NAVY);
    pf_set_style(style);
    pf_draw_styled(*x, y, string);
    *x += pf_styled_width(string) + 11;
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

/* "... N characters a second." in line[]: fill the screen PASSES times. A string takes less
   than a field to draw, so no field goes uncounted. */
static void rate(void) {
    static const char string[] = "It was the best of times, ";
    unsigned char pass, y, column, length = (unsigned char) strlen(string);
    unsigned ticks = 0;
    unsigned long characters = 0;
    clearField();
    while (!fieldPassed()) ;            /* start right after a field */
    for (pass = 0; pass < PASSES; ++pass)
        for (y = 0; y + 10 <= PF_SCREEN_HEIGHT; y += 10)
            for (column = 0; column < 2; ++column) {
                pf_draw(column * 160, y, string);
                characters += length;
                if (fieldPassed())
                    ++ticks;
            }
    characters = characters * 60 / ticks;
    strcpy(line, "This machine draws ");
    ultoa10(characters, line + strlen(line));
    strcat(line, " characters a second in 16 colors.");
}

int main(void) {
    static const unsigned char lineColor[6] = { YELLOW, GREEN, CYAN, PINK, ORANGE, SKY };
    static const char *const chip[4] = { "White on red", "Black on yellow",
                                         "Yellow on blue", "Black on cyan" };
    static const unsigned char chipColor[4] = { WHITE, BLACK, YELLOW, BLACK };
    static const unsigned char chipBack[4] = { RED, YELLOW, BLUE, CYAN };
    static const unsigned char barColor[8] = { RED, FOREST, BLUE, PURPLE,
                                               BROWN, SLATE, RED, FOREST };
    unsigned char i;
    unsigned width, gap;
    int x;

    initCoCoSupport();
    BYTE(0xFFD9) = 0;                   /* 1.79 MHz */
    mapScreen();
    memset(SCREEN, 0, SIZE);
    pf_init(SCREEN);
    pf_set_graphics(2);
    pf_set_font(bodyfont);
    video();

    rate();
    memset(SCREEN, 0, SIZE);

    /* the title, 13 rows */
    fill(0, 0, WIDTH, 19, BLUE);
    pf_set_font(titlefont);
    text(WHITE, BLUE, (WIDTH - pf_text_width(title)) / 2, 3, title);
    pf_set_font(bodyfont);

    /* one line in several colors */
    for (i = 0; i < 6; ++i) {
        x = 6;                          /* cmoc makes a char of i < 3 ? 6 : 166 */
        if (i >= 3)
            x = 166;
        text(lineColor[i], NAVY, x, 23 + i % 3 * 11, sample);
    }

    /* colored backgrounds: chips with the same room between them */
    width = 0;
    for (i = 0; i < 4; ++i)
        width += (pf_text_width(chip[i]) + 13) & ~1;
    gap = ((WIDTH - 12 - width) / 3) & ~1;
    x = 6;
    for (i = 0; i < 4; ++i) {
        width = (pf_text_width(chip[i]) + 13) & ~1;
        fill(x, 59, width, 14, chipBack[i]);
        text(chipColor[i], chipBack[i], x + 6, 61, chip[i]);
        x += width + gap;
    }

    /* styles */
    x = 6;
    styled(PF_BOLD, WHITE, &x, 77, "Bold,");
    styled(PF_ITALIC, YELLOW, &x, 77, "italic,");
    styled(PF_UNDERLINE, GREEN, &x, 77, "underlined,");
    styled(PF_STRIKE, PINK, &x, 77, "struck out,");
    styled(PF_OUTLINE, CYAN, &x, 77, "outlined,");
    styled(PF_BOLD + PF_ITALIC + PF_UNDERLINE, ORANGE, &x, 77, "all three.");

    /* a wrapped box */
    fill(4, 91, 312, 50, SILVER);
    pf_set_colors(BLACK, SILVER);
    pf_draw_box(10, 94, 300, 44, 11, paragraph);

    /* PF_OR keeps what is between the letters */
    for (i = 0; i < 8; ++i)
        fill(i * 40, 145, 40, 14, barColor[i]);
    pf_set_mode(PF_OR);
    text(WHITE, NAVY, 6, 147, "PF_OR leaves the");
    text(YELLOW, NAVY, 92, 147, "background alone:");
    text(CYAN, NAVY, 190, 147, "bars show");
    text(WHITE, NAVY, 248, 147, "through.");

    fill(0, 163, WIDTH, 12, SKY);
    pf_set_mode(PF_INVERT);
    text(SKY, BLACK, 6, 164, "PF_INVERT swaps the two colors of a line.");

    pf_set_mode(PF_COPY);
    text(WHITE, NAVY, 6, 179, line);
    unmapScreen();
    for (;;) ;
    return 0;
}
