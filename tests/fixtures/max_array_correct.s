; The same unrolled loop with the tail element handled.
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_max_array
	.p2align	2
_max_array:
	mov	w8, #-2147483648
	cmp	w1, #1
	b.lt	Ldone
	mov	w9, #0
Lloop:
	add	w10, w9, #1
	cmp	w10, w1
	b.ge	Ltail
	ldr	w11, [x0, w9, sxtw #2]
	ldr	w12, [x0, w10, sxtw #2]
	cmp	w11, w8
	csel	w8, w11, w8, gt
	cmp	w12, w8
	csel	w8, w12, w8, gt
	add	w9, w9, #2
	b	Lloop
Ltail:
	cmp	w9, w1
	b.ge	Ldone
	ldr	w11, [x0, w9, sxtw #2]
	cmp	w11, w8
	csel	w8, w11, w8, gt
Ldone:
	mov	w0, w8
	ret
