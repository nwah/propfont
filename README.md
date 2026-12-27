# propfont

Fast proportional text for 8-bit machines with 1-bit-per-pixel screens.

<img src="docs/images/demo-atari.png" width="49%" alt="The Atari demo: drawing modes, one-pixel positions, clipping and its speed"> <img src="docs/images/demo-atari-sizes.png" width="49%" alt="Eleven fonts of 11 to 16 rows on one Atari screen">

- Any pixel position, including partly or wholly off screen
- Clipping to a rectangle
- Five drawing modes: OR, copy, inverted copy, XOR, erase
- Fonts up to 16 rows high, up to 255 glyphs, glyphs up to 255 pixels wide
- For C and assembly

| Machine | Screen | Compiler | Chars/sec |
|---|---|---|---|
| [Atari 8-bit](#atari-8-bit) | GRAPHICS 8 (ANTIC F), 320x192 | cc65 | 2,820 |
| [Apple II](#apple-ii) | hi-res, 280x192 | cc65 | 2,400 |
| [MSX](#msx) | SCREEN 2, 256x192 | z88dk | 2,750 |
| [ZX Spectrum](#zx-spectrum) | 256x192 | z88dk | 3,010 |
| [Coleco Adam](#coleco-adam) | graphics mode 2, 256x192 | z88dk | 2,730 |

The speeds are what the demos show with the same narrow 11-row font (4 pixels a
character on average), in PF_COPY with the screen on. They were measured in
emulators: an NTSC 800XL, an enhanced IIe, an MSX1 at 60 Hz, a 48K Spectrum and
an Adam.

## Build

    make                 # every library, and the Atari's demo.xex, hello.xex and intl.xex
    make TARGET=atari    # only build/propfont-atari.lib (or apple2, msx, zx, adam)

Needs cc65 on `PATH` for the Atari and Apple II, and z88dk for the MSX, ZX
Spectrum and Adam (skipped without it). The tests and font tools also need Python 3. Each
machine has a demo that takes your font (8-12 rows, ASCII), and a test that
compares random drawings with a model.

## Use

From C, on any of the machines:

    pf_init(screen);
    pf_set_font(font);
    pf_draw(x, y, "Hello");

The header is `propfont.h`, in `src/cc65` or `src/z88dk`. It adapts to the
compiler's target, and `PF_SCREEN_WIDTH` and `PF_SCREEN_HEIGHT` give the size of the
screen. For assembly there is a `propfont.inc` next to it. The [API
reference](#api-reference) explains each function.

The font has to be in your machine's own format: see the next section.

## Preparing fonts

No fonts are included. Get one as a `.pf` file, then convert it if your machine needs it:

1. **Get a `.pf` font.** `macfont.py` extracts them from classic Mac bitmap font files
   (it needs Pillow: `python3 -m pip install Pillow`):

       python3 tools/macfont.py --propfont -o build/fonts Geneva   # writes build/fonts/Geneva-9.pf etc.

2. **Convert it for your machine:**

   | Machine | Format | Command |
   |---|---|---|
   | Atari 8-bit | `.pf` | none, use it as it is |
   | Apple II | `.pf7` | `python3 tools/pf7.py IN.pf OUT.pf7` |
   | MSX, ZX Spectrum, Coleco Adam | `.pfc` | `python3 tools/pfcol.py IN.pf OUT.pfc` |

   The demos' make rules do this step themselves: give them the `.pf`.

3. **Put it in memory**, linked into your program or loaded from a file, and pass its
   address to `pf_set_font`.

To try the library without a font file, make a font at run time from the machine's own
8x8 characters with [`pf_from_charset`](#fonts) (not on the Apple II).

[`tools/README.md`](tools/README.md) has all the options of the font tools, and
[`docs/font-format.md`](docs/font-format.md) describes the formats, for making fonts in
other ways.

## API reference

The C functions, the same on every machine unless noted. The assembly routines have
the same names; how to call them is [below](#from-assembly).

### Setup

**`void pf_init(void *screen)`**

Call this first. It builds the shift tables and sets the screen to draw on, PF_COPY
mode, and a clip rectangle of the whole screen. Then set a font: until you do,
nothing is drawn.

| Machine | `screen` |
|---|---|
| Atari | the address of the screen memory, for example `(void *)PEEKW(88)` after GRAPHICS 8 |
| Apple II | `(void *)0x2000` or `(void *)0x4000`, the two hi-res pages |
| MSX | `PF_SCREEN`, the pattern table in VRAM ($0000); $2000 also works |
| Coleco Adam | `PF_SCREEN`, the pattern table in VRAM ($0000) |
| ZX Spectrum | `PF_SCREEN` ($4000), or $C000 for a 128's second screen |

**`void pf_set_screen(void *screen)`**

Draws on another screen from now on, for example a hidden page. The font, mode and
clip rectangle stay as they are, and it is much quicker than `pf_init`.

**`void pf_set_stride(unsigned char bytes_per_line)`** (Atari only)

Sets the length of a screen line, at most 48 bytes. `pf_init` sets 40, so call this
after it. It doesn't change the clip rectangle.

### Fonts

**`void pf_set_font(const void *font)`**

Chooses the font for drawing and measuring. Call it after `pf_init`. The font isn't
copied, so keep it in memory, unmoved, while you use it. It isn't checked either. It
must be in the machine's own format: `.pf` on the Atari, `.pf7` on the Apple II,
`.pfc` on the MSX, ZX Spectrum and Adam.

**`void pf_from_charset(void *font, const void *charset)`** (not on the Apple II)

Makes a proportional font from 8x8 characters: it trims the blank columns of each and
adds one on the right where there is room. `font` is a buffer of `PF_CHARSET_SIZE`
(868) bytes for the result. It doesn't select the font: call `pf_set_font` next.

| Machine | `charset` |
|---|---|
| Atari | a 1K character set in the Atari's order; the ROM's is at $E000 |
| MSX | characters 32-127, 768 bytes; the ROM's are at `*(unsigned char **)4 + 256` |
| ZX Spectrum | characters 32-127, 768 bytes; the ROM's are at $3D00 |
| Coleco Adam | characters 32-127, 768 bytes, for example z88dk's `font_8x8_coleco_adam_system` |

**`void pf_from_intl_charset(void *font, const void *charset)`** (Atari only)

The same, from a character set in the Atari's international encoding, such as the one in
the XL and XE ROM at $CC00. `font` is a buffer of `PF_INTL_CHARSET_SIZE` (1,156) bytes.
See [International characters](#international-characters).

### Drawing

**`void pf_draw(int x, int y, const char *text)`**

Draws a string that ends with a 0. `x`, `y` is the top left corner of the first
character, in pixels; it can be negative or off the screen. Only what is inside the
clip rectangle is drawn. The text stays on one line, and characters that aren't in
the font are skipped, control characters included. (In an [international
font](#international-characters) codes 1-31 are characters.)

**`void pf_set_mode(unsigned char mode)`**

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

**`void pf_set_clip(unsigned left, unsigned top, unsigned right, unsigned bottom)`**

Limits drawing to a rectangle, in pixels. `right` and `bottom` are just outside it, so
the whole screen is `pf_set_clip(0, 0, PF_SCREEN_WIDTH, PF_SCREEN_HEIGHT)`. It must lie
on the screen. An empty rectangle draws nothing. (On the Atari and Apple II, `top` and
`bottom` are `unsigned char`.)

### Measuring

**`unsigned pf_text_width(const char *text)`**

Returns the width of a string in pixels, in the current font. Nothing is drawn, and the
clip rectangle doesn't matter. To center text:
`pf_draw((PF_SCREEN_WIDTH - pf_text_width(text)) / 2, y, text)`.

**`unsigned char *pf_line(unsigned char y)`** (Atari and Apple II)

Returns the address of a screen line, 0-191, for drawing other things yourself.

### From assembly

| Routine | Atari, Apple II (`src/cc65/propfont.inc`) | MSX, ZX Spectrum, Adam (`src/z88dk/propfont.inc`) |
|---|---|---|
| `pf_init` | `pf_ptr` = screen | HL = screen |
| `pf_set_screen` | `pf_ptr` = screen | HL = screen |
| `pf_set_stride` | A = bytes per line (Atari) | – |
| `pf_set_font` | `pf_ptr` = font | HL = font |
| `pf_from_charset` | `pf_ptr` = buffer, `pf_str` = character set (Atari) | DE = buffer, HL = characters |
| `pf_from_intl_charset` | as `pf_from_charset` (Atari) | – |
| `pf_draw` | `pf_x`, `pf_y`, `pf_str` = text | DE = x, BC = y, HL = text |
| `pf_set_mode` | A = mode | A = mode |
| `pf_set_clip` | the `pf_clip_` variables | the `pf_clip_` variables |
| `pf_text_width` | `pf_str` = text; returns A (low), X (high) | HL = text; returns HL |
| `pf_line` | A = line; returns A (low), X (high) | – |

- On the 6502, `pf_ptr`, `pf_str`, `pf_x` and `pf_y` are words in zero page. Every
  routine destroys A, X and Y. The parameters can change too, so set them for each call.
- On the Z80, routines destroy AF, BC, DE and HL, and keep IX, IY and the other
  register set. On the MSX, `pf_draw` enables interrupts.
- For the clip rectangle, store `pf_clip_l` and `pf_clip_r` (words), and `pf_clip_t` and
  `pf_clip_b` (bytes), then call `pf_set_clip`.

### Version

This is version 0.1.0. The API may still change before 1.0. Each header has it as
`PF_VERSION_MAJOR`, `PF_VERSION_MINOR` and `PF_VERSION_PATCH`, and in C also as the
string `PF_VERSION`. `make version` prints it, and checks that the headers agree.

## How it works

A string is drawn left to right. The unfinished screen byte of each row is kept
aside, so each screen byte is written once, when it is full. Glyph bytes are
shifted by table lookup. The row code is unrolled and entered at the font's
height. Clipping costs little: only the bytes at the left and right edges are
masked. A glyph wider than a screen byte is a chain of pieces, checked for only
when a glyph fills a byte.

There are two cores, `src/cc65/propfont.s` for the 6502 and `src/z88dk/propfont.asm`
for the Z80. What depends on a machine's screen is in its `screen.inc`, in
`src/atari`, `src/apple2`, `src/msx`, `src/zx` and `src/adam`. The demos are in `demos`, laid out the same
way.

## Limits

- Runs from RAM only (it modifies itself) and is not reentrant: don't draw from
  an interrupt while the main program may be drawing.
- Bold and italic need their own fonts. Letters can't overlap (no kerning).
- Each extra 8 pixels of a glyph's width (7 on the Apple II) takes one of a font's
  255 glyph columns.
- The clip rectangle must lie on the screen.

## Atari 8-bit

    make fontdemo FONT=file.pf   # build/fontdemo.xex; build/demo.xex uses the ROM's font
    make sizesdemo FONTS="a.pf b.pf"   # a line in each font, up to 16 rows (22K in all)
    make test                    # 576 random drawings in sim65

    cl65 -t atari -I src/cc65 ... program.c build/propfont-atari.lib

See `demos/atari/hello.c` for C and `demos/atari/demo.s` for assembly.

- GRAPHICS 8 takes 8K at the top of memory, where cc65 puts its stack: link with
  `-Wl -D,__RESERVED_MEMORY__=0x2000`.
- `pf_from_charset` makes a proportional font from any 1K character set, such as
  the ROM's at $E000.
- For other line lengths than 40 bytes, up to 48, call `pf_set_stride` after
  `pf_init`.
- Uses 90 bytes of zero page, about 2.7K of code and tables, and about 4.5K of
  BSS, most of it shift tables.

### International characters

![Accented text in five languages on the Atari, in Helvetica Condensed](docs/images/demo-atari-intl.png)

The XL and XE have a second character set, with accented letters in place of the
graphics characters. To draw text in that encoding, use a font that has them. This makes
one from the ROM's set:

    static unsigned char font[PF_INTL_CHARSET_SIZE];

    pf_init((void *)PEEKW(88));                     /* after GRAPHICS 8 */
    pf_from_intl_charset(font, (void *)0xCC00);
    pf_set_font(font);
    pf_draw(16, 20, "Espa\x16ol");                  /* Español */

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
  5K (up to 255 bytes more, to align it) unless you define `PF_WORK`.
- Attributes and colors are left alone.

### MSX

![The MSX demo](docs/images/demo-msx.png)

    make msxdemo FONT=file.pf    # build/fontdemo-msx.rom, a 16K cartridge
    make test-msx                # 480 random drawings in openMSX

It draws in SCREEN 2, on any MSX. PF_COPY and PF_INVERT write straight to the VDP:
about 2,600 characters a second for a wider 11-row font (8,000 on a turboR's R800,
which the demo switches on). The other modes read the screen first and run at about
half that speed.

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
