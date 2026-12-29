# The .pf font format

A `.pf` file is a 1-bit-per-pixel proportional font, stored exactly as the Atari
and C64 renderers use it. There is no magic number, checksum or compression, and every
field is one byte. The library doesn't check a font, so a bad file draws garbage.

## Layout

| Part | Size | Contents |
|---|---|---|
| Header | 4 bytes (5 if wide) | see below |
| Widths | P bytes | width of each glyph in pixels, 0-8 |
| Rows | height x P bytes | top row first; one byte per glyph in each row |

| Header byte | Meaning |
|---|---|
| 0 | Height in rows, 1-16. Bit 7 set means a wide font |
| 1 | Character code of the first glyph (32 for a font that starts at space) |
| 2 | Number of glyphs, 1-255 |
| 3 | Ascent: rows above the baseline. For your own layout; the library ignores it |
| 4 | Wide fonts only: number of extra pieces, 1-113 |

P is the number of glyphs, plus the extra pieces in a wide font. It is at most 255.
The file is `header + P * (height + 1)` bytes: 868 for 96 glyphs of 8 rows.

- Bit 7 of a glyph byte is its leftmost pixel. Bits past the glyph's width must be 0.
- The width includes the gap to the next letter; the renderer adds none.
- Glyphs cover consecutive character codes. A code missing from the middle gets
  width 0. Codes outside the font are skipped, and 0 ends a string.
- After code 255 comes 0, so a font can start at 192, for example, and go on to ASCII.

## Rows, not glyphs

The bytes are grouped by row: row 0 of every glyph, then row 1 of every glyph, and
so on. Row `r` of glyph `g` is at `header + P + r * P + g`.

That suits the 6502. Each row starts at a fixed address, so with the glyph number
in X, one `ldy row,x` per row fetches the pixels, with no multiplying or pointers.
It is also why P can't exceed 255.

## Example

A 5-row font holding only `A` and `B`, both 3 pixels plus a gap (16 bytes):

    05 41 02 05     height 5, first character $41, 2 glyphs, ascent 5
    04 04           widths of A and B
    40 C0           row 0:  .#..  ##..
    A0 A0           row 1:  #.#.  #.#.
    E0 C0           row 2:  ###.  ##..
    A0 A0           row 3:  #.#.  #.#.
    A0 C0           row 4:  #.#.  ##..

## Glyphs wider than 8 pixels

A wide glyph is cut into 8-pixel pieces, left to right. Its first piece is in the
glyph's own column; the others are in extra columns after the last glyph.

- A width byte of `136 + k` means "8 pixels, then continue with extra piece k",
  which is column `count + k`.
- The last piece has an ordinary width, 1-8.

A 12-pixel glyph using extra piece 0 has 136 as its own width, and 4 as the width
in column `count`. A glyph can be up to 255 pixels wide.

Glyphs that end the same can share their last pieces. `tools/pfstretch.py` does that.

## Loading on the Atari

The library doesn't read files: get the whole font into memory, then pass its
address to `pf_set_font`. Call `pf_init` first, as it clears the current font.

Built into the program, from assembly:

    font:   .incbin "font.pf"

            lda #<font
            sta pf_ptr
            lda #>font
            sta pf_ptr+1
            jsr pf_set_font

From C, read the file into a buffer or link it in the same way, then call
`pf_set_font(font)`.

`pf_set_font` copies no font data. It reads the header, then writes the address of
the widths and of each row into the drawing code. So:

- The font must stay in memory, unmoved, while it is in use. If it is in banked
  memory, its bank must be switched in when you draw or measure text.
- It can be at any address, in RAM or ROM. No alignment is needed.
- Several fonts can be in memory at once; call `pf_set_font` to switch.

## Making a font

- `pf_from_charset` builds one at run time from a 1K Atari or a C64 character set, in a
  buffer of `PF_CHARSET_SIZE` bytes: 8 rows, and 96 glyphs from character 32 (868 bytes), or
  on the C64 187 from $A4 (1,687 bytes).
  It trims blank columns and adds a 1-pixel gap where there is room.
- `python3 tools/macfont.py --propfont FILE` converts classic Mac bitmap fonts,
  printable ASCII only. It needs Pillow. `--gap N` sets a minimum gap between letters.
- `python3 tools/fixed2pf.py FILE` does the same to a font file, in the format of any of
  several 8-bit machines.
- `python3 tools/font2pf.py SIZE FILE` renders a TrueType or OpenType font, printable ASCII
  only. It needs Pillow.
- For the Atari's international character set, use `pf_from_intl_charset` (a buffer of
  `PF_INTL_CHARSET_SIZE`, 1,156 bytes) or `macfont.py --propfont --international`. These
  fonts start at character 1 and have á, code 0 in that set, as character 128, because 0
  ends a string.

- For the MSX's character sets, use `pf_from_full_charset` (a buffer of
  `PF_FULL_CHARSET_SIZE`, 2,299 bytes: characters 1-255) or `macfont.py --propfont --msx SET`.

## MSX, ZX Spectrum, Coleco Adam and CoCo: .pfc

The Z80 and 6809 libraries use the same header and widths, but store the glyph data by
glyph: all rows of glyph 0, then all rows of glyph 1. Row `r` of glyph `g` is at
`header + P + g * height + r`. `tools/pfcol.py IN.pf OUT.pfc` converts a font, and
`make zxdemo` and `make msxdemo` do it for you. The file size is the same.

On the Z80, pass the font's address in HL to `pf_set_font`. It copies the widths and builds a
table of glyph addresses in the work RAM; the glyph data is still read from the
font itself, so that must stay in memory too.

On the CoCo, pass it in X. Nothing is copied, so the whole font must stay in memory.

## C64: .pf in PETSCII order

The format is the Atari's, but the characters are in PETSCII order, as cc65 makes strings
on the C64. `tools/pfpet.py IN.pf OUT.pf` converts a font. It starts at $A4 and has 187
glyphs, so after `|` at $DD it goes on past 255 to the space at $20 and ends at `^`, $5E.
Codes without a character have width 0. An 11-row font takes 2,248 bytes instead of 1,156.
`pf_from_charset` makes its font in the same order.

## Apple II: .pf7

The hi-res screen has 7 pixels in a byte, the leftmost in bit 0, so its fonts do
too. The header, the widths and the order of the rows are as in a `.pf` font, with
these differences:

- Bit 0 of a glyph byte is its leftmost pixel, and bit 7 is always 0. Bits at or
  past the glyph's width must be 0.
- An ordinary width is 0-7. Glyphs wider than 7 pixels are cut into 7-pixel pieces.
- A width byte of `135 + k` means "7 pixels, then continue with extra piece k", in
  column `count + k`. The last piece has a width of 1-7.

The example font above becomes (still 16 bytes):

    05 41 02 05     the same header
    04 04           the same widths
    02 03           row 0:  .#..  ##..
    05 05           row 1:  #.#.  #.#.
    07 03           row 2:  ###.  ##..
    05 05           row 3:  #.#.  #.#.
    05 03           row 4:  #.#.  ##..

`python3 tools/pf7.py IN.pf OUT.pf7` converts a font, and `make apple2demo` does it
for you. An 8-pixel glyph becomes two pieces, of 7 pixels and 1, so a font that is
not wide as a `.pf` can be wide as a `.pf7`, with the fifth header byte and a larger
file. The limits are the same, 113 extra pieces and 255 columns in all; the
converter stops with "too many wide glyphs" if a font exceeds them.

Loading works as on the Atari: `pf_set_font` copies no font data, and the font must
stay in memory while it is in use. The two formats can't be told apart by their
contents, so a `.pf` font passed by mistake draws garbage.
