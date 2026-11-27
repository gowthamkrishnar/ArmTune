.section	__TEXT,__text,regular,pure_instructions
	.globl	_fmix64
	.p2align	4
_fmix64:
	mov	x9, #0xec53
	mov	x10, #0x8ccd
	movk	x9, #0x1a85, lsl #16
	movk	x10, #0xed55, lsl #16
	movk	x9, #0xb9fe, lsl #32
	movk	x10, #0xafd7, lsl #32
	movk	x9, #0xc4ce, lsl #48
	movk	x10, #0xff51, lsl #48
	eor	x8, x0, x0, lsr #33
	mul	x8, x8, x10
	eor	x8, x8, x8, lsr #33
	mul	x8, x8, x9
	eor	x0, x8, x8, lsr #33
	ret
