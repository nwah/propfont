# Font tools

Python 3 scripts that make fonts for propfont.

| Tool | Does | Needs |
|---|---|---|
| [`macfont.py`](#macfontpy) | Classic Mac bitmap fonts to `.pf` | Pillow 10.1 or later |
| [`pf7.py`](#pf7py-and-pfcolpy) | `.pf` to `.pf7`, for the Apple II | – |
| [`pfcol.py`](#pf7py-and-pfcolpy) | `.pf` to `.pfc`, for the MSX, ZX Spectrum, Adam and CoCo | – |

The Atari uses `.pf` files as they are. [`docs/font-format.md`](../docs/font-format.md)
describes all three formats.

## Example

From the root of the repository:

    python3 -m pip install Pillow
    python3 tools/macfont.py -l Geneva                          # what's in it?
    python3 tools/macfont.py --propfont -o build/fonts Geneva   # extract it all
    make fontdemo FONT=build/fonts/Geneva-9.pf                  # try one on the Atari
    python3 tools/pf7.py build/fonts/Geneva-9.pf geneva9.pf7    # for the Apple II
    python3 tools/pfcol.py build/fonts/Geneva-9.pf geneva9.pfc  # for the Z80 machines

The demos' make rules take a `.pf` and convert it themselves. You only need `pf7.py` and
`pfcol.py` for your own programs.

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

## pf7.py and pfcol.py

    python3 tools/pf7.py IN.pf OUT.pf7
    python3 tools/pfcol.py IN.pf OUT.pfc

They have no options, and don't check that the input is a `.pf`.

`pf7.py` stops with `too many wide glyphs` if a font doesn't fit. That can happen to
a font that is fine as a `.pf`, because glyphs are cut into pieces of 7 pixels
instead of 8.
