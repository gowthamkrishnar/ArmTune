	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_popcount                       ; -- Begin function popcount
	.p2align	2
_popcount:                              ; @popcount
	.cfi_startproc
; %bb.0:
	cbz	w0, LBB0_3
; %bb.1:
	mov	x8, x0
	mov	w0, #0                          ; =0x0
LBB0_2:                                 ; =>This Inner Loop Header: Depth=1
	and	w9, w8, #0x1
	add	w0, w0, w9
	cmp	w8, #1
	lsr	w8, w8, #1
	b.hi	LBB0_2
LBB0_3:
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
