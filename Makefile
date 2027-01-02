# propfont: proportional text for the Atari 8-bit, Apple II, C64, MSX, ZX Spectrum, Coleco Adam and CoCo.
# make builds everything that the installed compilers can: cc65 for atari, apple2 and c64,
# z88dk for msx, zx and adam, cmoc and lwtools for coco. make TARGET=zx (or another) builds
# only that library, as build/propfont-$(TARGET).lib (libpropfont-coco.a for coco). TARGET=atari-all,
# msx-all and coco-all are the ones with all of the machine's bitmap modes. The header is propfont.h in src/cc65,
# src/z88dk or src/cmoc. The version for MADS in src/mads is source to include, with nothing to
# build but its demos.
# All but the apple2 and coco libraries come with fewer shift tables, for less memory and speed:
# propfont-atari-2k.lib has half of them, and propfont-atari-0k.lib none. The coco has only
# libpropfont-coco-0k.a.
# For SDCC there are propfont-sdcc-msx.lib and propfont-sdcc-zx.lib (TARGET=sdcc-msx, sdcc-zx), made
# from z88dk's libraries, so they need z88dk to build but not to use.
BUILD   = build
TARGETS = atari apple2 c64
ZTARGETS = msx zx adam
LIB     = $(BUILD)/propfont-atari.lib
A2      = $(BUILD)/apple2
A2LIB   = $(BUILD)/propfont-apple2.lib
C64     = $(BUILD)/c64
C64LIB  = $(BUILD)/propfont-c64.lib
SMALL   = $(foreach target,atari c64,$(foreach tables,2 0,$(BUILD)/propfont-$(target)-$(tables)k.lib))
# The library for all of the Atari's bitmap modes
ALLLIB  = $(BUILD)/propfont-atari-all.lib
# and of the MSX's
MSXALL  = $(BUILD)/propfont-msx-all.lib
ZSMALL  = $(foreach target,$(ZTARGETS),$(foreach tables,2 0,$(BUILD)/propfont-$(target)-$(tables)k.lib))
CORE    = src/cc65
ZCORE   = src/z88dk
SDCCTARGETS = msx zx
SDCCLIBS = $(foreach target,$(SDCCTARGETS),$(BUILD)/propfont-sdcc-$(target).lib $(foreach tables,2 0,$(BUILD)/propfont-sdcc-$(target)-$(tables)k.lib)) $(BUILD)/propfont-sdcc-msx-all.lib
COCO    = $(BUILD)/coco
# The name that cmoc -l looks for
COCOLIB = $(BUILD)/libpropfont-coco.a
COCOSMALL = $(BUILD)/libpropfont-coco-0k.a
# With the CoCo 3's modes too
COCOALL = $(BUILD)/libpropfont-coco-all.a
CCORE   = src/cmoc
# The assembler for the MADS version, if it is not on PATH: make madsdemo MADS=path/to/mads
MADS    = mads
# cmoc and lwtools can also be in the defoogi container
ifeq ($(shell command -v lwasm),)
DEFOOGI = defoogi
endif

ifdef TARGET
ANYTARGET = $(TARGETS) atari-all $(ZTARGETS) msx-all $(SDCCTARGETS:%=sdcc-%) sdcc-msx-all coco coco-all
ifeq ($(filter $(TARGET),$(ANYTARGET)),)
$(error TARGET must be one of: $(ANYTARGET))
endif
# With MODES="8 15", say, a library for only those graphics modes, by the numbers that
# pf_set_graphics takes, and with TABLES=2 or 0 with fewer shift tables: build/propfont-atari-8-15.lib
ifdef MODES
MACHINE = $(TARGET:sdcc-%=%)
MODES_atari = 6 7 8 14 15
MODES_msx   = 2 4 5 6 7 8
MODES_coco  = 0 1 2 3 4
ifneq ($(filter-out $(MODES_$(MACHINE)),$(MODES)),)
$(error MODES can be: $(if $(MODES_$(MACHINE)),$(MODES_$(MACHINE)),only for TARGET=atari, msx, sdcc-msx or coco))
endif
empty =
CUSTOM = $(MACHINE)-$(subst $(empty) ,-,$(strip $(MODES)))$(if $(TABLES),-$(TABLES)k)
# What defines each, where some are drawn alike
FLAG_atari = PF_GR$(if $(filter 7 15,$(1)),15,8)
FLAG_msx   = PF_SCREEN$(if $(filter 2 4,$(1)),2,$(1))
FLAG_coco  = $(if $(filter 0,$(1)),PF_PMODE4,PF_HSCREEN$(1))
CUSTOMFLAGS = $(sort $(foreach mode,$(MODES),$(call FLAG_$(MACHINE),$(mode)))) $(TABLES:%=PF_TABLES=%)
all: $(BUILD)/$(if $(filter coco,$(TARGET)),libpropfont-$(CUSTOM).a,propfont-$(filter sdcc,$(subst -, ,$(TARGET)))$(if $(filter sdcc-%,$(TARGET)),-)$(CUSTOM).lib)
else
all: $(if $(filter coco,$(TARGET)),$(COCOLIB),$(if $(filter coco-all,$(TARGET)),$(COCOALL),$(BUILD)/propfont-$(TARGET).lib))
endif
else
all: $(LIB) $(BUILD)/demo.xex $(BUILD)/hello.xex $(BUILD)/intl.xex $(BUILD)/styles.xex $(BUILD)/wrap.xex $(BUILD)/color.xex $(A2LIB) $(C64LIB) $(SMALL) $(ALLLIB)
ifneq ($(shell command -v z88dk-z80asm),)
all: $(ZTARGETS:%=$(BUILD)/propfont-%.lib) $(MSXALL) $(ZSMALL)
ifneq ($(shell command -v sdasz80),)
all: $(SDCCLIBS)
endif
endif
ifneq ($(shell command -v lwasm),)
all: $(COCOLIB) $(COCOSMALL) $(COCOALL)
endif
ifneq ($(shell command -v "$(MADS)"),)
all: madsdemo
endif
endif

# A library is the shared core and the target's own pf_*.s. $(call library,target,name,options)
define library
$(BUILD)/$(2)/%.o: $(CORE)/%.s $(wildcard $(CORE)/*.inc src/$(1)/*.inc)
	@mkdir -p $$(@D)
	ca65 -t $(1) $(3) -I $(CORE) -o $$@ $$<
$(BUILD)/$(2)/%.o: src/$(1)/%.s $(wildcard $(CORE)/*.inc)
	@mkdir -p $$(@D)
	ca65 -t $(1) $(3) -I $(CORE) -o $$@ $$<
$(BUILD)/propfont-$(2).lib: $(patsubst %.s,$(BUILD)/$(2)/%.o,$(notdir $(wildcard src/$(1)/pf_*.s $(CORE)/*.s)))
	rm -f $$@
	ar65 a $$@ $$^
endef
$(foreach target,$(TARGETS),$(eval $(call library,$(target),$(target))))
$(foreach target,atari c64,$(foreach tables,2 0,$(eval $(call library,$(target),$(target)-$(tables)k,-D PF_TABLES=$(tables)))))
$(eval $(call library,atari,atari-all,-D PF_ALL))

# The z88dk ones, with the names that zcc defines for the targets
MACHINE_msx = __MSX__
MACHINE_zx  = __SPECTRUM__
MACHINE_adam = __ADAM__
ZSOURCES = $(wildcard $(ZCORE)/p*.asm)
ZINCLUDES = $(wildcard $(ZCORE)/*.inc src/msx/*.inc)
# $(call zlibrary,target,name,options,more sources)
define zlibrary
$(BUILD)/propfont-$(2).lib: $(ZSOURCES) $(4) $(ZINCLUDES) src/$(1)/screen.inc
	@mkdir -p $(BUILD)/$(2)
	z88dk-z80asm -x=$$@ -O=$(BUILD)/$(2) -D$(MACHINE_$(1)) $(3) -I$(ZCORE) $(ZSOURCES) $(4)
endef
$(foreach target,$(ZTARGETS),$(eval $(call zlibrary,$(target),$(target))))
$(foreach target,$(ZTARGETS),$(foreach tables,2 0,$(eval $(call zlibrary,$(target),$(target)-$(tables)k,-DPF_TABLES=$(tables)))))

$(eval $(call zlibrary,msx,msx-all,-DPF_ALL,$(wildcard src/msx/pf_screen*.asm)))

ifdef MODES
ifeq ($(MACHINE),atari)
$(eval $(call library,atari,$(CUSTOM),$(CUSTOMFLAGS:%=-D %)))
endif
ifeq ($(MACHINE),msx)
$(eval $(call zlibrary,msx,$(CUSTOM),$(CUSTOMFLAGS:%=-D%),$(patsubst PF_SCREEN%,src/msx/pf_screen%.asm,$(filter PF_SCREEN%,$(CUSTOMFLAGS)))))
$(BUILD)/propfont-sdcc-$(CUSTOM).lib: $(BUILD)/propfont-$(CUSTOM).lib tools/sdcclib.py
	python3 tools/sdcclib.py $< $@ $(BUILD)/sdcc-$(CUSTOM)
endif
endif

# The same code for SDCC
$(SDCCLIBS): $(BUILD)/propfont-sdcc-%.lib: $(BUILD)/propfont-%.lib tools/sdcclib.py
	python3 tools/sdcclib.py $< $@ $(BUILD)/sdcc-$*

COCOOBJECTS = propfont.o propfont_c.o pf_style.o pf_style_c.o \
  pf_wrap.o pf_wrap_c.o pf_wrap_styled.o pf_wrap_styled_c.o \
  pf_box.o pf_box_c.o pf_box_styled.o pf_box_styled_c.o
# $(call cocolibrary,directory,library,options)
define cocolibrary
$(1)/%.o: $(CCORE)/%.asm $(wildcard $(CCORE)/*.inc)
	@mkdir -p $(1)
	$(DEFOOGI) lwasm --format=obj --pragma=forwardrefmax $(3) -I$(CCORE) -o $$@ $$<
$(2): $(addprefix $(1)/,$(COCOOBJECTS))
	rm -f $$@
	$(DEFOOGI) lwar -c $$@ $$^
endef
$(eval $(call cocolibrary,$(COCO),$(COCOLIB)))
$(eval $(call cocolibrary,$(BUILD)/coco-0k,$(COCOSMALL),-DPF_TABLES=0))
$(eval $(call cocolibrary,$(BUILD)/coco-all,$(COCOALL),-DPF_ALL))

ifeq ($(MACHINE),coco)
$(eval $(call cocolibrary,$(BUILD)/$(CUSTOM),$(BUILD)/libpropfont-$(CUSTOM).a,$(CUSTOMFLAGS:%=-D%)))
endif

$(BUILD)/demo.xex: demos/atari/demo.s demos/atari/demo.cfg $(LIB)
	ca65 -t atari -I $(CORE) -o $(BUILD)/demo.o demos/atari/demo.s
	ld65 -C demos/atari/demo.cfg -m $(BUILD)/demo.map -o $@ $(BUILD)/demo.o $(LIB)

# GR.8 needs 8K at the top of memory, where cc65 would put its stack.
$(BUILD)/hello.xex $(BUILD)/intl.xex $(BUILD)/styles.xex $(BUILD)/wrap.xex: $(BUILD)/%.xex: demos/atari/%.c $(CORE)/propfont.h $(CORE)/pf_style.h $(CORE)/pf_wrap.h $(LIB)
	cl65 -t atari -O -I $(CORE) -Wl -D,__RESERVED_MEMORY__=0x2000 -o $@ --obj-path $(BUILD) $< $(LIB)
	@rm -f $(<:.c=.o)

# Text in color, in GRAPHICS 15
colordemo: $(BUILD)/color.xex
$(BUILD)/color.xex: demos/atari/color.c $(CORE)/propfont.h $(CORE)/pf_style.h $(CORE)/pf_wrap.h $(ALLLIB) \
  fonts/proportional/Helvetica-Bold-12.pf fonts/proportional/Helvetica-8.pf
	@mkdir -p $(BUILD)/color
	printf '.export _title, _body\n.rodata\n_title: .incbin "Helvetica-Bold-12.pf"\n_body: .incbin "Helvetica-8.pf"\n' \
	  > $(BUILD)/color/fonts.s
	cl65 -t atari -O -I $(CORE) --bin-include-dir fonts/proportional --obj-path $(BUILD)/color \
	  -Wl -D,__RESERVED_MEMORY__=0x2000 -o $@ demos/atari/color.c $(BUILD)/color/fonts.s $(ALLLIB)

# The MADS demos, build/mads/hello.xex and wrap.xex
madsdemo: $(BUILD)/mads/hello.xex $(BUILD)/mads/wrap.xex
$(BUILD)/mads/%.xex: demos/mads/%.asm $(wildcard src/mads/*.asm)
	@mkdir -p $(@D)
	"$(MADS)" $< -i:src/mads -o:$@

# The demo with another font: make fontdemo FONT=file.pf (8-12 rows, ASCII)
fontdemo: $(LIB)
	@test -f "$(FONT)" || { echo "usage: make fontdemo FONT=file.pf"; exit 1; }
	@mkdir -p $(BUILD)/fontdemo
	cp "$(FONT)" $(BUILD)/fontdemo/font.pf
	ca65 -t atari -I $(CORE) --bin-include-dir $(BUILD)/fontdemo -D FONTFILE \
	  -D LH=$$(( $$(od -An -tu1 -N1 $(BUILD)/fontdemo/font.pf) & 127 )) -o $(BUILD)/fontdemo/demo.o demos/atari/demo.s
	ld65 -C demos/atari/demo.cfg -o $(BUILD)/fontdemo.xex $(BUILD)/fontdemo/demo.o $(LIB)

# A line in each of several fonts: make sizesdemo FONTS="one.pf two.pf" (no spaces in names)
# There is room for about 22K of fonts. It loads at $1D00, just above DOS 2.5.
sizesdemo: $(LIB)
	@test -n "$(FONTS)" || { echo 'usage: make sizesdemo FONTS="one.pf two.pf"'; exit 1; }
	@mkdir -p $(BUILD)/sizes
	@{ printf '.export _fonts, _names\n.rodata\n'; n=0; list=; \
	  for f in $(FONTS); do \
	    cp "$$f" $(BUILD)/sizes/$$n.pf || exit 1; \
	    echo "f$$n: .incbin \"$$n.pf\""; \
	    echo "n$$n: .byte \"$$(basename "$$f" .pf | tr '_-' '  ')\", 0"; \
	    list="$$list $$n"; n=$$((n+1)); \
	  done; \
	  echo "_fonts:"; for n in $$list; do echo "  .addr f$$n"; done; echo "  .addr 0"; \
	  echo "_names:"; for n in $$list; do echo "  .addr n$$n"; done; } > $(BUILD)/sizes/fonts.s
	cl65 -t atari -O --start-addr 0x1D00 -I $(CORE) --bin-include-dir $(BUILD)/sizes --obj-path $(BUILD)/sizes \
	  -Wl -D,__RESERVED_MEMORY__=0x2000,-D,__STACKSIZE__=0x200 -m $(BUILD)/sizes/map \
	  -o $(BUILD)/fontdemo-sizes.xex demos/atari/sizes.c $(BUILD)/sizes/fonts.s $(LIB)
	@rm -f demos/atari/sizes.o $(BUILD)/sizes/fonts.o

# The international characters in another font: make intldemo FONT=file.pf (up to 14 rows,
# made by macfont.py --propfont --international)
intldemo: $(LIB)
	@test -f "$(FONT)" || { echo "usage: make intldemo FONT=file.pf"; exit 1; }
	@mkdir -p $(BUILD)/intl
	cp "$(FONT)" $(BUILD)/intl/font.pf
	printf '.export _font\n.rodata\n_font: .incbin "font.pf"\n' > $(BUILD)/intl/font.s
	cl65 -t atari -O -I $(CORE) -D FONTFILE --bin-include-dir $(BUILD)/intl --obj-path $(BUILD)/intl \
	  -Wl -D,__RESERVED_MEMORY__=0x2000 -o $(BUILD)/fontdemo-intl.xex demos/atari/intl.c $(BUILD)/intl/font.s $(LIB)
	@rm -f demos/atari/intl.o $(BUILD)/intl/font.o

# What the text styles do to a font: make stylesdemo FONT=file.pf (up to 16 rows, ASCII)
stylesdemo: $(LIB)
	@test -f "$(FONT)" || { echo "usage: make stylesdemo FONT=file.pf"; exit 1; }
	@mkdir -p $(BUILD)/styles
	cp "$(FONT)" $(BUILD)/styles/font.pf
	printf '.export _font, _font_name\n.rodata\n_font: .incbin "font.pf"\n_font_name: .byte "%s", 0\n' \
	  "$$(basename "$(FONT)" .pf | tr '_-' '  ')" > $(BUILD)/styles/font.s
	cl65 -t atari -O -I $(CORE) --bin-include-dir $(BUILD)/styles --obj-path $(BUILD)/styles \
	  -Wl -D,__RESERVED_MEMORY__=0x2000 -o $(BUILD)/fontdemo-styles.xex demos/atari/stylesfont.c $(BUILD)/styles/font.s $(LIB)
	@rm -f demos/atari/stylesfont.o $(BUILD)/styles/font.o

# The z88dk demos: make msxdemo, zxdemo or adamdemo FONT=file.pf (8-12 rows, ASCII)
# $(call zfont,target) makes what the demo includes
define zfont
	@test -f "$(FONT)" || { echo "usage: make $(1)demo FONT=file.pf"; exit 1; }
	python3 tools/pfcol.py "$(FONT)" $(BUILD)/$(1)/font.pfc
	echo "    defc LH = $$(( $$(od -An -tu1 -N1 $(BUILD)/$(1)/font.pfc) & 127 ))" > $(BUILD)/$(1)/build.inc
endef
# $(call zdemo,target,address) makes build/target/app.bin
define zdemo
	$(call zfont,$(1))
	z88dk-z80asm -b -m -r=$(2) -D$(MACHINE_$(1)) -I$(ZCORE) -I$(BUILD)/$(1) -O=$(BUILD)/$(1) -o=app.bin \
	  -L$(BUILD) -lpropfont-$(1) demos/z88dk/demo.asm
endef

# A 16K cartridge
msxdemo: $(BUILD)/propfont-msx.lib
	$(call zdemo,msx,0xD400)
	z88dk-z80asm -b -r=0x4000 -I$(BUILD)/msx -O=$(BUILD)/msx -o=demo.rom demos/msx/rom.asm
	cp $(BUILD)/msx/demo.rom $(BUILD)/fontdemo-msx.rom

# The MSX's accented or Cyrillic characters, in a 16K cartridge: make msxintldemo [FONT=file.pf]
# [CHARSET=brazilian or russian]. FONT is up to 14 rows, made by macfont.py --propfont --msx SET;
# without it, the characters are the machine's own.
CHARSET = international
msxintldemo: $(BUILD)/propfont-msx.lib
	@case "$(CHARSET)" in international|brazilian|russian) ;; \
	  *) echo "CHARSET must be international, brazilian or russian"; exit 1;; esac
	@test -z "$(FONT)" || test -f "$(FONT)" || { echo "no such file: $(FONT)"; exit 1; }
	@mkdir -p $(BUILD)/msxintl
	$(if $(FONT),python3 tools/pfcol.py "$(FONT)" $(BUILD)/msxintl/font.pfc)
	echo "$(if $(FONT),    defc FONTFILE = 1)" > $(BUILD)/msxintl/build.inc
	z88dk-z80asm -b -r=0xD400 -D__MSX__ $(if $(filter-out international,$(CHARSET)),-D$(shell echo $(CHARSET) | tr a-z A-Z)) \
	  -I$(ZCORE) -I$(BUILD)/msxintl -Idemos/msx -O=$(BUILD)/msxintl -o=app.bin -L$(BUILD) -lpropfont-msx demos/msx/intl.asm
	z88dk-z80asm -b -r=0x4000 -I$(BUILD)/msxintl -O=$(BUILD)/msxintl -o=demo.rom demos/msx/rom.asm
	cp $(BUILD)/msxintl/demo.rom $(BUILD)/fontdemo-msx-$(CHARSET).rom

# A cartridge made with SDCC, from the ROM's characters
sdccdemo: $(BUILD)/propfont-sdcc-msx.lib
	@mkdir -p $(BUILD)/sdccdemo
	sdasz80 -o $(BUILD)/sdccdemo/crt0.rel demos/sdcc/crt0.s
	sdcc -mz80 -D__MSX__ -I$(ZCORE) -c -o $(BUILD)/sdccdemo/hello.rel demos/sdcc/hello.c
	sdcc -mz80 --no-std-crt0 --code-loc 0x4000 --data-loc 0xC000 -o $(BUILD)/sdccdemo/hello.ihx \
	  $(BUILD)/sdccdemo/crt0.rel $(BUILD)/sdccdemo/hello.rel $<
	sdobjcopy -I ihex -O binary --gap-fill 0xFF --pad-to 0x8000 $(BUILD)/sdccdemo/hello.ihx $(BUILD)/hello-sdcc.rom

# A tape
zxdemo: $(BUILD)/propfont-zx.lib
	$(call zdemo,zx,0x8000)
	z88dk-appmake +zx -b $(BUILD)/zx/app.bin --org 32768 --blockname propfont -o $(BUILD)/fontdemo-zx.tap

# A tape image that boots
adamdemo: $(BUILD)/propfont-adam.lib
	$(call zfont,adam)
	zcc +coleco -subtype=adam -Ca-D__ADAM__ -Ca-I$(ZCORE) -Ca-I$(BUILD)/adam -L$(BUILD) -lpropfont-adam -m -create-app \
	  -o $(BUILD)/adam/demo demos/z88dk/demo.asm
	cp $(BUILD)/adam/demo.ddp $(BUILD)/fontdemo-adam.ddp

# The Apple II demo, for a ProDOS disk: make apple2demo FONT=file.pf (8-12 rows, ASCII)
# It starts at $4000, above the hi-res screen.
A2DEMO = demos/apple2/demo.c demos/apple2/demo_font.s demos/apple2/demo_frame.s
apple2demo: $(A2LIB)
	@test -f "$(FONT)" || { echo "usage: make apple2demo FONT=file.pf"; exit 1; }
	python3 tools/pf7.py "$(FONT)" $(A2)/font.pf7
	cl65 -t apple2 -C src/apple2/propfont.cfg -O --start-addr 0x4000 -I $(CORE) --bin-include-dir $(A2) --obj-path $(A2) \
	  -Ln $(A2)/demo.lbl -o $(BUILD)/fontdemo-apple2.a2s $(A2DEMO) $(A2LIB)
	@rm -f $(addsuffix .o,$(basename $(A2DEMO)))

$(BUILD)/hello-c64.prg: demos/c64/hello.c src/c64/propfont.cfg $(CORE)/propfont.h $(C64LIB)
	cl65 -t c64 -C src/c64/propfont.cfg -O -I $(CORE) -o $@ --obj-path $(C64) $< $(C64LIB)
	@rm -f $(<:.c=.o)

# The C64 demo: make c64demo FONT=file.pf (8-12 rows, ASCII)
C64DEMO = demos/c64/demo.c demos/c64/demo_font.s
c64demo: $(C64LIB)
	@test -f "$(FONT)" || { echo "usage: make c64demo FONT=file.pf"; exit 1; }
	python3 tools/pfpet.py "$(FONT)" $(C64)/font.pf
	cl65 -t c64 -C src/c64/propfont.cfg -O -I $(CORE) --bin-include-dir $(C64) --obj-path $(C64) \
	  -o $(BUILD)/fontdemo-c64.prg $(C64DEMO) $(C64LIB)
	@rm -f $(addsuffix .o,$(basename $(C64DEMO)))

# The CoCo demo, a binary for LOADM: make cocodemo FONT=file.pf (8-12 rows, ASCII)
cocodemo: $(COCOLIB)
	@test -f "$(FONT)" || { echo "usage: make cocodemo FONT=file.pf"; exit 1; }
	python3 tools/pfcol.py "$(FONT)" $(COCO)/font.pfc
	@mkdir -p $(COCO)/demo
	$(DEFOOGI) cmoc -I$(CCORE) --intdir=$(COCO)/demo -o $(BUILD)/fontdemo-coco.bin \
	  demos/coco/demo.c demos/coco/demo_font.asm -L$(BUILD) -lpropfont-coco

# The CoCo 3 demo, 640x192 with 2 colors: make coco3demo FONT=file.pf (8-12 rows, ASCII)
coco3demo: $(COCOALL)
	@test -f "$(FONT)" || { echo "usage: make coco3demo FONT=file.pf"; exit 1; }
	@mkdir -p $(BUILD)/coco3demo
	python3 tools/pfcol.py "$(FONT)" $(BUILD)/coco3demo/font.pfc
	$(DEFOOGI) cmoc -I$(CCORE) --intdir=$(BUILD)/coco3demo -o $(BUILD)/fontdemo-coco3.bin \
	  demos/coco/demo3.c demos/coco/demo3_font.asm -L$(BUILD) -lpropfont-coco-all

# And in 320x192 with 16 colors
color3demo: $(COCOALL)
	@mkdir -p $(BUILD)/color3
	python3 tools/pfcol.py fonts/proportional/Helvetica-Bold-12.pf $(BUILD)/color3/title.pfc
	python3 tools/pfcol.py fonts/proportional/Helvetica-8.pf $(BUILD)/color3/body.pfc
	$(DEFOOGI) cmoc -I$(CCORE) --intdir=$(BUILD)/color3 -o $(BUILD)/color3.bin \
	  demos/coco/color3.c demos/coco/color3_font.asm -L$(BUILD) -lpropfont-coco-all

# The C headers with the machines' own fonts, src/*/pf_system_*.h, after a change in fonts/system
systemheaders:
	tools/systemheaders.sh

# What a release has: for each machine a zip of its libraries, with all choices of shift tables,
# and their headers. This needs every compiler but MADS.
DISTLIBS = $(LIB) $(A2LIB) $(C64LIB) $(SMALL) $(ALLLIB) $(ZTARGETS:%=$(BUILD)/propfont-%.lib) $(MSXALL) $(ZSMALL) $(SDCCLIBS) $(COCOLIB) $(COCOSMALL) $(COCOALL)
DISTHEADERS = propfont pf_style pf_wrap
# And the machine's own font: $(call systemheaders,directory,machine)
systemheaders = $(1)/pf_system.h $(wildcard $(1)/pf_system_$(2)*.h)
# $(call pack,name,files) makes build/dist/propfont-name-version.zip
define pack
	@set -e; name=propfont-$(1)-$$($(MAKE) -s --no-print-directory version); \
	  mkdir $(BUILD)/dist/$$name; cp $(2) README.md LICENSE $(BUILD)/dist/$$name; \
	  cd $(BUILD)/dist; zip -qr $$name.zip $$name; rm -r $$name; echo $$name.zip

endef
dist: version $(DISTLIBS)
	rm -rf $(BUILD)/dist
	@mkdir -p $(BUILD)/dist
	$(foreach t,atari apple2 c64,$(call pack,$(t),$(filter $(BUILD)/propfont-$(t)%,$(DISTLIBS)) $(wildcard src/$(t)/*.cfg) $(foreach h,$(DISTHEADERS),$(CORE)/$(h).h $(CORE)/$(h).inc) $(call systemheaders,$(CORE),$(t))))
	$(foreach t,$(ZTARGETS),$(call pack,$(t),$(filter $(BUILD)/propfont-$(t)%,$(DISTLIBS)) $(foreach h,$(DISTHEADERS),$(ZCORE)/$(h).h $(ZCORE)/$(h).inc) $(call systemheaders,$(ZCORE),$(t))))
	$(foreach t,$(SDCCTARGETS:%=sdcc-%),$(call pack,$(t),$(filter $(BUILD)/propfont-$(t)%,$(DISTLIBS)) $(DISTHEADERS:%=$(ZCORE)/%.h) $(call systemheaders,$(ZCORE),$(t:sdcc-%=%))))
	$(call pack,coco,$(COCOLIB) $(COCOSMALL) $(COCOALL) $(foreach h,$(DISTHEADERS),$(CCORE)/$(h).h $(CCORE)/$(h).inc) $(call systemheaders,$(CCORE),coco))
	$(call pack,mads,$(wildcard src/mads/*.asm))

# The version is in each header, as they are copied on their own. This checks that they agree.
version:
	@for f in $(CORE)/propfont.h $(CORE)/propfont.inc $(ZCORE)/propfont.h $(ZCORE)/propfont.inc \
	  $(CCORE)/propfont.h $(CCORE)/propfont.inc src/mads/propfont.asm; do \
	  echo $$(sed -nE 's/.*PF_VERSION_(MAJOR|MINOR|PATCH) *(=|equ)? *([0-9]+).*/\3/p' $$f) | tr ' ' .; \
	  sed -nE 's/.*PF_VERSION  *"(.*)".*/\1/p' $$f; \
	done | sort -u | { read v; if read other; then echo "versions differ: $$v, $$other"; exit 1; fi; echo $$v; }

test:
	python3 tests/run.py

# With fewer shift tables, the machines that need no emulator
test-tables:
	python3 tests/run.py --tables=2
	python3 tests/run.py --tables=0
	python3 tests/run_modes.py --tables=2
	python3 tests/run_modes.py --tables=0
	python3 tests/run_c64.py --tables=2
	python3 tests/run_c64.py --tables=0
	python3 tests/run_zx.py --tables=2
	python3 tests/run_zx.py --tables=0

test-mads:
	MADS="$(MADS)" python3 tests/run.py --mads
	MADS="$(MADS)" python3 tests/run_modes.py --mads
	MADS="$(MADS)" python3 tests/run_wrap.py --mads

test-apple2:
	python3 tests/run_apple2.py

test-c64:
	python3 tests/run_c64.py

test-msx:
	python3 tests/run_msx.py

test-adam:
	python3 tests/run_adam.py

test-zx:
	python3 tests/run_zx.py

# The MSX2's SCREEN 5 to 8
test-msx2:
	python3 tests/run_msx2.py

test-sdcc:
	python3 tests/run_sdcc.py

# The Atari's other graphics modes
test-modes:
	python3 tests/run_modes.py

test-wrap:
	python3 tests/run_wrap.py

test-coco:
	python3 tests/run_coco.py

# Without the shift tables. Not at the same time as test-coco: XRoar needs to run alone
test-coco-tables:
	python3 tests/run_coco.py --tables=0

# The CoCo 3's modes, on XRoar too: not at the same time as the CoCo's tests
test-coco3:
	python3 tests/run_coco3.py

clean:
	rm -rf $(BUILD)

.PHONY: all version dist test-tables test-coco-tables madsdemo colordemo test-modes fontdemo sizesdemo intldemo stylesdemo msxdemo msxintldemo sdccdemo zxdemo adamdemo apple2demo c64demo cocodemo coco3demo color3demo test test-mads test-apple2 test-c64 test-msx test-adam test-zx test-sdcc test-msx2 \
        test-wrap test-coco test-coco3 clean
