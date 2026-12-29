/* Calls the library through its C API, as SDCC compiles it, on the cases at CASES (see
   run_sdcc.py). Without -DWRAP, -DBOX or -DCHARSET it does what zx_driver.asm and
   msx_driver.asm do; with them, what wrap_driver.asm and msx_charset_driver.asm do.
   On the Spectrum the results go to port $55; on the MSX openMSX stops at case_done. */
#include "propfont.h"
#include "pf_style.h"
#include "pf_wrap.h"

#define BYTE(at)  (*(const unsigned char *)(at))
#define WORD(at)  (*(const unsigned int *)(at))

__sfr __at 0x55 port;

volatile unsigned int measured;

static void emit(const unsigned char *from, unsigned int count)
{
    while (count--)
        port = *from++;
}

static void emit_word(unsigned int value)
{
    port = value;
    port = value >> 8;
}

/* Where the emulators stop. In assembly, as SDCC leaves out calls to C functions that are
   empty or only loop. */
void case_done(void) __naked
{
    __asm__("ret");
}

void all_done(void) __naked
{
    __asm__("jr .");
}

#ifndef CHARSET

/* Fill the screen with a pattern: a*37 + (a>>8)*11 + 5 */
#ifdef __MSX__
__sfr __at 0x98 vdp_data;
__sfr __at 0x99 vdp_control;

static void screen_mode(void) __naked
{
    __asm
    push ix
    push iy
    call 0x0072         ; INIGRP
    pop iy
    pop ix
    ret
    __endasm;
}

static void fill(void)
{
    unsigned char value = 5, page, low;

    screen_mode();
    __asm__("di");
    vdp_control = 0;
    vdp_control = 0x40;
    __asm__("ei");
    for (page = 0; page < 24; page++) {
        low = 0;
        do {
            vdp_data = value;
            value += 37;
        } while (++low);
        value += 11;    /* 256*37 is 0 mod 256 */
    }
}
#else
static void fill(void)
{
    unsigned char *screen = (unsigned char *)PF_SCREEN;
    unsigned char value = 5;
    unsigned int at;

    for (at = 0; at < 6912; at++) {
        *screen++ = value;
        value += 37;
        if ((at & 255) == 255)
            value += 11;
    }
}
#endif

#endif

#if defined(CHARSET)

/* Make the fonts from the character set at CASES, and send them with a byte after each */
void main(void)
{
    unsigned char *font = (unsigned char *)0xC000;

    font[PF_CHARSET_SIZE] = 0x55;
    pf_from_charset(font, (const void *)(CASES + 32 * 8));
    emit(font, PF_CHARSET_SIZE + 1);
#ifdef __MSX__
    font = (unsigned char *)0xD000;
    font[PF_FULL_CHARSET_SIZE] = 0x55;
    pf_from_full_charset(font, (const void *)CASES);
    emit(font, PF_FULL_CHARSET_SIZE + 1);
#endif
    all_done();
}

#elif defined(WRAP) || defined(BOX)

#ifdef WRAP
static char line[256];
#endif

void main(void)
{
    const char *p = (const char *)(CASES + 3), *from, *text;
    unsigned char count, style;
#ifdef BOX
    unsigned char mode, height, spacing;
    int x, y;
#else
    unsigned char size;
#endif
    unsigned int width;

    fill();
    pf_init(PF_SCREEN);
    pf_set_font((const void *)WORD(CASES));
    for (count = BYTE(CASES + 2); count; count--) {
#ifdef BOX
        mode = *p++;
        pf_set_mode(mode);
        x = WORD(p);
        y = WORD(p + 2);
        width = WORD(p + 4);
        height = p[6];
        spacing = p[7];
        p += 8;
#else
        size = *p++;
        width = WORD(p);
        p += 2;
#endif
        style = *p++;           /* bit 7: the functions without _styled */
        pf_set_style(style & 63);
        from = text = p;
        do {
#ifdef BOX
            if (style & 0x80)
                text = pf_draw_box(x, y, width, height, spacing, text);
            else
                text = pf_draw_box_styled(x, y, width, height, spacing, text);
#else
            line[size] = 0xA5;  /* must survive */
            if (style & 0x80)
                text = pf_wrap(line, size, text, width);
            else
                text = pf_wrap_styled(line, size, text, width);
#endif
            emit_word(text ? (unsigned int)(text - from) : 0xFFFF);
#ifdef BOX
            port = pf_lines;
            emit((const unsigned char *)PF_SCREEN, 6912);
        } while (0);
#else
            {
                const char *next = line;
                do
                    port = *next;
                while (*next++);
            }
            port = line[size];
        } while (text);
#endif
        p = from;
        while (*p++)
            ;
    }
    all_done();
}

#else

void main(void)
{
    const char *p = (const char *)(CASES + 3), *text;
    unsigned char count, mode, style;
    int x, y;

    fill();
    pf_init(PF_SCREEN);
    pf_set_font((const void *)WORD(CASES));
    for (count = BYTE(CASES + 2); count; count--) {
        mode = p[0];
        style = p[1];
        pf_set_style(style);
        pf_set_mode(mode);
        pf_set_clip(WORD(p + 2), BYTE(p + 6), WORD(p + 4), BYTE(p + 7));
        x = WORD(p + 8);
        y = WORD(p + 10);
        text = p + 12;
        if (style) {
            pf_draw_styled(x, y, text);
            measured = pf_styled_width(text);
        } else {
            pf_draw(x, y, text);
            measured = pf_text_width(text);
        }
#ifdef __MSX__
        case_done();
#else
        emit((const unsigned char *)PF_SCREEN, 6912);
        emit_word(measured);
#endif
        p = text;
        while (*p++)
            ;
    }
    all_done();
}

#endif
