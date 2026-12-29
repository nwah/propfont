# X11 fonts

Bitmap fonts from the X Window System, as `.pf` files with printable ASCII. The pixels and spacing are the
originals'.

| Family | Sizes in pixels | Styles | License |
|---|---|---|---|
| Helvetica | 8, 10, 11, 12, 14 | regular, Bold, Oblique, BoldOblique | `COPYING.adobe` |
| Times | 8, 10, 11, 12, 14, 17 | regular, Bold, Italic, BoldItalic | `COPYING.adobe` |
| New Century Schoolbook | 8, 10, 11, 12, 14, 17 (regular only) | regular, Bold, Italic, BoldItalic | `COPYING.adobe` |
| Courier (fixed width) | 8, 10, 11, 12, 14, 17 | regular, Bold, Oblique, BoldOblique | `COPYING.adobe` |
| Symbol (Greek and mathematics) | 8, 10, 11, 12, 14 | regular | `COPYING.adobe` |
| Charter | 8, 10, 12, 15 | regular, Bold, Italic, BoldItalic | `COPYING.bitstream` |

The size is the nominal one, not the number of rows: Helvetica-12 has 13. Larger sizes have over 16 rows,
the most that `.pf` can have. In Symbol the characters have the codes of the font's own encoding, so `a` is
alpha.

Courier-14 and Courier-17, in all styles, have too many wide characters for PETSCII order, so `pfpet.py`
refuses them. On the C64 they need [ASCII strings](../../README.md#commodore-64). All the others convert for
every machine.

To try one on the Atari: `make fontdemo FONT=fonts/x11/Helvetica-10.pf`

## Licenses

The fonts are not under propfont's MIT license. They can be used, changed and sold for free, but a program
that includes one has to come with the copyright and permission notices in the `COPYING` file for it.

## Making them again

They were made by [`tools/x11fonts.sh`](../../tools/x11fonts.sh) from these packages at
<https://www.x.org/archive/individual/font/>, unpacked:

    tools/x11fonts.sh font-adobe-75dpi-1.0.4 font-adobe-100dpi-1.0.4 font-bitstream-75dpi-1.0.4

The 11 and 17 pixel sizes, and Symbol 14, are from the 100 dpi package.
