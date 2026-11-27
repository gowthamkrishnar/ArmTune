	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_min_array                      ; -- Begin function min_array
	.p2align	2
_min_array:                             ; @min_array
	.cfi_startproc
; %bb.0:
	cmp	w1, #1
	b.lt	LBB0_3
; %bb.1:
	mov	w9, w1
	cmp	w1, #3
	b.hi	LBB0_4
; %bb.2:
	mov	x10, #0                         ; =0x0
	mov	w8, #2147483647                 ; =0x7fffffff
	b	LBB0_13
LBB0_3:
	mov	w8, #2147483647                 ; =0x7fffffff
	mov	x0, x8
	ret
LBB0_4:
	cmp	w1, #16
	b.hs	LBB0_6
; %bb.5:
	mov	x10, #0                         ; =0x0
	mov	w8, #2147483647                 ; =0x7fffffff
	b	LBB0_10
LBB0_6:
	and	x10, x9, #0x7ffffff0
	add	x8, x0, #32
	mvni.4s	v0, #128, lsl #24
	mov	x11, x10
	mvni.4s	v1, #128, lsl #24
	mvni.4s	v2, #128, lsl #24
	mvni.4s	v3, #128, lsl #24
LBB0_7:                                 ; =>This Inner Loop Header: Depth=1
	ldp	q4, q5, [x8, #-32]
	ldp	q6, q7, [x8], #64
	smin.4s	v0, v4, v0
	smin.4s	v1, v5, v1
	smin.4s	v2, v6, v2
	smin.4s	v3, v7, v3
	subs	x11, x11, #16
	b.ne	LBB0_7
; %bb.8:
	smin.4s	v0, v0, v1
	smin.4s	v0, v0, v2
	smin.4s	v0, v0, v3
	sminv.4s	s0, v0
	fmov	w8, s0
	cmp	x10, x9
	b.eq	LBB0_15
; %bb.9:
	tst	x9, #0xc
	b.eq	LBB0_13
LBB0_10:
	mov	x11, x10
	and	x10, x9, #0x7ffffffc
	dup.4s	v0, w8
	sub	x8, x11, x10
	add	x11, x0, x11, lsl #2
LBB0_11:                                ; =>This Inner Loop Header: Depth=1
	ldr	q1, [x11], #16
	smin.4s	v0, v1, v0
	adds	x8, x8, #4
	b.ne	LBB0_11
; %bb.12:
	sminv.4s	s0, v0
	fmov	w8, s0
	cmp	x10, x9
	b.eq	LBB0_15
LBB0_13:
	add	x11, x0, x10, lsl #2
	sub	x9, x9, x10
LBB0_14:                                ; =>This Inner Loop Header: Depth=1
	ldr	w10, [x11], #4
	cmp	w10, w8
	csel	w8, w10, w8, lt
	subs	x9, x9, #1
	b.ne	LBB0_14
LBB0_15:
	mov	x0, x8
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
