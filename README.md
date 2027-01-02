# propfont

Fast proportional text for 8-bit machines, on 1-bit-per-pixel screens and some in color.

<img src="docs/images/demo-atari.png" width="49%" alt="The Atari demo: drawing modes, one-pixel positions, clipping and its speed"> <img src="docs/images/demo-atari-sizes.png" width="49%" alt="Eleven fonts of 11 to 16 rows on one Atari screen">

- Any pixel position, including partly or wholly off screen
- Clipping to a rectangle
- Five drawing modes: OR, copy, inverted copy, XOR, erase
- Fonts up to 16 rows high, up to 255 glyphs, glyphs up to 255 pixels wide
- Bold, italic, underline, strikethrough and outline from any font, in an [optional module](#using-text-styles)
- For C and assembly

| Machine | Screen | Compiler | Chars/sec |
|---|---|---|---|
| [Atari 8-bit](#atari-8-bit) | GRAPHICS 8 (ANTIC F), 320x192 | cc65, [MADS](#mad-assembler-mads) | 2,820 |
| | [GRAPHICS 15](#more-graphics-modes-on-the-atari), 160x192, 4 colors, and others | | 2,410 |
| [Apple II](#apple-ii) | hi-res, 280x192 | cc65 | 2,400 |
| [Commodore 64](#commodore-64) | bitmap mode, 320x200 | cc65 | 2,330 |
| [MSX](#msx) | SCREEN 2 and 4, 256x192 | z88dk, [SDCC](#sdcc) | 2,750 |
| [MSX2](#msx2) | SCREEN 5, 256x212, 16 colors | z88dk, [SDCC](#sdcc) | 1,190 |
| | SCREEN 6, 512x212, 4 colors | | 1,420 |
| | SCREEN 7, 512x212, 16 colors | | 1,260 |
| | SCREEN 8, 256x212, 256 colors | | 1,050 |
| [ZX Spectrum](#zx-spectrum) | 256x192 | z88dk, [SDCC](#sdcc) | 3,010 |
| [Coleco Adam](#coleco-adam) | graphics mode 2, 256x192 | z88dk | 2,730 |
| [CoCo](#coco) | PMODE 4, 256x192 | cmoc | 2,080 |
| [CoCo 3](#coco-3) | 640x192 and others | cmoc | 4,020 |

The speeds are what the demos show with the same narrow 11-row font (4 pixels a
character on average), in PF_COPY with the screen on. They were measured in
emulators: an NTSC 800XL, an enhanced IIe, an NTSC C64, an MSX1 at 60 Hz, a 48K Spectrum,
an Adam and an NTSC CoCo 2 at 0.89 MHz. The CoCo 3's is at 1.79 MHz, with the 10-row Helvetica 10,
and GRAPHICS 15's is with the 10-row Helvetica 8.

## Build

    make                 # every library, and the Atari's demo.xex, hello.xex, intl.xex and styles.xex
    make TARGET=atari    # only build/propfont-atari.lib (or apple2, c64, msx, zx, adam, coco, sdcc-msx, sdcc-zx)
    make TARGET=atari-all   # only the one with all graphics modes (or msx-all, sdcc-msx-all, coco-all)

Needs cc65 on `PATH` for the Atari, Apple II and C64, and z88dk for the MSX, ZX
Spectrum and Adam (skipped without it). The libraries for [SDCC](#sdcc) need both z88dk and SDCC. The CoCo needs cmoc and lwtools: `make` skips it
if they are not on `PATH`, but `make TARGET=coco` also finds them in the
[defoogi](https://github.com/FozzTexx/defoogi) container. The tests and font tools also need Python 3. Each
machine has a demo that takes your font (8-12 rows, ASCII), and a test that
compares random drawings with a model.

## Use

From C, on any of the machines:
```c
pf_init(screen);
pf_set_font(font);
pf_draw(x, y, "Hello");
```

The header is `propfont.h`, in `src/cc65`, `src/z88dk` or `src/cmoc`. It adapts to the
compiler's target, and `PF_SCREEN_WIDTH` and `PF_SCREEN_HEIGHT` give the size of the
screen. For assembly there is a `propfont.inc` next to it. The [API
reference](#api-reference) explains each function.

For Mad-Assembler there is source to include, in `src/mads`: see [its section](#mad-assembler-mads).

The font has to be in your machine's own format: see the next section.

### Graphics modes

The Atari, MSX and CoCo have several bitmap modes, and two libraries each. Both have the same functions
and headers, so you can start with one and link the other later:

| Machine | The basic library | The one with all modes |
|---|---|---|
| [Atari](#more-graphics-modes-on-the-atari) | `propfont-atari.lib`: GRAPHICS 8 | `propfont-atari-all.lib`: GRAPHICS 6, 7, 8, 14 and 15 |
| [MSX](#msx2) | `propfont-msx.lib`: SCREEN 2 and 4 | `propfont-msx-all.lib`: SCREEN 2, 4, 5, 6, 7 and 8 |
| [CoCo](#coco-3) | `libpropfont-coco.a`: PMODE 4 | `libpropfont-coco-all.a`: PMODE 4 and HSCREEN 1 to 4 |

The basic one is smaller. With the other, `pf_set_graphics` chooses the mode, as often as you
like, and `pf_set_colors` the colors:

```c
pf_init(screen);            /* starts in the basic library's mode */
pf_set_font(font);
pf_set_graphics(15);        /* the Atari's GRAPHICS 15 */
pf_set_colors(1, 0);        /* text, background */
pf_draw(20, 50, "In color");
```

They take the same fonts. The program still sets the machine's own mode, as with `_graphics(15 + 16)`.

<a id="custom-libraries"></a>
**For less memory**, build a library with only the modes you need. `TABLES` is optional, for [fewer
shift tables](#less-memory):

    make TARGET=atari MODES="8 15"         # build/propfont-atari-8-15.lib
    make TARGET=msx MODES="2 5" TABLES=2   # build/propfont-msx-2-5-2k.lib
    make TARGET=coco MODES="0 3"           # build/libpropfont-coco-0-3.a

These are the numbers that `pf_set_graphics` takes. If the basic mode isn't one of them, `pf_init`
starts in another, so call `pf_set_graphics` in any case.

## Preparing fonts

Get a font as a `.pf` file, then convert it if your machine needs it:

1. **Get a `.pf` font**, in one of a few ways:
   - Take one from [`fonts/proportional`](fonts/proportional/README.md): Helvetica, Times, New Century
     Schoolbook, Charter and Symbol from the X Window System, in 8 to 17 pixels, and Fuji Sans,
     a geometric sans in the manner of Futura
   - Take a fixed-width one from [`fonts/mono`](fonts/mono/README.md): Cherry, Departure Mono,
     and Courier from the X Window System
   - Take a machine's own characters, fixed-width or proportional, from [`fonts/system`](fonts/system/README.md)
   - Use the [web-based conversion tool](https://noahburney.xyz/propfont/)
   - `tools/macfont.py` extracts them from classic Mac bitmap font files. [See details](tools/README.md)
   - `tools/fixed2pf.py` makes them from fixed-width 8-bit fonts (ZX Spectrum, Atari, C64, CoCo, MSX,
     BBC Micro, Amstrad CPC or PC), by trimming the blank columns around each character. [See details](tools/README.md)
   - `tools/font2pf.py` renders them from TrueType and OpenType fonts, at the size you give in. [See details](tools/README.md)
   - `tools/bdf2pf.py` converts BDF bitmap fonts. [See details](tools/README.md#bdf2pfpy)
   - With `--fixed`, these four give all characters the same width. [See details](tools/README.md#fixed-width-fonts)
   - `tools/txt2pf.py` compiles fonts drawn in a text file. [See details](tools/README.md#txt2pfpy)
   - `tools/pfstyle.py` makes a bold, italic, underlined, struck through, outlined or dim font from any `.pf`. [See details](tools/README.md#pfstylepy)

2. **Convert it for your machine:**

   | Machine | Format | Command |
   |---|---|---|
   | Atari 8-bit | `.pf` | none, use it as it is |
   | C64 | `.pf`, in PETSCII order | `python3 tools/pfpet.py IN.pf OUT.pf` |
   | Apple II | `.pf7` | `python3 tools/pf7.py IN.pf OUT.pf7` |
   | MSX, ZX Spectrum, Coleco Adam, CoCo | `.pfc` | `python3 tools/pfcol.py IN.pf OUT.pfc` |

   The demos' make rules do this step themselves: give them the `.pf`.

3. **Put it in memory**, linked into your program or loaded from a file, and pass its
   address to `pf_set_font`.

**Without a font file**, use the machine's own characters, from C on any of the machines. Include this in
one `.c` file:

```c
#include "pf_system.h"

pf_system_init(PF_SYSTEM_PROPORTIONAL);
pf_set_font(pf_system_font);
```

`PF_SYSTEM_FIXED` instead gives them the machine's own spacing, and `PF_SYSTEM_SANS` is proportional with a plainer
`i`, `j` and `l`. On the Atari, C64, MSX and ZX Spectrum they are made from the ROM, so the program contains no font,
only a buffer for it. The characters of the Apple II, Adam and CoCo can't be read, so there the font is in the
program. [More about them](fonts/system/README.md#from-c)

[`tools/README.md`](tools/README.md) has all the options of the font tools, and
[`docs/font-format.md`](docs/font-format.md) describes the formats, for making fonts in
other ways.

## Using text styles

![Nine styles in Helvetica Condensed 10, each next to the plain text and in the Atari ROM's font, and a line that mixes them](docs/images/demo-atari-styles.png)

An optional style module makes faux bold and italic, underlined, struck through and outlined text
from the font you have. Include its header, `pf_style.h`, and link with the same library as always:

```c
#include "propfont.h"
#include "pf_style.h"

pf_set_font(font);
pf_set_style(PF_BOLD);
pf_draw_styled(8, 8, "Contents");
```

**Combine styles** by adding them: `pf_set_style(PF_BOLD + PF_ITALIC)`. A style stays set until
you change it, and `PF_PLAIN` turns it off. `pf_draw` always draws plain text, whatever the style.

**Mix styles in a line** by drawing it in pieces. Styles change the width of text, so measure with
`pf_styled_width`, not `pf_text_width`. This draws a piece and returns where the next one goes:

```c
static int put(int x, int y, unsigned char style, const char *text) {
    pf_set_style(style);
    pf_draw_styled(x, y, text);
    return x + pf_styled_width(text);
}

x = put(8, y, PF_PLAIN, "Styles can ");
x = put(x, y, PF_BOLD, "mix");
x = put(x, y, PF_PLAIN, " in a line: ");
x = put(x, y, PF_ITALIC, "emphasis,");
x = put(x, y, PF_PLAIN, " or ");
x = put(x, y, PF_UNDERLINE, "a link");
```

**Memory & Speed:** the module adds about 1.5K on the Atari, Apple II and C64, and 1.2K on the other
machines, however many styles you use. That is about as much as one more 11-row font. So if you
only need bold, a bold font takes about the same memory and draws 5 times as fast; for two or more
styles, the module is smaller. Programs that don't use it don't grow.

[`tools/pfstyle.py`](tools/README.md#pfstylepy) makes such a font from yours, in any of the styles, so that
you can draw it with plain `pf_draw`. It can also space the letters wider, with `--tracking`.

To see what the styles do to your font, as in the screenshot (narrow fonts fit best):

    make stylesdemo FONT=file.pf    # build/fontdemo-styles.xex, for any Atari

It is `demos/atari/stylesfont.c`. `demos/atari/styles.c` is a smaller example, with only the
ROM's characters. The functions are the same on every machine: see [Text styles](#text-styles)
in the reference.

## Wrapping text

![An italic paragraph with centered lines, and a text that goes on from one column to the next](docs/images/demo-atari-wrap.png)

An optional module, `pf_wrap.h`, breaks long text into lines. To fill a box, give its place, width,
height and the distance between lines (0 for the font's height):

```c
#include "propfont.h"
#include "pf_wrap.h"

rest = pf_draw_box(8, 50, 144, 100, 10, story);
if (rest)
    pf_draw_box(168, 50, 144, 100, 10, rest);     /* the next column, or page */
```

It draws the lines that fit, and returns the text that didn't, or 0 when all of it is drawn.

**To place lines yourself**, for example to center them, take them one by one with `pf_wrap`:

```c
static char line[64];

while (text = pf_wrap(line, sizeof line, text, 260)) {
    pf_draw(160 - pf_text_width(line) / 2, y, line);
    y += 10;
}
```

For styled text there are `pf_draw_box_styled` and `pf_wrap_styled`. A line has one style: to mix
them in a paragraph, wrap it in your program. `demos/atari/wrap.c` is the example in the picture.

### Drawing off screen

To show a whole text at once, draw it on a hidden screen with [`pf_set_screen`](#pf_set_screen),
then copy the lines it is on:

```c
static unsigned char hidden[7680];                /* Atari: 192 lines of 40 bytes */

pf_set_screen(hidden);
memset(hidden + 50 * 40, 0, 100 * 40);
pf_draw_box(8, 50, 300, 100, 10, story);
memcpy(screen + 50 * 40, hidden + 50 * 40, 100 * 40);
pf_set_screen(screen);
```

The text comes up faster, but the whole takes longer. On the Atari, 8 lines of text are drawn in
9.5 frames, and copied with `memcpy` in 2.5 more. Showing the hidden screen itself takes no copying.

- The hidden screen needs as much memory as the real one: 6-8K.
- Atari: any address will do for copying. Apple II: use the other hi-res page. C64: a multiple of
  8K. ZX Spectrum: only $C000. CoCo: any address.
- MSX and Adam: the screen is in video memory, with no room there for a second one with colors.

## API reference

The C functions, the same on every machine unless noted. The assembly routines have
the same names; how to call them is [below](#from-assembly).

- [Setup](#setup)
  - [`pf_init`](#pf_init): start up, and choose the screen
  - [`pf_set_screen`](#pf_set_screen): draw on another screen
  - [`pf_set_graphics`](#pf_set_graphics): choose the graphics mode (Atari, MSX and CoCo, in the library with all modes)
  - [`pf_set_stride`](#pf_set_stride): set the length of a screen line (Atari)
- [Fonts](#fonts)
  - [`pf_set_font`](#pf_set_font): choose the font
  - [`pf_from_charset`](#pf_from_charset): make a font from 8x8 characters (not on the Apple II or CoCo)
  - [`pf_from_full_charset`](#pf_from_full_charset): the same, from a whole 2K character set (MSX)
  - [`pf_from_intl_charset`](#pf_from_intl_charset): the same, from an international character set (Atari)
- [Drawing](#drawing)
  - [`pf_set_colors`](#pf_set_colors): set the colors (in the same library)
  - [`pf_draw`](#pf_draw): draw a string
  - [`pf_set_mode`](#pf_set_mode): set the drawing mode
  - [`pf_set_clip`](#pf_set_clip): set the clip rectangle
- [Measuring](#measuring)
  - [`pf_set_fixed`](#pf_set_fixed): measure and wrap faster in a fixed-width font
  - [`pf_text_width`](#pf_text_width): get the width of a string
  - [`pf_line`](#pf_line): get the address of a screen line (Atari, Apple II, C64 and CoCo)
- [Text styles](#text-styles) (optional)
  - [`pf_set_style`](#pf_set_style): choose bold, italic, underline, strikethrough or outline
  - [`pf_draw_styled`](#pf_draw_styled): draw a string in the style
  - [`pf_styled_width`](#pf_styled_width): get the width of a string in the style
- [Text wrapping](#text-wrapping) (optional)
  - [`pf_wrap`](#pf_wrap): get the next line of a text
  - [`pf_wrap_styled`](#pf_wrap_styled): the same, for text in the style
  - [`pf_draw_box`](#pf_draw_box): wrap a text and draw the lines that fit in a box
  - [`pf_draw_box_styled`](#pf_draw_box_styled): the same, in the style

### Setup

<a id="pf_init"></a>

```c
void pf_init(void *screen);
```

Call this first. It builds the shift tables and sets the screen to draw on, PF_COPY
mode, and a clip rectangle of the whole screen. Then set a font: until you do,
nothing is drawn.

| Machine | `screen` |
|---|---|
| Atari | the address of the screen memory, for example `(void *)PEEKW(88)` after GRAPHICS 8 |
| Apple II | `(void *)0x2000` or `(void *)0x4000`, the two hi-res pages |
| C64 | the address of the bitmap, a multiple of 8K, for example `(void *)0xA000` |
| MSX | `PF_SCREEN`, the pattern table in VRAM ($0000); $2000 also works |
| MSX2, SCREEN 5 to 8 | `PF_SCREEN`, page 0; or another page, such as `(void *)1` |
| Coleco Adam | `PF_SCREEN`, the pattern table in VRAM ($0000) |
| CoCo | the address given to `pmode(4, ...)`, for example `(void *)0x0E00` |
| ZX Spectrum | `PF_SCREEN` ($4000), or $C000 for a 128's second screen |

<a id="pf_set_screen"></a>

```c
void pf_set_screen(void *screen);
```

Draws on another screen from now on, for example a hidden page. The font, mode and
clip rectangle stay as they are, and it is much quicker than `pf_init`.

<a id="pf_set_graphics"></a>

```c
void pf_set_graphics(unsigned char mode);
```

*Only in the [library with all modes](#graphics-modes).* Draws in another of the machine's graphics
modes from now on:

| Machine | `mode` |
|---|---|
| Atari | the GRAPHICS number: 6, 7, 8, 14 or 15, also with 16 or 32 added |
| MSX | the SCREEN number: 2, 4, 5, 6, 7 or 8 |
| CoCo | 0 for PMODE 4, or the HSCREEN number: 1 to 4 |

Call it after `pf_init`. It sets the line length, and the clip rectangle to that mode's whole
screen. On the MSX and CoCo it also sets the colors to the mode's first ones. The font, the drawing mode, the style and the screen's
address stay. It doesn't change what the machine shows, and other numbers do nothing.

<a id="pf_set_stride"></a>

```c
void pf_set_stride(unsigned char bytes_per_line);
```

*Atari only.* Sets the length of a screen line, at most 48 bytes. `pf_init` sets 40, so call this
after it. It doesn't change the clip rectangle.

### Fonts

<a id="pf_set_font"></a>

```c
void pf_set_font(const void *font);
```

Chooses the font for drawing and measuring. Call it after `pf_init`. The font isn't
copied, so keep it in memory, unmoved, while you use it. It isn't checked either. It
must be in the machine's own format: `.pf` on the Atari and C64 (there in PETSCII order), `.pf7` on the Apple II,
`.pfc` on the MSX, ZX Spectrum, Adam and CoCo.

<a id="pf_from_charset"></a>

```c
void pf_from_charset(void *font, const void *charset);
```

*Not on the Apple II or CoCo.* Makes a proportional font from 8x8 characters: it trims the blank columns of each and
adds one on the right where there is room. `font` is a buffer of `PF_CHARSET_SIZE`
(868, or 1,687 on the C64) bytes for the result. It doesn't select the font: call `pf_set_font` next.

| Machine | `charset` |
|---|---|
| Atari | a 1K character set in the Atari's order; the ROM's is at $E000 |
| C64 | a character set with lowercase, in screen code order; the ROM's is at $D800. The font is in PETSCII order |
| MSX | characters 32-127, 768 bytes; the ROM's are at `*(unsigned char **)4 + 256` |
| ZX Spectrum | characters 32-127, 768 bytes; the ROM's are at $3D00 |
| Coleco Adam | characters 32-127, 768 bytes, for example z88dk's `font_8x8_coleco_adam_system` |

<a id="pf_from_full_charset"></a>

```c
void pf_from_full_charset(void *font, const void *charset);
```

*MSX only.* The same, from a whole character set of 2K, such as the ROM's at `*(unsigned char **)4`.
It makes characters 1-255, whatever the machine has there. `font` is a buffer of
`PF_FULL_CHARSET_SIZE` (2,299) bytes. See [International characters on the
MSX](#international-characters-on-the-msx).

<a id="pf_from_intl_charset"></a>

```c
void pf_from_intl_charset(void *font, const void *charset);
```

*Atari only.* The same, from a character set in the Atari's international encoding, such as the one in
the XL and XE ROM at $CC00. `font` is a buffer of `PF_INTL_CHARSET_SIZE` (1,156) bytes.
See [International characters](#international-characters).

### Drawing

<a id="pf_set_colors"></a>

```c
void pf_set_colors(unsigned char text, unsigned char background);
```

*Only in the [library with all modes](#graphics-modes).* Sets the colors to draw in, in these modes:

| Mode | Colors | At first |
|---|---|---|
| Atari, GRAPHICS 7 and 15 | 0-3 | 1 on 0 |
| MSX2, SCREEN 5 and 7 | 0-15 | 15 on 4 |
| MSX2, SCREEN 6 | 0-3 | 3 on 1 |
| MSX2, SCREEN 8 | 0-255 | 255 on 3 |
| CoCo 3, HSCREEN 1 and 4 | 0-3 | 1 on 0 |
| CoCo 3, HSCREEN 2 | 0-15 | 1 on 0 |

The drawing modes work in these two colors. PF_OR leaves the pixels around the text as they are, PF_ERASE
draws the text in the background's color, and PF_XOR changes each color into the other. Other
colors change too, but come back when you draw the same again. In the other graphics modes it does nothing.

<a id="pf_draw"></a>

```c
void pf_draw(int x, int y, const char *text);
```

Draws a string that ends with a 0. `x`, `y` is the top left corner of the first
character, in pixels; it can be negative or off the screen. Only what is inside the
clip rectangle is drawn. The text stays on one line, and characters that aren't in
the font are skipped, control characters included. (In a font made by
`pf_from_intl_charset`, `pf_from_full_charset` or `macfont.py --international`, codes
1-31 are characters.)

<a id="pf_set_mode"></a>

```c
void pf_set_mode(unsigned char mode);
```

Sets how text is combined with what is on the screen:

| Mode | Text pixels | Background pixels |
|---|---|---|
| `PF_OR` | set | kept |
| `PF_COPY` | set | cleared |
| `PF_INVERT` | cleared | set |
| `PF_XOR` | flipped | kept |
| `PF_ERASE` | cleared | kept |

The background is the box around the text: as wide as `pf_text_width` says, and as
high as the font. PF_COPY is the fastest. Drawing the same text twice with PF_XOR
restores the screen.

<a id="pf_set_clip"></a>

```c
void pf_set_clip(unsigned left, unsigned top, unsigned right, unsigned bottom);
```

Limits drawing to a rectangle, in pixels. `right` and `bottom` are just outside it, so
the whole screen is `pf_set_clip(0, 0, PF_SCREEN_WIDTH, PF_SCREEN_HEIGHT)`. It must lie
on the screen. An empty rectangle draws nothing. (On the Atari, Apple II, C64 and CoCo, `top` and
`bottom` are `unsigned char`.)

### Measuring

<a id="pf_text_width"></a>

```c
unsigned pf_text_width(const char *text);
```

Returns the width of a string in pixels, in the current font. To center text:

```c
pf_draw((PF_SCREEN_WIDTH - pf_text_width(text)) / 2, y, text);
```

Nothing is drawn by measuring, and the clip rectangle doesn't matter.

<a id="pf_set_fixed"></a>

```c
void pf_set_fixed(unsigned char fixed);
```

`pf_set_fixed(1)` says that all glyphs of the font have the same width, as in Cherry or
Departure Mono, but [not in every Courier](fonts/mono/README.md#courier). Then `pf_text_width` multiplies
the text's length by the width of the space, and [wrapping](#text-wrapping) counts characters, without
looking each one up. `pf_set_fixed(0)`, as after `pf_init`, is for all other fonts.

- It changes nothing about drawing: characters are as wide as the font says.
- It stays when you change the font, so call it again with 0 for a proportional one.
- Every character counts, so use only those that are in the font. Otherwise they are skipped.
- In a font without a space it does nothing.
- Measuring 40 characters takes about 710 cycles instead of 1,870 on the Atari, 1,280 T-states instead
  of 5,340 on the ZX Spectrum and 570 cycles instead of 2,650 on the CoCo. A few characters take
  a little longer than without it. Wrapping takes a quarter less time on the Atari, and about half
  as long on the others, but more for lines of only a few characters.

<a id="pf_line"></a>

```c
unsigned char *pf_line(unsigned char y);
```

*Atari, Apple II, C64 and CoCo.* Returns the address of a screen line, from 0, for drawing other things
yourself. On the C64, each byte of a line is 8 after the last.

### Text styles

![Plain, bold, italic, underlined, struck through, outlined and dim text, and four styles together, on the Atari](docs/images/styles-atari.png)

An optional module draws these from the current font. [Using text styles](#using-text-styles) shows
how. It has its own header, `pf_style.h` (`pf_style.inc` for assembly), next to `propfont.h`. It is
in the same library, but the linker only takes it into programs that call it: others stay the same
size.

<a id="pf_set_style"></a>
<a id="pf_draw_styled"></a>
<a id="pf_styled_width"></a>

```c
void pf_set_style(unsigned char style);
void pf_draw_styled(int x, int y, const char *text);
unsigned pf_styled_width(const char *text);
```

`pf_draw_styled` and `pf_styled_width` are `pf_draw` and `pf_text_width` in the style that
`pf_set_style` sets. The current font, drawing mode and clip rectangle apply as usual. Plain
`pf_draw` ignores the style. Styles can be added together:

| Style | |
|---|---|
| `PF_PLAIN` | none, as at the start |
| `PF_BOLD` | each glyph is drawn over itself 1 pixel to the right, and becomes 1 pixel wider |
| `PF_ITALIC` | rows move 1 pixel to the right for every 3 rows up from the bottom |
| `PF_UNDERLINE` | every other pixel of the font's last row. The dots of neighboring texts line up |
| `PF_STRIKE` | a line through the middle row (height / 2, from 0) |
| `PF_OUTLINE` | only the edge around each glyph: the glyph moved 1 pixel up, down, left and right, without the glyph itself. Each becomes 1 pixel wider |
| `PF_DIM` | every other pixel, as a checkerboard, for example for a menu item that can't be chosen. The dots line up with the screen's, whatever the text's position |

- The width and background of italic text include the pixels that its top leans to the right:
  a third of the height less one, 3 for an 11-row font. So text drawn after it doesn't cut it off.
- Outlined text is 1 pixel wider still, for its left edge. It has one more row above the font
  and one below, background included, so it starts at `y - 1` and keeps its baseline. Lines of it
  need a pixel or two more between them. In fonts of 15 and 16 rows there is no room for these
  rows, and the edge ends at the font's first and last.
- With other styles, bold comes before the outline, and lines and the lean after it. Dim
  takes pixels from all of them but the underline, which is dotted already.
- Dim suits bold or large text best: thin strokes lose half of their few pixels.
- Text with a style takes about 4 times as long to draw as plain text, bold
  about 5 times and an outline about 7 times. For a lot of it, a bold or italic font is quicker.
- Uses about 1.1K of code and 428 bytes of BSS on the Atari, Apple II and C64, 0.9K and 256 bytes
  on the others. It needs no more zero page.
- In assembly, the style is in A (B on the CoCo). The other two are called as `pf_draw` and
  `pf_text_width` are.

The tests of each machine draw random styled text too; with
`--styled`, as in `python3 tests/run.py --styled`, only that.

### Text wrapping

The optional module of [Wrapping text](#wrapping-text), with its own header, `pf_wrap.h`
(`pf_wrap.inc` for assembly). Programs that don't call it stay the same size, and only the
`_styled` functions bring in the style module.

<a id="pf_wrap"></a>
<a id="pf_wrap_styled"></a>

```c
const char *pf_wrap(char *line, unsigned char size, const char *text, unsigned width);
const char *pf_wrap_styled(char *line, unsigned char size, const char *text, unsigned width);
```

Copies the next line of `text`, as much as fits in `width` pixels, to `line`, a buffer of `size`
bytes (2-255). Returns where the rest starts, or 0 when there was nothing left.

- Lines break at spaces, which are dropped there, and at `'\n'`. Two of those make an empty line.
- A word that doesn't fit on a line of its own is split. A line always takes at least one character.
- Spaces at the start of the text or after a `'\n'` stay, as an indent.

<a id="pf_draw_box"></a>
<a id="pf_draw_box_styled"></a>

```c
const char *pf_draw_box(int x, int y, unsigned width, unsigned char height,
                        unsigned char spacing, const char *text);
const char *pf_draw_box_styled(int x, int y, unsigned width, unsigned char height,
                               unsigned char spacing, const char *text);
extern unsigned char pf_lines;
```

Wraps `text` and draws the lines that fit in the box, with a line height of `spacing` pixels
(0: the font's height).
Returns the rest of the text, or 0 when all of it is drawn. `pf_lines` is the number of lines it
took, so the next thing goes at `y + pf_lines * spacing`.

- The box's background isn't cleared: only the lines are drawn, in the current mode.
- A line has at most 127 characters. An outline takes a row more above and below the box.
- Wrapping takes about 154 cycles a character on the Atari, next to about 390 for drawing it.
- `pf_wrap` takes about 270 bytes, and `pf_draw_box` 100-160 more and a 128-byte buffer. The styled
  ones take 30-50 bytes each, and the style module.

`make test-wrap` compares both with a model, on all machines but the MSX, Adam (which share the
ZX Spectrum's code) and CoCo; for that, run `python3 tests/run_wrap.py coco`. The boxes are
not tested on the Apple II and C64, which share the Atari's code.

### From assembly

| Routine | Atari, Apple II, C64 (`src/cc65/propfont.inc`) | MSX, ZX Spectrum, Adam (`src/z88dk/propfont.inc`) |
|---|---|---|
| `pf_init` | `pf_ptr` = screen | HL = screen |
| `pf_set_screen` | `pf_ptr` = screen | HL = screen |
| `pf_set_stride` | A = bytes per line (Atari) | – |
| `pf_set_font` | `pf_ptr` = font | HL = font |
| `pf_from_charset` | `pf_ptr` = buffer, `pf_str` = character set (Atari, C64) | DE = buffer, HL = characters |
| `pf_from_intl_charset` | as `pf_from_charset` (Atari) | – |
| `pf_from_full_charset` | – | DE = buffer, HL = characters (MSX) |
| `pf_draw` | `pf_x`, `pf_y`, `pf_str` = text | DE = x, BC = y, HL = text |
| `pf_set_graphics` | A = mode (Atari) | A = mode (MSX) |
| `pf_set_colors` | A = text * 16 + background (Atari) | D = text, E = background (MSX) |
| `pf_set_mode` | A = mode | A = mode |
| `pf_set_clip` | the `pf_clip_` variables | the `pf_clip_` variables |
| `pf_set_fixed` | A = 1 or 0 | A = 1 or 0 |
| `pf_text_width` | `pf_str` = text; returns A (low), X (high) | HL = text; returns HL |
| `pf_line` | A = line; returns A (low), X (high) | – |

On the CoCo, see [its section](#coco). The Atari's routines are the same in cc65 and MADS.

- On the 6502, `pf_ptr`, `pf_str`, `pf_x` and `pf_y` are words in zero page. Every
  routine destroys A, X and Y. The parameters can change too, so set them for each call.
- On the Z80, routines destroy AF, BC, DE and HL, and keep IX, IY and the other
  register set. On the MSX, `pf_draw` enables interrupts.
- For the clip rectangle, store `pf_clip_l` and `pf_clip_r` (words), and `pf_clip_t` and
  `pf_clip_b` (bytes), then call `pf_set_clip`.

### Version

This is version 0.5.0. The API may still change before 1.0. Each header has it as
`PF_VERSION_MAJOR`, `PF_VERSION_MINOR` and `PF_VERSION_PATCH`, and in C also as the
string `PF_VERSION`. `make version` prints it, and checks that the headers agree.

## How it works

A string is drawn left to right. The unfinished screen byte of each row is kept
aside, so each screen byte is written once, when it is full. Glyph bytes are
shifted by table lookup. The row code is unrolled and entered at the font's
height. Clipping costs little: only the bytes at the left and right edges are
masked. A glyph wider than a screen byte is a chain of pieces, checked for only
when a glyph fills a byte.

In modes with 2, 4 or 8 bits a pixel, the same fonts are used: the finished bytes are looked up in
tables that widen them into the two colors.

There are three cores: `src/cc65/propfont.s` for the 6502, `src/z88dk/propfont.asm`
for the Z80 and `src/cmoc/propfont.asm` for the 6809, which shifts with `MUL` as well as
tables. For the first two, what depends on a machine's screen is in its `screen.inc`, in
`src/atari`, `src/apple2`, `src/c64`, `src/msx`, `src/zx` and `src/adam`. The demos are in `demos`, laid out the same
way. `src/mads` is the 6502 core again, for MADS.

## Limits

- Runs from RAM only (it modifies itself) and is not reentrant: don't draw from
  an interrupt while the main program may be drawing.
- Letters can't overlap (no kerning).
- Each extra 8 pixels of a glyph's width (7 on the Apple II) takes one of a font's
  255 glyph columns.
- The clip rectangle must lie on the screen.

## Atari 8-bit

![The Atari demo](docs/images/demo-atari.png)

    make fontdemo FONT=file.pf   # build/fontdemo.xex; build/demo.xex uses the ROM's font
    make sizesdemo FONTS="a.pf b.pf"   # a line in each font, up to 16 rows (22K in all)
    make stylesdemo FONT=file.pf       # the text styles in a font, next to plain text
    make test                    # 576 random drawings in sim65

    cl65 -t atari -I src/cc65 ... program.c build/propfont-atari.lib

See `demos/atari/hello.c` for C and `demos/atari/demo.s` for assembly.

- GRAPHICS 8 takes 8K at the top of memory, where cc65 puts its stack: link with
  `-Wl -D,__RESERVED_MEMORY__=0x2000`.
- `pf_from_charset` makes a proportional font from any 1K character set, such as
  the ROM's at $E000.
- For other line lengths than 40 bytes, up to 48, call `pf_set_stride` after
  `pf_init`.
- For GRAPHICS 15 in color, and others, see [below](#more-graphics-modes-on-the-atari).
- Uses 90 bytes of zero page, about 2.7K of code and tables, and about 4.5K of
  BSS, most of it shift tables. There are versions with [fewer tables](#less-memory).

### More graphics modes on the Atari

![GRAPHICS 15 in color: the same line in three colors, text on colored backgrounds, bold and underlined text, wrapped text in a panel, transparent text over an orange band and an inverted line](docs/images/demo-atari-color.png)

    make TARGET=atari-all        # build/propfont-atari-all.lib
    make colordemo               # build/color.xex, in GRAPHICS 15
    make test-modes              # random drawings in all modes, in sim65

`propfont-atari-all.lib` draws in these, without a text window (add 16 to the number):

| GRAPHICS | Pixels | Colors | Bytes a line |
|---|---|---|---|
| 6 | 160x96 | 2 | 20 |
| 7 | 160x96 | 4 | 40 |
| 8 | 320x192 | 2 | 40 |
| 14 | 160x192 | 2 | 20 |
| 15 | 160x192 | 4 | 40 |

```c
_graphics(15 + 16);
pf_init((void *)PEEKW(88));
pf_set_graphics(15);
pf_set_font(font);
pf_set_colors(1, 0);                /* text, background: any of the 4 colors */
pf_draw(20, 50, "Color 1, from pixel 20");
```

- **Mixed screens:** if your display list has lines of both GRAPHICS 8 and 15, call `pf_set_graphics`
  before drawing in each part. Both have 40 bytes a line, so `pf_set_screen` can stay the same;
  set the clip rectangle to each part's lines.
- **Memory:** 2.6K more code than the basic library and 1K more BSS, and 3 more bytes of zero page. With
  [only GRAPHICS 7 and 15](#custom-libraries), it is 1.6K more code.
- Pixels are twice as wide as in GRAPHICS 8 in the others, so narrow fonts look best. Small italics are hard to read.
- `pf_set_colors` takes about 1.7 ms.
- In [MADS](#mad-assembler-mads), write `PF_ALL = 1` before the `icl`, or `PF_GR15 = 1` for only GRAPHICS 7 and 15.

Cycles a character, for a 9-row font:

| | PF_COPY | PF_INVERT | PF_OR | PF_XOR | PF_ERASE |
|---|---|---|---|---|---|
| GRAPHICS 15 | 513 | 535 | 660 | 647 | 659 |
| GRAPHICS 8 | 393 | 404 | 421 | 421 | 432 |
| GRAPHICS 8, basic library | 391 | 401 | 418 | 418 | 429 |

### Less memory

The shift tables take 4K. On all but the Apple II and CoCo there are also versions with half of them,
and with none. The [CoCo](#coco-without-tables) has one with none. Link another library, and nothing else changes:

| Library | Shift tables | Memory saved | Cycles a character | |
|---|---|---|---|---|
| `propfont-atari.lib` | 4K | – | 388 | |
| `propfont-atari-2k.lib` | 2K | 2.0K | 422 | 9% slower |
| `propfont-atari-0k.lib` | none | 4.1K | 601 | 55% slower |

These are for PF_COPY and the 9-row font of `make test`. With 2K, a table has each byte rotated, and
masks take the two halves apart. With none, code rotates it, and skips a glyph's empty rows. That
test font has few of those: with seven converted fonts, no tables was 26-38% slower.

On the Z80, for the same font on the Spectrum:

| Library | Shift tables | Work RAM | T-states a character | |
|---|---|---|---|---|
| `propfont-zx.lib` | 4K | 5K | 997 | |
| `propfont-zx-2k.lib` | 2K | 3K | 1,131 | 13% slower |
| `propfont-zx-0k.lib` | none | 1K | 1,536 | 54% slower |

The other machines' are named the same way: `c64`, `msx` and `adam` in place of `atari` or `zx`. The
libraries with all graphics modes have all the tables: for fewer, [build your own](#custom-libraries). A
program that defines `PF_WORK` needs only that much room there. In MADS, define `PF_TABLES` as 2 or 0
before the `icl`. The Apple II's tables are already small, at 1.75K.

<a id="coco-without-tables"></a>
The CoCo's are 1.75K too, and only for glyphs that end inside a screen byte: the rest are shifted with
`MUL`. `libpropfont-coco-0k.a` uses that for all of them, and is just 3-6% slower: 403 cycles a
character instead of 387, for the same font. Link it with `-lpropfont-coco-0k`.

    make TARGET=atari                      # only the usual library
    make build/propfont-atari-2k.lib       # only this one; make builds them all
    make test-tables                       # the tests, on the versions with fewer tables

### Mad-Assembler (MADS)

`src/mads` has the whole library as source for [MADS](https://github.com/tebe6502/Mad-Assembler),
for the XL and XE (and the 400 and 800). There is nothing to build or link: include the files you
need.

```
        mwa #font pf_ptr        ; a font from the ROM's characters
        mwa #$E000 pf_str
        jsr pf_from_charset
        mwa $58 pf_ptr          ; the screen, after GRAPHICS 8
        jsr pf_init
        mwa #font pf_ptr
        jsr pf_set_font

        mwa #20 pf_x
        mwa #92 pf_y
        mwa #text pf_str
        jsr pf_draw
        jmp *

text    .by 'Hello from MADS!' 0

        icl 'propfont.asm'
        icl 'pf_charset.asm'
font    .ds PF_CHARSET_SIZE     ; or, with a font file: font ins 'file.pf'
```

| File | |
|---|---|
| `propfont.asm` | the library. Include it first |
| `pf_charset.asm` | `pf_from_charset` and `pf_from_intl_charset` |
| `pf_style.asm` | [text styles](#text-styles) |
| `pf_wrap.asm` | [`pf_wrap`](#pf_wrap), and `pf_wrap_styled` if `pf_style.asm` is there |
| `pf_box.asm` | [`pf_draw_box`](#pf_draw_box), and `pf_draw_box_styled` if `pf_style.asm` is there. Needs `pf_wrap.asm` |

Routines, parameters and fonts are those of the cc65 version: see [From assembly](#from-assembly)
and the comments at the top of each file.

- **Write text in single quotes, or with `.by` or `dta c`.** In MADS, `.byte "text"` makes screen
  codes, not ATASCII.
- Uses 86 bytes of zero page, $80-$D5. For another place, define `PF_ZP` before the `icl`.
- Uses about 2.5K for the code and 4.2K for tables and variables, which go right after the code (up
  to 255 bytes more, to align them). Define `PF_BSS` to put them elsewhere, best at a page
  boundary. With all the files, it is 4.3K and 4.8K. For [less](#less-memory), define `PF_TABLES`.
- For [more graphics modes](#more-graphics-modes-on-the-atari), define `PF_ALL`. That takes 3 more bytes of zero page.
- Everything but the `pf_` and `PF_` names is in `.local` blocks, out of the way of your labels.

`demos/mads/hello.asm` is the program above, and `demos/mads/wrap.asm` has wrapped and styled text:

    make madsdemo     # build/mads/hello.xex and wrap.xex
    make test-mads    # the Atari's tests, on this version

Add `MADS=path/to/mads` if it is not on `PATH`. The tests also need cc65. Tested with MADS 2.1.7.

### International characters

![Accented text in five languages on the Atari, in Helvetica Condensed](docs/images/demo-atari-intl.png)

The XL and XE have a second character set, with accented letters in place of the
graphics characters. To draw text in that encoding, use a font that has them. This makes
one from the ROM's set:

```c
static unsigned char font[PF_INTL_CHARSET_SIZE];

pf_init((void *)PEEKW(88));                     /* after GRAPHICS 8 */
pf_from_intl_charset(font, (void *)0xCC00);
pf_set_font(font);
pf_draw(16, 20, "Espa\x16ol");                  /* Español */
```

The 400 and 800 don't have that set in ROM, but any 1K character set in the same order
works. To use a Mac font instead, convert it with `--international`, put it in memory
and pass it to `pf_set_font`:


    python3 tools/macfont.py --propfont --international -o build/intl Geneva

The screenshot is `demos/atari/intl.c` in Helvetica Condensed 10, converted that way:

    make intldemo FONT=file.pf    # build/fontdemo-intl.xex, for any Atari

`make` also builds it with the ROM's characters, as `build/intl.xex`, for an XL or XE.

The codes that differ from ASCII, in hexadecimal:

| | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | A | B | C | D | E | F |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **0x** | á* | ù | Ñ | É | ç | ô | ò | ì | £ | ï | ü | ä | Ö | ú | ó | ö |
| **1x** | Ü | â | û | î | é | è | ñ | ê | å | à | Å | | | | | |

$60 is ¡ and $7B is Ä. The set has no í, Á or ¿, among others.

\* **Write á as $80, not 0**, because 0 ends a string. If your text comes from elsewhere,
change its 0 bytes to $80 before you add the ending 0. Other codes above $80 (inverse
video) are skipped, as always.

In C, `"caf\x14"` is café. A hexadecimal escape takes every hexadecimal digit that
follows, so split the string if the next letter is one: `"\x14" "cole"`.

### Speed

A character of a 9-row font takes about 380-420 cycles with the screen off,
clipping and edge masks included. Compared with other ways to draw text, in
characters a second on an NTSC 800XL with the screen on, in Altirra:

| Renderer | Chars/sec | propfont's speed relative to it |
|---|---|---|
| GEOS | ~260 | ~11x faster |
| Mode 0, OS `E:`, one call per character | 490 | 6x faster |
| The Newsroom | ~540 | ~5.5x faster |
| Mode 0, OS `E:`, scrolling | 570 | 5x faster |
| Mode 0, OS `E:`, a line per call | 720 | 4x faster |
| GOS, plain text | ~920 | ~3x faster |
| **propfont** | **~3,000** | – |
| Mode 0, direct to screen memory, converting ATASCII | 41,000 | 14x slower |
| Mode 0, direct copy of ready-made screen codes | 61,500 | 20x slower |

propfont is timed by its demo, with an 8-row font. The GEOS, Newsroom and GOS
figures are estimates from measured CPU cycles per character; Newsroom and GOS
used their own fonts and text.

## Apple II

![The Apple II demo](docs/images/demo-apple2.png)

    make apple2demo FONT=file.pf    # build/fontdemo-apple2.a2s, for a ProDOS disk
    make test-apple2                # 288 random drawings in sim65

    cl65 -t apple2 -C src/apple2/propfont.cfg --start-addr 0x4000 -I src/cc65 ... program.c build/propfont-apple2.lib

It works on any Apple II with 48K. The interface is the Atari's, without
`pf_set_stride` and `pf_from_charset`. See `demos/apple2/demo.c`.

- The screen has 7 pixels in a byte, the leftmost in bit 0, so fonts are converted
  by `tools/pf7.py`.
- Uses 86 bytes of zero page, 2.6K of code and tables in RAM, and 2.1K of BSS. cc65
  gives C programs only 26 bytes of zero page: `propfont.cfg` adds $9A-$FF, so don't
  return to BASIC.
- Starting at $4000 keeps clear of the first hi-res page.
- PF_COPY and PF_INVERT clear bit 7, the color bit, of the bytes they write; the
  other modes keep it.
- Double hi-res is not supported.

Cycles a character, and characters a second at 1.0205 MHz:

| Mode | Rows | Cycles | Chars/sec |
|---|---|---|---|
| PF_COPY | 8 | 383 | 2,670 |
| PF_COPY | 9 | 412 | 2,480 |
| PF_COPY | 11 | 470 | 2,170 |
| PF_COPY | 16 | 614 | 1,660 |
| PF_INVERT | 9 | 425 | 2,400 |
| PF_OR, PF_XOR | 9 | 445 | 2,290 |
| PF_ERASE | 9 | 458 | 2,230 |
| PF_COPY, 12-pixel glyphs | 9 | 897 | 1,140 |

These are counted in sim65 by `make test-apple2`, with the Atari test's glyph
widths and text; they include about 38 cycles a character for measuring the text, but
not the fixed cost of a string. For the same 9-row font the Atari takes 384
cycles in PF_COPY: 7-pixel bytes fill up more often. The Apple's screen takes no
cycles from the CPU.

The demo times itself by the vertical blank, so only on a IIe. It has not been
timed on a real machine.

## Commodore 64

![The C64 demo](docs/images/demo-c64.png)

    make c64demo FONT=file.pf    # build/fontdemo-c64.prg
    make build/hello-c64.prg     # the smallest program, with the ROM's characters
    make test-c64                # 288 random drawings in sim65

    cl65 -t c64 -C src/c64/propfont.cfg -I src/cc65 ... program.c build/propfont-c64.lib

It draws in the VIC-II's bitmap mode, 320x200. The interface is the Atari's, without
`pf_set_stride`. See `demos/c64/hello.c`, which also sets up the screen.

- Fonts are `.pf` files in PETSCII order, converted by `tools/pfpet.py`, because cc65 makes
  C64 strings PETSCII. So strings, the keyboard and PETSCII files need no translation. Such
  a font has 187 characters, from $A4 through 255 and on to $5E. It is about twice the size,
  and draws about 1% slower.
- To avoid that, use an ordinary `.pf` font and ASCII strings: include
  `<ascii_charmap.h>` after the other system headers, or in assembly
  `.include "ascii_charmap.inc"`.
- Capitals are at $C1-$DA, where cc65 has them. Their other codes, $61-$7A, are skipped.
- `pf_from_charset` makes a font from the ROM's characters at $D800, or from any set with
  lowercase in the same order. It has the graphics characters too, so `_` and `|` work, but
  ``\ ` { } ~`` come out as the graphics that the C64 has at their codes, and `^` as an
  up arrow. The ROM is read with interrupts off, for one character at a time.
- Uses 90 bytes of zero page, about 2.9K of code and tables, and 4.7K of BSS, or
  [less](#less-memory). cc65 gives C
  programs only 26 bytes of zero page: `propfont.cfg` adds $1C-$8F, which are BASIC's, so
  don't return to BASIC.
- `propfont.cfg` ends the program at $8C00, for colors there and the bitmap at $A000. For
  another place, link with `-Wl -D,__HIMEM__=0xD000` or the like.
- A bitmap at $E000 is under the KERNAL's ROM: turn that off, and interrupts, before you
  draw. Only PF_COPY and PF_INVERT away from the edges don't read the screen.
- The colors are left alone. Multicolor mode is not supported.

Cycles a character, and characters a second at 1.0227 MHz (NTSC):

| Mode | Rows | Cycles | Chars/sec |
|---|---|---|---|
| PF_COPY | 8 | 368 | 2,780 |
| PF_COPY | 9 | 395 | 2,590 |
| PF_COPY | 11 | 448 | 2,290 |
| PF_COPY | 16 | 580 | 1,760 |
| PF_INVERT | 9 | 406 | 2,520 |
| PF_OR, PF_XOR | 9 | 424 | 2,410 |
| PF_ERASE | 9 | 435 | 2,350 |
| PF_COPY, 12-pixel glyphs | 9 | 851 | 1,200 |

These are counted in sim65 by `make test-c64`, as for the Apple II. They leave out the
screen, which takes about 6% of the CPU's cycles, and interrupts. The font is in ASCII order.

### Compared with GEOS

GEOS's `PutString` and propfont, drawing the same text in the same font, in characters a
second:

| Renderer | 11-row font | GEOS's own 9-row font (BSW) |
|---|---|---|
| GEOS 1.0 | 217 | 245 |
| GEOS 2.0 | 201 | 227 |
| **propfont** | **2,330** | **2,560** |
| propfont's speed relative to them | 11-12x | 10-11x |

Each draws eight screens of lines of 50 and 51 characters, in plain text over its
background (PF_COPY), only to the visible screen. They are timed by the CIA's timers in
VICE, on an NTSC C64 with the screen and interrupts on. propfont's fonts are in ASCII order, as
GEOS's are. GEOS 1.0 is the original disk,
from its desktop. GEOS 2.0 is Maciej Witkowiak's reassembled source (2002), which has
small optimizations over the original, so the original may differ a little.

GEOS does more for each character: it checks margins and styles, and can draw to a second
buffer.

None of this has been run on a real machine.

## MSX, ZX Spectrum and Coleco Adam

    zcc +msx -Isrc/z88dk -Lbuild -lpropfont-msx -create-app ... program.c
    zcc +zx  -Isrc/z88dk -Lbuild -lpropfont-zx  -create-app ... program.c
    zcc +coleco -subtype=adam -Isrc/z88dk -Lbuild -lpropfont-adam -create-app ... program.c

They share their interface. See `demos/z88dk/hello.c`, which works on all three (on the
MSX and Spectrum with sccz80 or zsdcc). From assembly, see `src/z88dk/propfont.inc` and
`demos/z88dk/demo.asm`; assemble with `-D__MSX__`,
`-D__SPECTRUM__` or `-D__ADAM__`.

- Fonts are converted by `tools/pfcol.py`.
- `pf_from_charset` makes a proportional font from 8x8 characters 32-127, such as
  the ROM's.
- `pf_init` takes the screen's address, `PF_SCREEN`. There is no `pf_line` or
  `pf_set_stride`.
- Uses about 2K of RAM for the code, plus 5K for tables. The library reserves the
  5K (up to 255 bytes more, to align it) unless you define `PF_WORK`. There are versions
  with [fewer tables](#less-memory).
- The code modifies itself, so it must run from RAM. `zcc +msx -subtype=rom` runs it from ROM, which
  doesn't work. For an MSX cartridge, use [SDCC](#sdcc), or copy the program to RAM as `demos/msx/rom.asm` does.
- Attributes and colors are left alone, except in the MSX2's [SCREEN 5 to 8](#msx2).

### MSX

![The MSX demo](docs/images/demo-msx.png)

    make msxdemo FONT=file.pf    # build/fontdemo-msx.rom, a 16K cartridge
    make test-msx                # 480 random drawings in openMSX

This is the main MSX library, for SCREEN 2 on any MSX and SCREEN 4 on an MSX2, which has the same
patterns. It takes the least memory, and PF_COPY is about twice as fast as in the MSX2's
[SCREEN 5 to 8](#msx2), which need the library with all modes. PF_COPY and PF_INVERT write straight to the VDP:
about 2,600 characters a second for a wider 11-row font (8,000 on a turboR's R800,
which the demo switches on). The other modes read the screen first and run at about
half that speed.

### SDCC

    make TARGET=sdcc-msx         # build/propfont-sdcc-msx.lib, or sdcc-zx for the Spectrum
    make sdccdemo                # build/hello-sdcc.rom, an MSX cartridge
    make test-sdcc               # random drawings from C, on both machines

    sdcc -mz80 -D__MSX__ -Isrc/z88dk ... program.rel build/propfont-sdcc-msx.lib

These are for SDCC on its own, and for libraries that use it, such as [MSXgl](#msxgl). (z88dk's
own version of SDCC, `zcc -compiler=sdcc`, takes z88dk's libraries above.) They are the same code,
converted by `tools/sdcclib.py`, with the same headers: define `__MSX__` or `__SPECTRUM__`. It takes
z88dk to build them, but not to use them. Tested with SDCC 4.6.0.

- **Cartridges** need nothing special. The library's code is in the area `_INITIALIZED`, which
  startup code copies to RAM, as it does for variables. If you write your own, it has to do that:
  see `demos/sdcc/crt0.s`.
- **RAM:** about 2K for the code and 5.4K for tables and buffers, and the code takes 2K of ROM too. For less, link
  the library with [fewer tables](#less-memory), such as `propfont-sdcc-msx-0k.lib`.
- **To place the tables yourself**, define `pf_work`: 5K at a multiple of 256, as in
  `__at(0xC800) unsigned char pf_work[5120];` (3K with the `-2k` library, 1K with `-0k`).
- **Fonts:** in an `.s` file, `_font::` and then `.incbin "font.pfc"`.

#### MSXgl

In `project_config.js`, add the library's path:

```js
AddLibs = [ "path/to/propfont-sdcc-msx.lib" ];
```

In the program, define `__MSX__` before including `propfont.h`. MSXgl's `VDP_SetMode` doesn't
prepare SCREEN 2 for drawing by pixels, so do that first:

```c
VDP_SetMode(VDP_MODE_SCREEN2);
VDP_FillVRAM_16K(0x00, 0x0000, 0x1800);     /* clear the patterns */
for (u16 i = 0; i < 768; ++i)               /* each cell its own pattern */
    VDP_Poke_16K((u8)i, 0x1800 + i);
VDP_FillVRAM_16K(0xF4, 0x2000, 0x1800);     /* white on blue */
VDP_Poke_16K(208, 0x1B00);                  /* no sprites */
pf_init(PF_SCREEN);
```

For [SCREEN 5 to 8](#msx2), link `propfont-sdcc-msx-all.lib`. They need no such preparation: for example, call
`VDP_SetMode(VDP_MODE_SCREEN5)`, clear the screen, `pf_init(PF_SCREEN)` and `pf_set_graphics(5)`.

- `Print_SetTextFont` puts its characters in the same patterns, so don't use it on the same part of
  the screen.
- `pf_draw` enables interrupts, and an interrupt handler that uses VRAM would spoil the drawing.

### MSX2

    make TARGET=msx-all          # build/propfont-msx-all.lib, or sdcc-msx-all for SDCC
    make test-msx2               # random drawings in openMSX, in all of them

`propfont-msx-all.lib` draws in SCREEN 5 to 8 as well as 2 and 4:

```c
pf_init(PF_SCREEN);                 /* page 0 */
pf_set_graphics(5);
pf_set_colors(15, 4);               /* text, background */
pf_set_font(font);
pf_draw(8, 8, "White on blue");
```

| SCREEN | Pixels | Colors | At first | Pages | Tables for the colors |
|---|---|---|---|---|---|
| 2, 4 | 256x192 | the color table's | – | – | – |
| 5 | 256x212 | 0-15 | 15 on 4 | 0-3 | 2K |
| 6 | 512x212 | 0-3 | 3 on 1 | 0-3 | 1K |
| 7 | 512x212 | 0-15 | 15 on 4 | 0-1 | 2K |
| 8 | 256x212 | 0-255 | 255 on 3 | 0-1 | 256 bytes |

<img src="docs/images/demo-msx-screen5.png" width="32%" alt="An MSXgl program in SCREEN 5: wrapped text, transparent text over panels and colored bars, text styles and colors"> <img src="docs/images/demo-msx-screen7.png" width="32%" alt="The same in SCREEN 7, with narrower pixels and more room"> <img src="docs/images/demo-msx-screen8.png" width="32%" alt="The same in SCREEN 8, over a bar of 240 colors">

*SCREEN 5, 7 and 8, from MSXgl programs*

- **Memory:** 8.5K for the code and 7K for tables, against 1.9K and 5K for the basic library. SCREEN 2 is about 4%
  slower than there. A 32K cartridge has only 13K of RAM for everything, so with styles and wrapping too,
  [build a library](#custom-libraries) with only your modes, and with fewer shift tables.
- `pf_set_colors` takes 7 ms in SCREEN 5 and 7, 6 ms in 6, and 1 ms in 8. `pf_set_graphics` takes 16 ms in SCREEN 5 and 7,
  12 ms in 6, 2 ms in 8, and under 1 ms in 2 and 4.
- `pf_init` and `pf_set_screen` take a page, so you can draw on a hidden one.
- Pixels in SCREEN 6 and 7 are half as wide, so text looks narrow there. Wide or bold fonts look best.
- The program sets the mode. Finish any VDP command that draws in the same place first. Afterwards
  register 14 is 0, as the BIOS expects.

In characters a second, on a Panasonic FS-A1WSX in openMSX:

| SCREEN | ROM's characters, 8 rows: PF_COPY | PF_OR | PF_XOR | Narrow 11-row font: PF_COPY | PF_OR |
|---|---|---|---|---|---|
| 5 | 1,300 | 1,040 | 1,080 | 1,190 | 1,000 |
| 6 | 1,560 | 1,290 | 1,320 | 1,420 | 1,230 |
| 7 | 1,390 | 1,090 | 1,140 | 1,260 | 1,050 |
| 8 | 1,120 | 1,260 | 750 | 1,050 | 1,160 |

### International characters on the MSX

![Accented text in six languages on the MSX, in Helvetica Condensed](docs/images/demo-msx-intl.png)

The MSX's international character set has the accented letters of most Western European
languages, and propfont can draw them all: ä, ç, é, ñ, õ, ß, ¿ and so on. The only thing
you need is a font that has them. This makes one from the ROM's characters:

```c
static unsigned char font[PF_FULL_CHARSET_SIZE];

msx_set_mode(mode_2);
pf_from_full_charset(font, *(unsigned char **)4);
pf_init(PF_SCREEN);
pf_set_font(font);
pf_draw(8, 8, "Espa\xA4ol, fran\x87" "ais, portugu\x88s");   /* Español, français, português */
```

(`pf_from_charset` and plain `macfont.py --propfont` make ASCII fonts, which skip accented
letters.) To use a Mac font, convert it with `--msx`, then with `pfcol.py`:

    python3 tools/macfont.py --propfont --msx international -o build/intl Geneva
    python3 tools/pfcol.py build/intl/Geneva-9.pf geneva9.pfc

The codes from $80, in hexadecimal, as far as Mac fonts have them; $20-$7E are ASCII:

| | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | A | B | C | D | E | F |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **8x** | Ç | ü | é | â | ä | à | å | ç | ê | ë | è | ï | î | ì | Ä | Å |
| **9x** | É | æ | Æ | ô | ö | ò | û | ù | ÿ | Ö | Ü | ¢ | £ | ¥ |  | ƒ |
| **Ax** | á | í | ó | ú | ñ | Ñ | ª | º | ¿ |  | ¬ |  |  | ¡ | « | » |
| **Bx** | Ã | ã |  |  | Õ | õ |  |  |  |  |  |  | ◇ | ‰ | ¶ | § |
| **Ex** |  | ß |  | π | Σ |  | µ |  |  |  | Ω |  | ∞ |  |  |  |
| **Fx** |  | ± | ≥ | ≤ |  |  | ÷ | ≈ | ° |  | · | √ |  |  |  |  |

$D8 is Δ and $D9 is ‡. In C, split a string after an escape if the next letter is a
hexadecimal digit, as in `"fran\x87" "ais"`.

**Other countries' machines** have other characters at these codes:

| Machine | From its ROM | From a Mac font |
|---|---|---|
| International | yes | `--msx international` |
| Brazilian | yes | `--msx brazilian` |
| Russian | yes | `--msx russian`, from a Cyrillic font |
| Japanese | yes, with kana | no |
| Korean | the single characters; putting syllables together from them is up to you | no |
| Arabic | no: its letters join, and trimming separates them | no |

`pf_from_full_charset` always takes the set of the machine it runs on. A converted font
brings its own characters, so it looks the same on any MSX.

- **Brazilian** differs from the international set at $84 Á, $86 ¨, $89 Í, $8A Ó, $8B Ú,
  $8C Â, $8D Ê, $8E Ô and $8F À. Some early machines, such as the first Gradiente
  Expert, have yet another set.
- **Russian** letters are in the order of KOI8-R, from $C0, so `iconv -t KOI8-R` converts
  text. There is no Ъ, as $FF is the cursor, and no ё or Ё:

| | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | A | B | C | D | E | F |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Cx** | ю | а | б | ц | д | е | ф | г | х | и | й | к | л | м | н | о |
| **Dx** | п | я | р | с | т | у | ж | в | ь | ы | з | ш | э | щ | ч | ъ |
| **Ex** | Ю | А | Б | Ц | Д | Е | Ф | Г | Х | И | Й | К | Л | М | Н | О |
| **Fx** | П | Я | Р | С | Т | У | Ж | В | Ь | Ы | З | Ш | Э | Щ | Ч |  |

![Russian text on the MSX, in Helvetica Cyrillic](docs/images/demo-msx-russian.png)

The screenshots are `demos/msx/intl.asm`, a cartridge that shows any of the three sets:

    make msxintldemo                                 # the ROM's characters, international text
    make msxintldemo CHARSET=russian FONT=file.pf    # build/fontdemo-msx-russian.rom

### ZX Spectrum

![The ZX Spectrum demo](docs/images/demo-zx.png)

    make zxdemo FONT=file.pf     # build/fontdemo-zx.tap
    make test-zx                 # 480 random drawings in z88dk-ticks

Every mode draws straight to the screen, at nearly the same speed. Keep the code
and its tables above $8000: memory below that is slowed down by the display. The
ROM's characters are at $3D00.

Counted in z88dk-ticks, for a 3.5 MHz Z80 without that slowdown:

| Mode | Rows | T-states | Chars/sec |
|---|---|---|---|
| PF_COPY | 8 | 887 | 3,950 |
| PF_COPY | 9 | 997 | 3,510 |
| PF_COPY | 11 | 1,140 | 3,070 |
| PF_COPY | 16 | 1,499 | 2,340 |
| PF_INVERT | 9 | 1,021 | 3,430 |
| PF_OR, PF_XOR | 9 | 1,033 | 3,390 |
| PF_ERASE | 9 | 1,057 | 3,310 |

### Coleco Adam

![The Coleco Adam demo](docs/images/demo-adam.png)

    make adamdemo FONT=file.pf   # build/fontdemo-adam.ddp, a tape image that boots
    make test-adam               # 480 random drawings in openMSX

The Adam has the MSX's video chip, so it draws the same way and at the same speed:
PF_COPY and PF_INVERT go straight to the VDP, and the other modes read the screen first.
z88dk has set up the graphics mode when `main` starts. There is no version for the
ColecoVision alone: 1K of RAM is too little.

The VDP's interrupt is the NMI here, which can't be turned off. While it sets addresses,
the library asks z88dk's NMI handler not to read the VDP's status, for one 8-pixel strip
at a time, so no frames are lost. If you replace that handler, it must leave the status
alone while bit 7 of `__vdp_enable_status` is set. A handler that uses the VDP's memory
itself would spoil the drawing, as on the MSX.

The demo's speed is from openMSX, set up as an Adam, with a wait state for every opcode
as on the ColecoVision. It has not been run on a real machine.

## CoCo

![The CoCo demo](docs/images/demo-coco.png)

    make TARGET=coco             # build/libpropfont-coco.a
    make cocodemo FONT=file.pf   # build/fontdemo-coco.bin, for LOADM and EXEC
    make test-coco               # 480 random drawings in XRoar

    cmoc -Isrc/cmoc ... program.c -Lbuild -lpropfont-coco

It draws in PMODE 4:

```c
#define SCREEN ((unsigned char *)0x0E00)

initCoCoSupport();
pmode(4, SCREEN);
pcls(0);
screen(1, 1);
pf_init(SCREEN);
pf_set_font(font);
pf_draw(8, 8, "Hello");
```

- Fonts are converted by `tools/pfcol.py`. `demos/coco/demo_font.asm` shows how to link one in.
- There is no `pf_from_charset`: the CoCo 1 and 2 have no characters in ROM that a program
  can read.
- Uses about 3.5K for the code, and 2.3K of RAM for tables and variables, or 1.75K less
  [without the tables](#coco-without-tables).
- The code has absolute addresses, so don't load the program with an offset (`LOADM"X",n`).
- From assembly, include `src/cmoc/propfont.inc` and assemble with
  `lwasm --format=obj`. Parameters are in registers: for `pf_draw`, D = x, Y = y and
  X = text, and for `pf_set_fixed`, B = 1 or 0. Routines keep Y, U, S and DP.
- `pf_draw` uses its own direct page with interrupts on. BASIC's interrupt handlers set DP
  themselves; if you write your own, it must not count on DP being 0.

Measured in XRoar, on a CoCo 2 with the screen on, which takes no cycles from the CPU:

| Mode | Rows | Cycles | Chars/sec |
|---|---|---|---|
| PF_COPY | 8 | 357 | 2,510 |
| PF_COPY | 9 | 387 | 2,310 |
| PF_COPY | 11 | 445 | 2,010 |
| PF_COPY | 16 | 597 | 1,500 |
| PF_INVERT | 9 | 397 | 2,250 |
| PF_OR, PF_XOR | 9 | 414 | 2,160 |
| PF_ERASE | 9 | 426 | 2,100 |
| PF_COPY, 12-pixel glyphs | 9 | 840 | 1,070 |

It has not been run on a real machine.

### CoCo 3

<img src="docs/images/demo-coco3.png" width="49%" alt="The CoCo 3 demo, in 640x192"> <img src="docs/images/demo-coco3-color.png" width="49%" alt="Text in 16 colors in 320x192: on colored backgrounds, in all styles, wrapped, and transparent over colored bars">

    make TARGET=coco-all         # build/libpropfont-coco-all.a
    make coco3demo FONT=file.pf  # build/fontdemo-coco3.bin, 640x192 in 2 colors
    make color3demo              # build/color3.bin, 320x192 in 16 colors
    make test-coco3              # random drawings in XRoar

    cmoc -Isrc/cmoc ... program.c -Lbuild -lpropfont-coco-all

The basic library also works in a CoCo 3's PMODE 4. `libpropfont-coco-all.a` has the GIME's modes
too. Call `pf_set_graphics` with the HSCREEN number:

| HSCREEN | Pixels | Colors | Bytes a line |
|---|---|---|---|
| 1 | 320x192 | 4 | 80 |
| 2 | 320x192 | 16 | 160 |
| 3 | 640x192 | 2 | 80 |
| 4 | 640x192 | 4 | 160 |

```c
pf_init(screen);
pf_set_graphics(2);
pf_set_colors(12, 1);               /* text, background */
pf_set_font(font);
pf_draw(8, 8, "Hello");
```

- The program sets the mode and the palette, and maps the screen into the 6809's 64K with the MMU
  while it draws: 16K for 80 bytes a line, 32K for 160. See `demos/coco/demo3.c` and `color3.c`. If BASIC's code
  is mapped out, keep interrupts off.
- **Memory:** 9.6K for the code and 4.4K for tables and variables, against 3.5K and 2.3K for the basic library. With
  [only HSCREEN 2](#custom-libraries), the code is 3.7K.
- `pf_set_colors` takes 2 ms at 1.79 MHz, or 4 with 16 colors. `pf_set_graphics` takes 50 to 64 ms for
  the color modes, as it makes their tables, so don't switch for every line of text. For the others it takes 0.3 ms.
- For 200 or 225 lines, call `pf_set_clip` after `pf_set_graphics`.
- There is no 40 bytes a line (320 pixels in 2 colors), because the 1986 GIME shows
  some of those lines from the wrong address.

Measured in XRoar at double speed (1.79 MHz), in characters a second; half of that without. With a 9-row font:

| HSCREEN | PF_COPY | PF_INVERT | PF_OR | PF_XOR |
|---|---|---|---|---|
| 1 | 3,210 | 3,130 | 2,310 | 2,390 |
| 2 | 2,360 | 2,290 | 1,470 | 1,540 |
| 3 | 4,540 | 4,420 | 4,160 | 4,160 |
| 4 | 3,190 | 3,120 | 2,270 | 2,340 |

These have not been run on a real machine either.

## License

MIT. See [LICENSE](LICENSE). The fonts have their own licenses: see
[`fonts/proportional`](fonts/proportional/README.md#licenses), [`fonts/mono`](fonts/mono/README.md#licenses)
and [`fonts/system`](fonts/system/README.md#licenses).
