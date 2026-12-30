# Fixed-width fonts

Bitmap fonts designed with one width for all characters, as `.pf` files with printable ASCII. The pixels
and spacing are the originals'.

![Every font here: Cherry, Departure Mono and Courier, in all sizes and styles](../../docs/images/fonts-mono.png)

| Family | Sizes | Character width in pixels | Styles | License |
|---|---|---|---|---|
| Cherry | 10, 11, 12, 13 | 6, 6, 7, 7 | regular, Bold | `COPYING.cherry` (MIT) |
| Departure Mono | 11 | 7 | regular | `COPYING.departure-mono` (SIL Open Font License 1.1) |
| Courier | 8, 10, 11, 12, 14, 17 | 5, 6, 6, 7, 9, 10 ([not all characters](#courier)) | regular, Bold, Oblique, BoldOblique | `COPYING.adobe` |

The size is the number of rows, but in Courier it is the nominal one: Courier-17 has 15 rows.

[`pf_set_fixed(1)`](../../README.md#pf_set_fixed) makes measuring and
wrapping faster in Cherry, Departure Mono and some of Courier.

To try one on the Atari: `make fontdemo FONT=fonts/mono/DepartureMono-11.pf` (the demo takes 8 to 12 rows)

## Courier

In most of these files some characters are wider than the rest, by 1 to 3 pixels, because their pixels go
past the character's own width in the original. Only Courier-11, Courier-12, Courier-14, Courier-17 and
Courier-Bold-17 have the same width throughout. Don't use `pf_set_fixed(1)` with the others: it would
measure them wrong.

Courier-14 and Courier-17, in all styles, have too many wide characters for PETSCII order, so `pfpet.py`
refuses them. On the C64 they need [ASCII strings](../../README.md#commodore-64). All the other fonts here
convert for every machine.

## Licenses

The fonts are not under propfont's MIT license. They can be used, changed and sold as part of a program for
free, but a program that includes one has to come with the copyright and license or permission notices in the
`COPYING` file for it. Departure Mono can't be sold by itself, and changed versions of it have
to stay under its license.

## Making them again

Courier is made by [`tools/x11fonts.sh`](../../tools/x11fonts.sh), together with the
[proportional fonts](../proportional/README.md#making-them-again) from the X Window System. The others were
made with [`tools/bdf2pf.py`](../../tools/README.md#bdf2pfpy), without `--fixed`, and renamed:

- Cherry, by camille: the `.bdf` files of version 1.4 from <https://github.com/turquoise-hexagon/cherry>.
  `cherry-10-r.bdf` is `Cherry-10.pf`, and `cherry-10-b.bdf` is `Cherry-Bold-10.pf`.
- Departure Mono, by Helena Zhang: `DepartureMono-Regular-11px.bdf`, which FontPixel.com converted from
  the TrueType font at <https://github.com/rektdeckard/departure-mono>.
