; Wrong in a realistic way: unrolled by 2 but forgets the leftover element when
; n is odd and n > 1. Passes every fixed test in the spec; fuzzing should catch it.
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_max_array
	.p2align	2
_max_array:
	mov	w8, #-2147483648
	cmp	w1, #1
	b.lt	Ldone
	b.eq	Lone
	mov	w9, #0
Lloop:
	add	w10, w9, #1
	cmp	w10, w1
	b.ge	Ldone                  ; bug: a[n-1] is skipped when n is odd
	ldr	w11, [x0, w9, sxtw #2]
	ldr	w12, [x0, w10, sxtw #2]
	cmp	w11, w8
	csel	w8, w11, w8, gt
	cmp	w12, w8
	csel	w8, w12, w8, gt
	add	w9, w9, #2
	b	Lloop
Lone:
	ldr	w8, [x0]
Ldone:
	mov	w0, w8
	ret
