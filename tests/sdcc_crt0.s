; Startup for run_sdcc.py's programs, both the one in z88dk-ticks and the MSX cartridge:
; set the stack, copy the library (and anything else initialized) to RAM, call main.
; The linker defines __stack_top, and places _INITIALIZED, with _DATA after it.
	.module	sdcc_crt0
	.globl	_main, __stack_top
	.globl	l__INITIALIZER, s__INITIALIZER, s__INITIALIZED

	; the order of the areas
	.area	_CODE
	di
	ld	sp, #__stack_top
	ld	bc, #l__INITIALIZER
	ld	a, b
	or	a, c
	jr	Z, start
	ld	hl, #s__INITIALIZER
	ld	de, #s__INITIALIZED
	ldir
start:
	call	_main
stop:
	jr	stop

	.area	_HOME
	.area	_INITIALIZER
	.area	_GSINIT
	.area	_GSFINAL
	.area	_INITIALIZED
	.area	_DATA
	.area	_BSEG
	.area	_BSS
	.area	_HEAP
