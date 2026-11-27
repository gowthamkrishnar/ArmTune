	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_bucket                         ; -- Begin function bucket
	.p2align	2
_bucket:                                ; @bucket
	.cfi_startproc
; %bb.0:
	mov	w8, #1                          ; =0x1
	mov	w9, #2                          ; =0x2
	cmp	w0, #1000
	mov	w10, #3                         ; =0x3
	cinc	w10, w10, hs
	cmp	w0, #100
	csel	w9, w9, w10, lo
	cmp	w0, #10
	csel	w8, w8, w9, lo
	tst	w0, #0x80000000
	csel	w0, wzr, w8, ne
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
