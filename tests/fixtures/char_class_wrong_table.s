	.build_version macos, 26, 0	sdk_version 27, 2
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_char_class                     ; -- Begin function char_class
	.p2align	2
_char_class:                            ; @char_class
	.cfi_startproc
; %bb.0:
	cmp	w0, #128
	csel	w8, w0, wzr, lo
Lloh0:
	adrp	x9, _cls@PAGE
Lloh1:
	add	x9, x9, _cls@PAGEOFF
	ldrb	w0, [x9, w8, uxtw]
	ret
	.loh AdrpAdd	Lloh0, Lloh1
	.cfi_endproc
                                        ; -- End function
	.section	__TEXT,__const
_cls:                                   ; @cls
	.asciz	"\000\000\000\000\000\000\000\000\000\003\004\000\000\004\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\004\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\001\001\001\001\001\001\001\001\001\001\000\000\000\000\000\000\000\002\002\002\002\002\002\002\002\002\002\002\002\002\002\002\002\002\002\002\002\002\002\002\002\002\002\000\000\000\000\000\000\003\003\003\003\003\003\003\003\003\003\003\003\003\003\003\003\003\003\003\003\003\003\003\003\003\003\000\000\000\000"

.subsections_via_symbols
