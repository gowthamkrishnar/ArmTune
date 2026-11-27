	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sqlite3VarintLen               ; -- Begin function sqlite3VarintLen
	.p2align	2
_sqlite3VarintLen:                      ; @sqlite3VarintLen
	.cfi_startproc
; %bb.0:
	cmp	x0, #128
	b.hs	LBB0_2
; %bb.1:
	mov	w0, #1                          ; =0x1
	ret
LBB0_2:
	mov	x8, x0
	mov	w0, #1                          ; =0x1
LBB0_3:                                 ; =>This Inner Loop Header: Depth=1
	lsr	x9, x8, #14
	lsr	x8, x8, #7
	add	w0, w0, #1
	cbnz	x9, LBB0_3
; %bb.4:
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
