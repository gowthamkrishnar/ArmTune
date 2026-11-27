; Exercises instructions clang does not emit for the benchmark, for the lifter-vs-CPU test.
; uint32_t mix(uint32_t x, uint32_t y)
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_mix
	.p2align	2
_mix:
	stp	x29, x30, [sp, #-32]!
	str	x19, [sp, #16]
	mov	w19, w1
	eor	w8, w0, w1, ror #7
	add	w8, w8, w1, lsl #3
	rbit	w9, w8
	clz	w10, w9
	extr	w11, w8, w9, #13
	bfi	w11, w10, #4, #6
	ubfx	w12, w11, #3, #9
	sbfx	w13, w8, #5, #11
	cmp	w12, w13
	csneg	w14, w12, w13, gt
	ccmp	w0, w1, #4, ne
	cinc	w14, w14, lo
	umull	x15, w8, w11
	umulh	x16, x15, x15
	smulh	x17, x15, x16
	adds	x15, x15, x16
	adc	x17, x17, xzr
	str	x15, [sp, #24]
	ldr	w2, [sp, #28]
	ldrsb	w6, [sp, #25]
	rev16	w3, w14
	fmov	s0, w8
	cnt	v0.8b, v0.8b
	uaddlv	h0, v0.8b
	fmov	w4, s0
	movi	v1.2d, #0
	mov	v1.s[0], w0
	mov	v1.s[1], w19
	addp	d2, v1.2d
	fmov	x5, d2
	umov	w9, v1.b[5]
	sdiv	w7, w8, w1
	udiv	w10, w0, w14
	msub	w10, w10, w14, w0
	movk	w12, #0xbeef, lsl #16
	tst	w0, #0xff00
	csetm	w13, eq
	eor	w0, w3, w4
	add	w0, w0, w5
	add	w0, w0, w6
	eor	w0, w0, w7
	add	w0, w0, w17
	add	w0, w0, w2
	eor	w0, w0, w9, lsl #3
	add	w0, w0, w10
	eor	w0, w0, w12
	add	w0, w0, w13
	sub	w0, w0, w19
	ldr	x19, [sp, #16]
	ldp	x29, x30, [sp], #32
	ret
