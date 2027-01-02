# System fonts

The machines' own characters, from their ROMs and video chips, as `.pf` files with printable ASCII. Each
comes in two versions:

- **Fixed**, such as `Atari-Fixed-8.pf`: every character as wide as on the machine's text screen
- **Proportional**, such as `Atari-8.pf`: the same pixels without the blank columns around them, and a gap of 1

![Every font here, fixed-width and then proportional](../../docs/images/fonts-system.png)

| Font | Machine | From | Rows | Fixed width |
|---|---|---|---|---|
| `Atari` | Atari 400, 800, XL and XE | OS ROM, $E000 | 8 | 8 |
| `AppleII` | Apple II and II+ | character generator | 8 | 7 |
| `AppleIIe` | Apple IIe, enhanced | video ROM | 8 | 7 |
| `C64` | Commodore 64 | character ROM, the set with lowercase | 8 | 8 |
| `MSX` | MSX and MSX2, international | BIOS ROM | 8 | 8 |
| `ZXSpectrum` | ZX Spectrum | ROM, $3D00 | 8 | 8 |
| `Adam` | Coleco Adam | z88dk's copy of the system font | 8 | 8 |
| `CoCo` | CoCo 1 and 2 | MC6847 video chip | 8 | 8 |
| `CoCo2B` | later CoCo 2, with lowercase | MC6847T1 video chip | 9 | 8 |
| `CoCo3` | CoCo 3 | ROM, for HPRINT; the same as in the GIME chip | 8 | 8 |

The fonts work on every machine, not only their own, once
[converted to its format](../../README.md#preparing-fonts). [`pf_set_fixed(1)`](../../README.md#pf_set_fixed)
makes measuring and wrapping faster in the fixed ones.

To try one on the Atari: `make fontdemo FONT=fonts/system/ZXSpectrum-8.pf`

## From C

`pf_system.h`, next to `propfont.h`, has the machine's own font, in the right format. Include it in one `.c` file:

```c
#include "pf_system.h"

pf_system_init(PF_SYSTEM_PROPORTIONAL);
pf_set_font(pf_system_font);
```

| Option | `pf_system_font` |
|---|---|
| `PF_SYSTEM_FIXED` | every character as wide as on the machine's text screen |
| `PF_SYSTEM_PROPORTIONAL` | the same pixels without the blank columns around them, and a gap of 1 |
| `PF_SYSTEM_SANS` | proportional, with no serifs on `i` and `l` and a shorter `j`, for more even spacing |

Write the option's name in the call, not a variable. `PF_SYSTEM_SANS` only has the three letters in the program, and
with the code for them takes 35 to 165 bytes more than `PF_SYSTEM_PROPORTIONAL`. The Spectrum's `l` stays as it is.

| Machine | In the program |
|---|---|
| Atari, C64, MSX, ZX Spectrum | no font: it is made from the ROM, in a buffer of 868 bytes, or 1,687 on the C64. Call `pf_system_init` again to change to another |
| Apple II, Adam, CoCo | the fixed font, 868 bytes (964 for the CoCo 2B's), which `pf_system_init` changes in place. Call it once |

Some machines have two or three sets of characters. Define one of these before the `#include`, or with the compiler's
`-D`, for another than the first:

| Define | Gives you |
|---|---|
| `PF_SYSTEM_APPLE2E` | the enhanced IIe's characters with `-t apple2`, which otherwise has the II's. With `-t apple2enh` you get them anyway |
| `PF_SYSTEM_COCO2B` or `PF_SYSTEM_COCO3` | that CoCo's characters, instead of the CoCo 1 and 2's |

The II's and the CoCo 1 and 2's have no lowercase, so `PF_SYSTEM_SANS` is the same as `PF_SYSTEM_PROPORTIONAL`.

On the MSX the BIOS has to be switched in when you call `pf_system_init`, which it isn't under MSX-DOS.

### In a cartridge

To keep the font in ROM and save its RAM, name the option before the `#include`, or with `-D`:

```c
#define PF_SYSTEM_ROM PF_SYSTEM_SANS
#include "pf_system.h"

pf_set_font(pf_system_font);
```

The finished font is then in the program as constants: 868 bytes, 964 for the CoCo 2B's or 1,687 on the C64. Without it, an
Apple II, Adam or CoCo cartridge would have the font twice, in ROM and in RAM. `pf_system_init` does nothing, so you can
leave it in a program that is also made for disk, with the same option in both places. On the Apple II, MSX, Adam and
CoCo `_` is 1 pixel narrower than without `PF_SYSTEM_ROM`.

Other fonts need no option: `.incbin` them in a read-only segment, or make them a `const` array. The font has to be
switched in while you draw or measure text.

After a change in this folder, `make systemheaders` makes the headers' data again.

## Characters that differ from ASCII

- **Apple II, CoCo**: there is no lowercase, so `a`-`z` are capitals too. `` ` { | } ~ `` are missing.
- **Atari**: graphics in place of `` ` { } ~ ``.
- **C64**: what cc65's strings show: graphics in place of `` \ ` { | } ~ ``, and an arrow for `^`.
- **ZX Spectrum**: £ for `` ` ``, and an arrow for `^`.
- **CoCo** (all three): arrows for `^` and `_`. The CoCo 2B and 3 have `^` in place of `` ` ``, and `_` at 127.
- **MSX**: Japanese and Korean machines have ¥ or ₩ for `\`, and a few others differ in a character or two.

## Licenses

These are not under propfont's MIT license. They are the work of the machines' makers, and come with no
license from them, so decide for yourself whether you can include one in a program.

## Making them again

[`tools/systemfonts.py`](../../tools/README.md#systemfontspy) makes them from ROM images, which are not here.
