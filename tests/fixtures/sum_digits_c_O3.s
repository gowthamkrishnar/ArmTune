	.build_version macos, 26, 0	sdk_version 27, 2
	.section	__TEXT,__literal16,16byte_literals
	.p2align	4, 0x0                          ; -- Begin function sum_digits
lCPI0_0:
	.long	3435973837                      ; 0xcccccccd
	.long	1374389535                      ; 0x51eb851f
	.long	274877907                       ; 0x10624dd3
	.long	3518437209                      ; 0xd1b71759
lCPI0_1:
	.long	4294967293                      ; 0xfffffffd
	.long	4294967291                      ; 0xfffffffb
	.long	4294967290                      ; 0xfffffffa
	.long	4294967283                      ; 0xfffffff3
lCPI0_2:
	.long	4294967291                      ; 0xfffffffb
	.long	0                               ; 0x0
	.long	0                               ; 0x0
	.long	0                               ; 0x0
lCPI0_3:
	.long	175921861                       ; 0xa7c5ac5
	.long	1125899907                      ; 0x431bde83
	.long	1801439851                      ; 0x6b5fca6b
	.long	1441151881                      ; 0x55e63b89
lCPI0_4:
	.long	4294967289                      ; 0xfffffff9
	.long	4294967278                      ; 0xffffffee
	.long	4294967274                      ; 0xffffffea
	.long	4294967271                      ; 0xffffffe7
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sum_digits
	.p2align	2
_sum_digits:                            ; @sum_digits
	.cfi_startproc
; %bb.0:
	dup.4s	v0, w0
Lloh0:
	adrp	x8, lCPI0_0@PAGE
Lloh1:
	ldr	q1, [x8, lCPI0_0@PAGEOFF]
	umull2.2d	v2, v0, v1
	umull.2d	v1, v0, v1
	uzp2.4s	v1, v1, v2
Lloh2:
	adrp	x8, lCPI0_1@PAGE
Lloh3:
	ldr	q2, [x8, lCPI0_1@PAGEOFF]
	ushl.4s	v1, v1, v2
Lloh4:
	adrp	x8, lCPI0_2@PAGE
Lloh5:
	ldr	q2, [x8, lCPI0_2@PAGEOFF]
	ushl.4s	v0, v0, v2
Lloh6:
	adrp	x8, lCPI0_3@PAGE
Lloh7:
	ldr	q2, [x8, lCPI0_3@PAGEOFF]
	umull2.2d	v3, v0, v2
	umull.2d	v0, v0, v2
	uzp2.4s	v0, v0, v3
Lloh8:
	adrp	x8, lCPI0_4@PAGE
Lloh9:
	ldr	q2, [x8, lCPI0_4@PAGEOFF]
	ushl.4s	v0, v0, v2
	lsr	w8, w0, #9
	mov	w9, #19331                      ; =0x4b83
	movk	w9, #4, lsl #16
	umull	x8, w8, w9
	lsr	x8, x8, #39
	add.4s	v0, v1, v0
	addv.4s	s0, v0
	fmov	w9, s0
	add	w8, w9, w8
	add	w8, w8, w8, lsl #3
	sub	w0, w0, w8
	ret
	.loh AdrpLdr	Lloh8, Lloh9
	.loh AdrpAdrp	Lloh6, Lloh8
	.loh AdrpLdr	Lloh6, Lloh7
	.loh AdrpAdrp	Lloh4, Lloh6
	.loh AdrpLdr	Lloh4, Lloh5
	.loh AdrpAdrp	Lloh2, Lloh4
	.loh AdrpLdr	Lloh2, Lloh3
	.loh AdrpAdrp	Lloh0, Lloh2
	.loh AdrpLdr	Lloh0, Lloh1
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
