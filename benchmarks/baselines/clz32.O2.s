	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_clz32                          ; -- Begin function clz32
	.p2align	2
_clz32:                                 ; @clz32
	.cfi_startproc
; %bb.0:
	tbnz	w0, #31, LBB0_5
; %bb.1:
	mov	x8, x0
	mov	w0, #0                          ; =0x0
	mov	w9, #-2147483648                ; =0x80000000
LBB0_2:                                 ; =>This Inner Loop Header: Depth=1
	add	w0, w0, #1
	cmp	w9, #2
	b.lo	LBB0_4
; %bb.3:                                ;   in Loop: Header=BB0_2 Depth=1
	lsr	w9, w9, #1
	and	w10, w9, w8
	cbz	w10, LBB0_2
LBB0_4:
	ret
LBB0_5:
	mov	w0, #0                          ; =0x0
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
