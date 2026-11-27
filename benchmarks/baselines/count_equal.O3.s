	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_count_equal                    ; -- Begin function count_equal
	.p2align	2
_count_equal:                           ; @count_equal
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
	mov	w8, #0                          ; =0x0
	b	LBB0_13
LBB0_3:
	mov	w8, #0                          ; =0x0
	mov	x0, x8
	ret
LBB0_4:
	dup.4s	v0, w2
	cmp	w1, #16
	b.hs	LBB0_6
; %bb.5:
	mov	x10, #0                         ; =0x0
	mov	w8, #0                          ; =0x0
	b	LBB0_10
LBB0_6:
	and	x10, x9, #0x7ffffff0
	add	x8, x0, #32
	movi.2d	v1, #0000000000000000
	mov	x11, x10
	movi.2d	v2, #0000000000000000
	movi.2d	v3, #0000000000000000
	movi.2d	v4, #0000000000000000
LBB0_7:                                 ; =>This Inner Loop Header: Depth=1
	ldp	q5, q6, [x8, #-32]
	ldp	q7, q16, [x8], #64
	cmeq.4s	v5, v5, v0
	cmeq.4s	v6, v6, v0
	cmeq.4s	v7, v7, v0
	cmeq.4s	v16, v16, v0
	sub.4s	v1, v1, v5
	sub.4s	v2, v2, v6
	sub.4s	v3, v3, v7
	sub.4s	v4, v4, v16
	subs	x11, x11, #16
	b.ne	LBB0_7
; %bb.8:
	add.4s	v1, v2, v1
	add.4s	v2, v4, v3
	add.4s	v1, v2, v1
	addv.4s	s1, v1
	fmov	w8, s1
	cmp	x10, x9
	b.eq	LBB0_15
; %bb.9:
	tst	x9, #0xc
	b.eq	LBB0_13
LBB0_10:
	mov	x11, x10
	and	x10, x9, #0x7ffffffc
	movi.2d	v1, #0000000000000000
	mov.s	v1[0], w8
	sub	x8, x11, x10
	add	x11, x0, x11, lsl #2
LBB0_11:                                ; =>This Inner Loop Header: Depth=1
	ldr	q2, [x11], #16
	cmeq.4s	v2, v2, v0
	sub.4s	v1, v1, v2
	adds	x8, x8, #4
	b.ne	LBB0_11
; %bb.12:
	addv.4s	s0, v1
	fmov	w8, s0
	cmp	x10, x9
	b.eq	LBB0_15
LBB0_13:
	add	x11, x0, x10, lsl #2
	sub	x9, x9, x10
LBB0_14:                                ; =>This Inner Loop Header: Depth=1
	ldr	w10, [x11], #4
	cmp	w10, w2
	cinc	w8, w8, eq
	subs	x9, x9, #1
	b.ne	LBB0_14
LBB0_15:
	mov	x0, x8
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
