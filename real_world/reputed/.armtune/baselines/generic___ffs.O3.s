	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_generic___ffs                  ; -- Begin function generic___ffs
	.p2align	2
_generic___ffs:                         ; @generic___ffs
	.cfi_startproc
; %bb.0:
	lsr	x8, x0, #32
	tst	x0, #0xffffffff
	csel	x8, x8, x0, eq
	mov	w9, #32                         ; =0x20
	csel	x9, x9, xzr, eq
	orr	x10, x9, #0x10
	lsr	x11, x8, #16
	tst	x8, #0xffff
	csel	x8, x11, x8, eq
	csel	x9, x10, x9, eq
	orr	x10, x9, #0x8
	lsr	x11, x8, #8
	tst	x8, #0xff
	csel	x8, x11, x8, eq
	csel	x9, x10, x9, eq
	orr	x10, x9, #0x4
	lsr	x11, x8, #4
	tst	x8, #0xf
	csel	x8, x11, x8, eq
	csel	x9, x10, x9, eq
	add	x10, x9, #2
	lsr	w11, w8, #2
	tst	x8, #0x3
	csel	w8, w11, w8, eq
	mvn	w8, w8
	csel	x9, x10, x9, eq
	and	x8, x8, #0x1
	add	x0, x8, x9
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
