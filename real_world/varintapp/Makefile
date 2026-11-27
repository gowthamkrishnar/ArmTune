# make       plain build (clang -O3) -> varintapp
#            and ArmTune build (proved assembly for sqlite3VarintLen) -> varintapp_asm
CC = clang
CFLAGS = -O3 -Wall

all: varintapp varintapp_asm

varintapp: main.c varint.c varint.h
	$(CC) $(CFLAGS) -o $@ main.c varint.c

varintapp_asm: main.c varint.c varint.h sqlite3VarintLen.s
	$(CC) $(CFLAGS) -DARMTUNE_ASM -o $@ main.c varint.c sqlite3VarintLen.s

clean:
	rm -f varintapp varintapp_asm
