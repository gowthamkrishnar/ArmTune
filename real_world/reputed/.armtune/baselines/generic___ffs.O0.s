	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_generic___ffs                  ; -- Begin function generic___ffs
	.p2align	2
_generic___ffs:                         ; @generic___ffs
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	x0, [sp, #8]
	str	xzr, [sp]
	ldr	w8, [sp, #8]
                                        ; kill: def $x8 killed $w8
	cbnz	x8, LBB0_2
	b	LBB0_1
LBB0_1:
	ldr	x8, [sp]
	add	x8, x8, #32
	str	x8, [sp]
	ldr	x8, [sp, #8]
	lsr	x8, x8, #32
	str	x8, [sp, #8]
	b	LBB0_2
LBB0_2:
	ldrh	w8, [sp, #8]
                                        ; kill: def $x8 killed $w8
	cbnz	x8, LBB0_4
	b	LBB0_3
LBB0_3:
	ldr	x8, [sp]
	add	x8, x8, #16
	str	x8, [sp]
	ldr	x8, [sp, #8]
	lsr	x8, x8, #16
	str	x8, [sp, #8]
	b	LBB0_4
LBB0_4:
	ldrb	w8, [sp, #8]
                                        ; kill: def $x8 killed $w8
	cbnz	x8, LBB0_6
	b	LBB0_5
LBB0_5:
	ldr	x8, [sp]
	add	x8, x8, #8
	str	x8, [sp]
	ldr	x8, [sp, #8]
	lsr	x8, x8, #8
	str	x8, [sp, #8]
	b	LBB0_6
LBB0_6:
	ldr	x8, [sp, #8]
	and	x8, x8, #0xf
	cbnz	x8, LBB0_8
	b	LBB0_7
LBB0_7:
	ldr	x8, [sp]
	add	x8, x8, #4
	str	x8, [sp]
	ldr	x8, [sp, #8]
	lsr	x8, x8, #4
	str	x8, [sp, #8]
	b	LBB0_8
LBB0_8:
	ldr	x8, [sp, #8]
	and	x8, x8, #0x3
	cbnz	x8, LBB0_10
	b	LBB0_9
LBB0_9:
	ldr	x8, [sp]
	add	x8, x8, #2
	str	x8, [sp]
	ldr	x8, [sp, #8]
	lsr	x8, x8, #2
	str	x8, [sp, #8]
	b	LBB0_10
LBB0_10:
	ldr	x8, [sp, #8]
                                        ; kill: def $w8 killed $w8 killed $x8
	tbnz	w8, #0, LBB0_12
	b	LBB0_11
LBB0_11:
	ldr	x8, [sp]
	add	x8, x8, #1
	str	x8, [sp]
	b	LBB0_12
LBB0_12:
	ldr	x0, [sp]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
