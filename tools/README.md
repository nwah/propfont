# Font tools

Python 3 scripts that make fonts for propfont.

| Tool | Does | Needs |
|---|---|---|
| [`macfont.py`](#macfontpy) | Classic Mac bitmap fonts to `.pf` | Pillow 10.1 or later |
| [`fixed2pf.py`](#fixed2pfpy) | Fixed-width 8-bit fonts to proportional `.pf` | – |
| [`font2pf.py`](#font2pfpy) | TrueType and OpenType fonts to `.pf` | Pillow 10.1 or later |
| [`bdf2pf.py`](#bdf2pfpy) | BDF bitmap fonts, such as the X Window System's, to `.pf` | Pillow 10.1 or later |
| [`systemfonts.py`](#systemfontspy) | The machines' ROMs to the fonts in `fonts/system` | – |
| [`txt2pf.py`](#txt2pfpy) | Fonts drawn as text to `.pf` | – |
| [`pfsans.py`](#pfsanspy) | A system font `.pf` to one with a plainer `i`, `j` and `l` | – |
| [`pfstyle.py`](#pfstylepy) | `.pf` to a bold, italic, underlined, struck through, outlined or dim `.pf` | – |
| [`pf7.py`](#pf7py-and-pfcolpy) | `.pf` to `.pf7`, for the Apple II | – |
| [`pfpet.py`](#pfpetpy) | `.pf` to PETSCII order, for the C64 | – |
| [`pfcol.py`](#pf7py-and-pfcolpy) | `.pf` to `.pfc`, for the MSX, ZX Spectrum, Adam and CoCo | – |

`pffixed.py` is the part of the first four for [fixed-width fonts](#fixed-width-fonts).
`sdcclib.py` is not a font tool: `make` uses it to convert z88dk's libraries for SDCC.

The Atari uses `.pf` files as they are. [`docs/font-format.md`](../docs/font-format.md)
describes all three formats.

## Example

From the root of the repository:

    python3 -m pip install Pillow
    python3 tools/macfont.py -l Geneva                          # what's in it?
    python3 tools/macfont.py --propfont -o build/fonts Geneva   # extract it all
    make fontdemo FONT=build/fonts/Geneva-9.pf                  # try one on the Atari
    python3 tools/pf7.py build/fonts/Geneva-9.pf geneva9.pf7    # for the Apple II
    python3 tools/pfpet.py build/fonts/Geneva-9.pf geneva9.pf   # for the C64
    python3 tools/pfcol.py build/fonts/Geneva-9.pf geneva9.pfc  # for the Z80 machines

The demos' make rules take a `.pf` and convert it themselves. You only need `pf7.py`,
`pfpet.py` and `pfcol.py` for your own programs.

## Fixed-width fonts

`macfont.py` (with `--propfont`), `fixed2pf.py`, `font2pf.py` and `bdf2pf.py` can give all characters the
same width:

| Option | Meaning |
|---|---|
| `--fixed` | Every character 8 pixels wide, with its glyph centered |
| `--width N` | With `--fixed`: N pixels instead, 1-16 |

    python3 tools/font2pf.py --fixed --width 11 12 Verdana.ttf

- In a font that is fixed-width already, all glyphs move by the same amount, so that they stay where
  they are relative to each other. In others, each is centered by its own pixels.
- If a glyph doesn't fit, there is no font, only a message with the characters and the width they need.
- `fixed2pf.py` doesn't trim the characters then, so at 8 pixels they stay as they are. `--gap` and
  `--space` do nothing.
- Over 8 pixels, every character takes an extra piece. That is too many for `pfpet.py` (use [ASCII
  strings](../README.md#commodore-64) on the C64) and for `--msx`.
- [`pf_set_fixed(1)`](../README.md#pf_set_fixed) makes measuring and wrapping
  faster in these fonts.

## macfont.py

    python3 tools/macfont.py [options] FILE...

Extracts every 1-bit bitmap font (`NFNT` and `FONT` resources) from classic Mac OS
font files.

| Option | Meaning |
|---|---|
| `-l` | List the fonts, write nothing |
| `-o DIR` | Output directory, created if needed (default: the current one) |
| `--propfont` | Also write a `.pf` for each font |
| `--gap N` | With `--propfont`: at least N blank columns (0-4) right of each glyph except the underscore. Default 0, the font's own spacing |
| `--international` | With `--propfont`: the Atari's international character set instead of ASCII. á is character 128, not 0: see [the main README](../README.md#international-characters) |
| `--msx SET` | With `--propfont`: an MSX character set instead of ASCII: `international`, `brazilian`, or `russian`, which needs a Cyrillic font. See [the main README](../README.md#international-characters-on-the-msx) |
| `--scale N` | Zoom of the contact sheet (default 3) |

### Input

The fonts are in the file's resource fork, which is easily lost when copying from an
old disk. The tool finds it in:

- the file itself, on a Mac
- an AppleSingle or AppleDouble file, or a `._NAME` file next to `NAME` or in `__MACOSX`
- a MacBinary file
- a raw resource fork saved as a file

Unpack StuffIt and BinHex archives first. TrueType fonts, compressed resources and
fonts with more than 1 bit per pixel aren't supported. Neither are the two-byte characters
of Japanese, Korean and Chinese fonts. Cyrillic fonts are recognized by their family's
number.

### Output

Files are named after the family, size and style, such as `Geneva-9` or
`Geneva-12-Bold`. Existing files with the same names are overwritten.

| File | Contents |
|---|---|
| `NAME.png` | Contact sheet of all the glyphs, to look at |
| `NAME.bin` | The pixels of every glyph |
| `NAME.json` | Metrics, and where each glyph is in the `.bin` |
| `NAME.pf` | The font for propfont, with `--propfont` |

The `.pf` has only printable ASCII, or the set you chose; the other files have every character. The exit
status is 1 if anything failed, but the fonts that worked are still written.

### Messages

| Message | Reason |
|---|---|
| `no readable resource fork` | Not a Mac font file, or its resource fork was lost |
| `no bitmap fonts (only TrueType 'sfnt')` | The file has outlines only |
| `too tall` | More than 16 rows, not counting blank ones at the top and bottom. Use a smaller size |
| `too many wide glyphs` | Too many glyphs are wider than 8 pixels. Use a smaller size |
| `no ... characters in this font` | With `--msx`: a Roman font for `russian`, a Cyrillic one for the others, or a font without accents |
| `some symbols are left out` | With `--msx`: the wide glyphs didn't leave room for the whole set. The letters are all there; codes above ß ($E1), or in a Russian font $80-$BF, aren't |

After the first three of these, the font's other files are still written, only not the `.pf`.

## fixed2pf.py

    python3 tools/fixed2pf.py [options] FILE...

Makes proportional fonts from fixed-width ones, 8 pixels wide: it trims the blank columns
on both sides of each character, and adds the same gap to the right of all of them.

| Option | Meaning |
|---|---|
| `-o DIR` | Output directory, created if needed (default: the current one) |
| `--gap N` | N blank columns (0-4) right of each character except the underscore. Default 1 |
| `--space N` | Width of the space, 1-16 pixels. Default 4 |

It recognizes these files by their contents, and puts the characters in ASCII order:

| File | Contents |
|---|---|
| ZX Spectrum, usually `.ch8` | 768 bytes: characters 32-127 |
| Atari, usually `.fnt` | 1024 bytes |
| C64, usually `.64c` | 2050 bytes: a load address and 256 characters |
| C64 character ROM, usually `.bin` | 4096 bytes: two sets. The one with lowercase is used |
| MSX and others | 2048 bytes: 256 characters in ASCII order |
| CoCoVGA, `.CHR` | 3082 bytes: 256 characters of 12 rows, for `LOADM` |
| BBC Micro, usually `.bbc` | `VDU 23` codes, 10 bytes a character |
| Amstrad CPC, `.bas` | BASIC as text, with `SYMBOL` lines |
| PC, `.psf` | Linux console font, version 1 or 2, uncompressed, up to 16 rows |

`District Bold.ch8` becomes `District_Bold.pf`, with characters 32-127. Existing files are
overwritten. In fonts of more than 8 rows, rows that are blank in every character are
removed from the top and bottom. The exit status is 1 if anything failed, but the fonts
that worked are still written.

- If a font comes in several formats, take the `.ch8`, `.psf` or `.bas`. The Atari has
  graphics in place of `` ` ``, `{`, `}` and `~`, and they stay in the font. The C64 has no
  `` \ ^ _ ` { | } ~ ``, so they are missing. The Spectrum has £ and © at 96 and 127.
- A C64 font with capitals only is recognized by the word `upper` in its name, as in
  `District.upper.64c`. Without it, its graphics become the capitals.
- A character that uses all 8 columns gets 9 wide with its gap, so it takes an extra
  piece. `pf_from_charset`, which does the same at run time, gives it no gap instead.

## font2pf.py

    python3 tools/font2pf.py [options] SIZE FILE...

Renders the printable ASCII characters of TrueType and OpenType fonts (`.ttf`, `.otf`),
without antialiasing. `SIZE` is in pixels per em, as in CSS, and can be a fraction. The
letters are smaller than that: capitals are usually about 0.7 of it.

| Option | Meaning |
|---|---|
| `-o DIR` | Output directory, created if needed (default: the current one) |
| `--variation NAME` | A named style of a variable font, such as `Bold`. An unknown name lists them all |

`Verdana.ttf` at 12 becomes `Verdana-12.pf`. Existing files are overwritten. The exit status
is 1 if anything failed, but the fonts that worked are still written.

- **Hinting** is the font's own if it has any. FreeType hints TrueType fonts without
  instructions automatically.
- **Spacing** is the font's own: the side bearings and widths it has at that size, in
  whole pixels. There is no kerning. A `.pf` can't overlap characters, so one with ink
  outside its width, such as the `j` of Georgia, gets wider to fit it. In an italic that is
  many of the letters, so it looks loosely spaced.
- Rows that are blank in every character are removed from the top and bottom. Up to 16 are
  left for the font, which is usually a size of 12 to 15.
- `too tall` and `too many wide glyphs` mean the same as in [`macfont.py`](#messages): use a
  smaller size.

### Which fonts look good

At these sizes a stem is one pixel wide, so the result depends mostly on the hinting:

- **Best:** TrueType fonts hinted by hand for the screen, such as Verdana and Georgia.
- **Often good:** simple, open sans serifs of regular weight or bold, as `.ttf` without
  hinting. Try a few sizes: one pixel more or less can make a big difference.
- **Usually rough:** `.otf` fonts, which FreeType hints only vertically, so stems vary in
  width. If the font also comes as a `.ttf`, use that. Condensed and light fonts, and
  italics, are difficult too.

Classic Mac fonts don't have this problem: they have built-in bitmaps, drawn by hand pixel
by pixel for each size. `macfont.py` copies those, and renders nothing. That is also why it
only has the sizes that are in the file.

## bdf2pf.py

    python3 tools/bdf2pf.py [options] FILE.bdf...

Converts printable ASCII from BDF bitmap fonts to `NAME.pf`. The pixels and spacing are the font's own.
A character that isn't in the font gets a warning.

`x11fonts.sh` uses it to make the fonts in [`fonts/proportional`](../fonts/proportional/README.md) and
Courier in [`fonts/mono`](../fonts/mono/README.md) from the X Window System's packages.

## systemfonts.py

    python3 tools/systemfonts.py [-o DIR] NAME=FILE...

Makes the fonts in [`fonts/system`](../fonts/system/README.md), a proportional and a fixed-width one for each
`NAME`. `DIR` is `fonts/system` if you don't give another.

| `NAME` | `FILE` |
|---|---|
| `Atari` | XL or XE ROM (16K), or 400/800 OS ROM (10K) |
| `AppleII` | character generator (2K), such as AppleWin's `Apple2_Video.rom` |
| `AppleIIe` | enhanced IIe video ROM (4K), such as AppleWin's `Apple2e_Enhanced_Video.rom` |
| `C64` | character ROM (4K), 901225-01 |
| `MSX` | BIOS ROM of an international machine |
| `ZXSpectrum` | 48K ROM (16K) |
| `Adam` | z88dk's `font_8x8_coleco_adam_system.bin` |
| `CoCo`, `CoCo2B` | `src/devices/video/mc6847.cpp` of MAME 0.200; later ones don't contain the characters |
| `CoCo3` | ROM (32K) |

    python3 tools/systemfonts.py Atari=ATARIXL.ROM ZXSpectrum=48.rom

## txt2pf.py

    python3 tools/txt2pf.py [-o DIR] FILE...

Compiles fonts drawn in text files, `NAME.txt` to `NAME.pf`:

    ; a comment
    rows 10
    ascent 8
    gap 1
    space 3

    glyphs A B at 1
    ...#... ####.
    ..#.#.. #...#

`gap` is the number of blank columns added at the right of every glyph, and `space` is the width of the
space. `at 1` is the row that the drawings below it start in, from 0. Rows that aren't drawn are blank. The
drawings of [Fuji Sans](../fonts/proportional/README.md#fuji-sans) are an example.

## pfsans.py

    python3 tools/pfsans.py IN.pf OUT.pf

Takes the serifs off `i` and `l`, and the left column off `j`, in a proportional font from
[`fonts/system`](../fonts/system/README.md), as `PF_SYSTEM_SANS` does in C.

## pfstyle.py

    python3 tools/pfstyle.py [styles] [--tracking N] IN.pf OUT.pf

Draws the library's [text styles](../README.md#text-styles) into a font. `pf_draw` then draws styled text as fast as
plain text, which is 4 to 7 times as fast as `pf_draw_styled`, and the program doesn't need the style module.

| Option | Style | Differences from `pf_draw_styled` |
|---|---|---|
| `--bold` | `PF_BOLD` | none |
| `--italic` | `PF_ITALIC` | looser: many letters are 1-3 pixels wider, as they can't lean over the next one. A real italic font looks better |
| `--underline` | `PF_UNDERLINE` | a solid line, as dots wouldn't line up from letter to letter |
| `--strike` | `PF_STRIKE` | none |
| `--outline` | `PF_OUTLINE` | letters without a blank column at their right are 1 pixel wider |
| `--dim` | `PF_DIM` | the dots line up in each letter, not with the screen |

Use several for a font with all of them:

    python3 tools/pfstyle.py --bold --italic Geneva-9.pf Geneva-9-BoldItalic.pf

`--tracking N` adds N pixels after every character, with or without styles. Lines under and through the text
go on between the letters. Measuring and wrapping need nothing else, as the letters themselves are wider:

    python3 tools/pfstyle.py --tracking 1 Geneva-9.pf Geneva-9-Wide.pf

- Do it before `pf7.py`, `pfcol.py` or `pfpet.py`.
- An outlined font is 2 rows higher, in fonts of up to 14 rows. To keep the baseline, draw it at `y - 1`.
- A fixed-width font stays one, as wide as its widest letter gets. Digits that had the same width still do.
- Each style is a whole font in memory. For two or more, the style module is usually smaller.
- Styled or tracked letters over 8 pixels wide take an extra piece each. If there are too many, there is no font, only a message.
  That can also happen later in `pf7.py` or `pfpet.py`, with large fonts in several styles.

**On NTSC screens**, thin strokes turn into colors in GRAPHICS 8 on the Atari, hi-res on the Apple II and PMODE 4 on the
CoCo, where two pixels are as wide as one cycle of the color signal. `--bold` makes them 2 pixels wide, and nearly
white. Don't use it for that on fonts that have such strokes already, like the Atari's own: 3 pixels bring the
colors back.

## pf7.py and pfcol.py

    python3 tools/pf7.py IN.pf OUT.pf7
    python3 tools/pfcol.py IN.pf OUT.pfc

They have no options, and don't check that the input is a `.pf`.

`pf7.py` stops with `too many wide glyphs` if a font doesn't fit. That can happen to
a font that is fine as a `.pf`, because glyphs are cut into pieces of 7 pixels
instead of 8.

## pfpet.py

    python3 tools/pfpet.py IN.pf OUT.pf

Puts the characters of an ASCII `.pf` font at the PETSCII codes that cc65 uses in C64
strings. The result is still a `.pf` font: 187 characters from $A4, going on from 255 to 0
and ending at $5E, with no width for those the font doesn't have. That leaves room for 68
extra pieces of glyphs wider than 8 pixels.

Only convert once: a converted font looks like any other `.pf`.
