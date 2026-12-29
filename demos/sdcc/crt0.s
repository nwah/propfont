; Starts an SDCC program in an MSX cartridge at $4000. propfont needs what any SDCC startup code
; does: to copy _INITIALIZER to _INITIALIZED, as its code runs from RAM.
	.module crt0
	.globl _main, s__INITIALIZER, s__INITIALIZED, l__INITIALIZER
	.area _CODE
	.ascii "AB"
	.dw start
	.ds 12
start:
	di
	ld sp,#0xF380
	ld hl,#s__INITIALIZER
	ld de,#s__INITIALIZED
	ld bc,#l__INITIALIZER
	ld a,b
	or a,c
	jr z,copied
	ldir
copied:
	call gsinit
	ei
	call _main
stop:
	jr stop
; The order of the areas in memory: up to _GSFINAL in ROM, and the rest in RAM
	.area _HOME
	.area _RODATA
	.area _INITIALIZER
	.area _GSINIT
gsinit:
	.area _GSFINAL
	ret
	.area _DATA
	.area _INITIALIZED
	.area _BSS
	.area _HEAP
