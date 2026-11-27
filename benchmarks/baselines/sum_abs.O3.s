	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sum_abs                        ; -- Begin function sum_abs
	.p2align	2
_sum_abs:                               ; @sum_abs
	.cfi_startproc
; %bb.0:
	cmp	w1, #1
	b.lt	LBB0_3
; %bb.1:
	mov	w9, w1
	cmp	w1, #1
	b.ne	LBB0_4
; %bb.2:
	mov	x10, #0                         ; =0x0
	mov	x8, #0                          ; =0x0
	b	LBB0_13
LBB0_3:
	mov	x8, #0                          ; =0x0
	mov	x0, x8
	ret
LBB0_4:
	cmp	w1, #16
	b.hs	LBB0_6
; %bb.5:
	mov	x10, #0                         ; =0x0
	mov	x8, #0                          ; =0x0
	b	LBB0_10
LBB0_6:
	movi.2d	v0, #0000000000000000
	and	x10, x9, #0x7ffffff0
	movi.2d	v1, #0000000000000000
	add	x8, x0, #32
	mov	x11, x10
	movi.2d	v3, #0000000000000000
	movi.2d	v4, #0000000000000000
	movi.2d	v2, #0000000000000000
	movi.2d	v7, #0000000000000000
	movi.2d	v5, #0000000000000000
	movi.2d	v6, #0000000000000000
LBB0_7:                                 ; =>This Inner Loop Header: Depth=1
	ldp	q16, q17, [x8, #-32]
	sshll2.2d	v18, v16, #0
	sshll.2d	v16, v16, #0
	sshll2.2d	v19, v17, #0
	ldp	q20, q21, [x8], #64
	sshll.2d	v17, v17, #0
	sshll2.2d	v22, v20, #0
	sshll.2d	v20, v20, #0
	sshll2.2d	v23, v21, #0
	sshll.2d	v21, v21, #0
	abs.2d	v16, v16
	abs.2d	v18, v18
	abs.2d	v17, v17
	abs.2d	v19, v19
	abs.2d	v20, v20
	abs.2d	v22, v22
	abs.2d	v21, v21
	abs.2d	v23, v23
	add.2d	v1, v18, v1
	add.2d	v0, v16, v0
	add.2d	v4, v19, v4
	add.2d	v3, v17, v3
	add.2d	v7, v22, v7
	add.2d	v2, v20, v2
	add.2d	v6, v23, v6
	add.2d	v5, v21, v5
	subs	x11, x11, #16
	b.ne	LBB0_7
; %bb.8:
	add.2d	v0, v3, v0
	add.2d	v1, v4, v1
	add.2d	v1, v7, v1
	add.2d	v0, v2, v0
	add.2d	v0, v5, v0
	add.2d	v1, v6, v1
	add.2d	v0, v0, v1
	addp.2d	d0, v0
	fmov	x8, d0
	cmp	x10, x9
	b.eq	LBB0_15
; %bb.9:
	tst	x9, #0xe
	b.eq	LBB0_13
LBB0_10:
	mov	x11, x10
	and	x10, x9, #0x7ffffffe
	movi.2d	v0, #0000000000000000
	mov.d	v0[0], x8
	sub	x8, x11, x10
	add	x11, x0, x11, lsl #2
LBB0_11:                                ; =>This Inner Loop Header: Depth=1
	ldr	d1, [x11], #8
	sshll.2d	v1, v1, #0
	abs.2d	v1, v1
	add.2d	v0, v1, v0
	adds	x8, x8, #2
	b.ne	LBB0_11
; %bb.12:
	addp.2d	d0, v0
	fmov	x8, d0
	cmp	x10, x9
	b.eq	LBB0_15
LBB0_13:
	add	x11, x0, x10, lsl #2
	sub	x9, x9, x10
LBB0_14:                                ; =>This Inner Loop Header: Depth=1
	ldr	w10, [x11], #4
	sxtw	x12, w10
	cmp	w10, #0
	csneg	x10, x10, x12, ge
	add	x8, x10, x8
	subs	x9, x9, #1
	b.ne	LBB0_14
LBB0_15:
	mov	x0, x8
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
