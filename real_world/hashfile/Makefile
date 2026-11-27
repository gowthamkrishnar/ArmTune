# make            plain build (clang -O3)
# make asm ASM=fmix32.s   build with ArmTune's proved assembly for fmix32
CC = clang
CFLAGS = -O3 -Wall

hashlines: main.c murmur3.c murmur3.h
	$(CC) $(CFLAGS) -o $@ main.c murmur3.c

asm: main.c murmur3.c murmur3.h $(ASM)
	$(CC) $(CFLAGS) -DARMTUNE_ASM -o hashlines_asm main.c murmur3.c $(ASM)

clean:
	rm -f hashlines hashlines_asm
