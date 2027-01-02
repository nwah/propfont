# Proportional fonts

Bitmap fonts as `.pf` files with printable ASCII: [Fuji Sans](#fuji-sans), and fonts from the X Window
System with the pixels and spacing of the originals.

![The fonts from the X Window System: Helvetica, Times, New Century Schoolbook, Charter and Symbol, in all sizes and styles](../../docs/images/fonts-proportional.png)

| Family | Sizes in pixels | Styles | License |
|---|---|---|---|
| Fuji Sans | 10, 12, 14, 16 | regular, Bold | propfont's own (MIT) |
| Helvetica | 8, 10, 11, 12, 14 | regular, Bold, Oblique, BoldOblique | `COPYING.adobe` |
| Times | 8, 10, 11, 12, 14, 17 | regular, Bold, Italic, BoldItalic | `COPYING.adobe` |
| New Century Schoolbook | 8, 10, 11, 12, 14, 17 (regular only) | regular, Bold, Italic, BoldItalic | `COPYING.adobe` |
| Symbol (Greek and mathematics) | 8, 10, 11, 12, 14 | regular | `COPYING.adobe` |
| Charter | 8, 10, 12, 15 | regular, Bold, Italic, BoldItalic | `COPYING.bitstream` |

The size is the nominal one, not the number of rows: Helvetica-12 has 13. Only in
Fuji Sans is it the number of rows. Larger sizes have over 16 rows,
the most that `.pf` can have. In Symbol the characters have the codes of the font's own encoding, so `a` is
alpha.

They convert for every machine. Courier, from the same packages, is in [`fonts/mono`](../mono/README.md).

To try one on the Atari: `make fontdemo FONT=fonts/proportional/Helvetica-10.pf`

## Fuji Sans

![Fuji Sans in 10, 12, 14 and 16 rows, regular and bold](../../docs/images/fuji-sans.png)

A geometric sans in the manner of Futura, Spartan and Twentieth Century, drawn for
[FujiNet](https://fujinet.online) apps: round O, C and G next to narrow E, F, L and S, pointed A, M, V and W,
ascenders taller than the capitals, and one-story a.

| File | Capitals | Small letters | For |
|---|---|---|---|
| `FujiSans-10.pf`, `FujiSans-Bold-10.pf` | 7 rows | 5 rows | text |
| `FujiSans-12.pf`, `FujiSans-Bold-12.pf` | 8 rows | 6 rows | larger text |
| `FujiSans-14.pf`, `FujiSans-Bold-14.pf` | 10 rows | 7 rows | headings |
| `FujiSans-16.pf` | 11 rows | 7 rows | titles |
| `FujiSans-Bold-16.pf` | 11 rows | 8 rows | titles |

The digits of each font all have the same width. The drawings are in [`src`](src), as text. To change one, edit
it and compile it again:

    python3 tools/txt2pf.py -o fonts/proportional fonts/proportional/src/*.txt

## Licenses

Except for Fuji Sans, the fonts are not under propfont's MIT license. They can be used, changed and sold for free, but a program
that includes one has to come with the copyright and permission notices in the `COPYING` file for it.

## Making them again

The fonts from the X Window System, and Courier, were made by [`tools/x11fonts.sh`](../../tools/x11fonts.sh) from these packages at
<https://www.x.org/archive/individual/font/>, unpacked:

    tools/x11fonts.sh font-adobe-75dpi-1.0.4 font-adobe-100dpi-1.0.4 font-bitstream-75dpi-1.0.4

The 11 and 17 pixel sizes, and Symbol 14, are from the 100 dpi package.
