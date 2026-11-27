	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_fib_mod                        ; -- Begin function fib_mod
	.p2align	2
_fib_mod:                               ; @fib_mod
	.cfi_startproc
; %bb.0:
	cbz	w0, LBB0_4
; %bb.1:
	mov	w9, #0                          ; =0x0
	mov	w8, #1                          ; =0x1
LBB0_2:                                 ; =>This Inner Loop Header: Depth=1
	add	w10, w9, w8
	mov	x1, x8
	mov	x9, x8
	mov	x8, x10
	subs	w0, w0, #1
	b.ne	LBB0_2
; %bb.3:
	mov	x0, x1
	ret
LBB0_4:
	mov	w1, #0                          ; =0x0
	mov	x0, x1
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
