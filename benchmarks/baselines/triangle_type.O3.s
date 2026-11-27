	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_triangle_type                  ; -- Begin function triangle_type
	.p2align	2
_triangle_type:                         ; @triangle_type
	.cfi_startproc
; %bb.0:
	mov	x8, x0
	mov	w0, #0                          ; =0x0
	cmp	w8, #1
	b.lt	LBB0_10
; %bb.1:
	cmp	w1, #1
	b.lt	LBB0_10
; %bb.2:
	cmp	w2, #1
	b.lt	LBB0_10
; %bb.3:
	mov	w0, #0                          ; =0x0
	mov	w9, w8
	mov	w10, w1
	mov	w11, w2
	add	x12, x10, x9
	cmp	x12, x11
	b.ls	LBB0_10
; %bb.4:
	add	x12, x11, x9
	cmp	x12, x10
	b.ls	LBB0_10
; %bb.5:
	add	x10, x11, x10
	cmp	x10, x9
	b.ls	LBB0_10
; %bb.6:
	cmp	w8, w1
	b.ne	LBB0_9
; %bb.7:
	cmp	w1, w2
	b.ne	LBB0_9
; %bb.8:
	mov	w0, #1                          ; =0x1
	ret
LBB0_9:
	cmp	w8, w2
	ccmp	w1, w2, #4, ne
	ccmp	w8, w1, #4, ne
	mov	w8, #2                          ; =0x2
	cinc	w0, w8, ne
LBB0_10:
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
