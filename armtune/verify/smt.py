"""Z3 equivalence proofs for small integer functions.

Both versions are lifted from ARM64 assembly into Z3 bit-vector terms by symbolic
execution: the original is clang -O0 of the C (a literal translation, so its branches
and loops are the C's own) and the candidate is the LLM's .s file. A conditional
branch forks the execution, and each side is only followed if Z3 says it is reachable
for some input in the spec's ranges, so a loop with a bounded trip count (popcount,
a digit loop) is unrolled exactly as far as it can run. Z3 is then asked for an input
where the two return values differ.

Verdicts:
  proved   no input in the spec's ranges gives a different result, and the candidate
           restores sp and the callee-saved registers and returns to its caller
  failed   Z3 found an input where the results differ, or an ABI violation
  unknown  an unmodelled instruction, memory other than the stack, pointer arguments,
           too many paths, or out of time: the candidate is then only "tested"

In the Apple arm64 ABI the upper 32 bits of a register holding a 32-bit argument are
undefined, so the candidate gets free bits there (the original gets clean ones). A
candidate that reads them is wrong even if it passes every test, because the test
harness happens to pass clean upper bits.

Run as `python -m armtune.verify.smt` (JSON on stdin and stdout) so that a hard
query is killed by a timeout in the parent instead of hanging ArmTune.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import re
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

import z3

from armtune.spec import INT_BOUNDS, FunctionSpec

Verdict = Literal["proved", "failed", "unknown"]

MAX_PATHS = 4000
MAX_STEPS = 400_000
MAX_PAIRS = 2000  # above this many (original path, candidate path) pairs, solve one merged query
MERGED_FIRST_SECONDS = 2.0  # time for the merged query before splitting it by path pairs


@dataclass
class SmtResult:
    verdict: Verdict
    reason: str = ""
    kind: str = ""  # failed: mismatch | abi | callee_saved
    args: dict | None = None  # failed: the input Z3 found
    expected: int | None = None
    got: int | None = None
    paths: list[int] = field(default_factory=lambda: [0, 0])  # [original, candidate]
    seconds: float = 0.0

    def __str__(self) -> str:
        return self.verdict if not self.reason else f"{self.verdict}: {self.reason}"


class Unsupported(Exception):
    """The lifter cannot model this code; the verdict is unknown."""


class _OutOfBudget(Exception):
    pass


# ----------------------------------------------------------------------------- parsing

@dataclass
class Instr:
    op: str
    ops: list[str]
    line: int
    text: str


@dataclass
class Program:
    instrs: list[Instr]
    labels: dict[str, int]
    numeric: dict[str, list[int]]  # local numeric labels ("1:") -> positions
    data: dict[str, int] = field(default_factory=dict)  # data label -> its model address
    rodata: dict[int, int] = field(default_factory=dict)  # model address -> byte value

    def target(self, name: str, at: int) -> int:
        if m := re.fullmatch(r"(\d+)([fb])", name):
            spots = self.numeric.get(m.group(1), [])
            hits = [p for p in spots if p > at] if m.group(2) == "f" else [p for p in spots if p <= at]
            if hits:
                return hits[0] if m.group(2) == "f" else hits[-1]
        elif name in self.labels:
            return self.labels[name]
        raise Unsupported(f"branch to unknown label {name!r}")


# Directives that cannot change which instructions the assembler emits. Anything else (.rept,
# .macro, .if, .set, .inst, data, other sections) could make the lifter reason about code the
# CPU never runs, so it makes the verdict unknown instead of being skipped.
SAFE_DIRECTIVES = {".text", ".globl", ".global", ".private_extern", ".p2align", ".align", ".balign",
                   ".build_version", ".subsections_via_symbols", ".file", ".loc", ".ident", ".no_dead_strip",
                   ".loh", ".type", ".size", ".arch", ".cpu"}
# Read-only data: each data label gets its own region, DATA_STRIDE apart (so a load past a
# table's end never lands in another table), page-aligned so @PAGE/@PAGEOFF resolve exactly.
DATA_BASE = 0x7F00_0000_0000
DATA_STRIDE = 1 << 32
DATA_SIZES = {".byte": 1, ".short": 2, ".hword": 2, ".2byte": 2, ".long": 4, ".word": 4, ".int": 4,
              ".4byte": 4, ".quad": 8, ".xword": 8, ".8byte": 8}
DATA_SLOT = "<data>"  # pseudo-instruction where data sits inside __text; executing it is unsupported
MAX_DATA_BYTES = 4096
_LABEL = re.compile(r"([A-Za-z_.$][\w.$]*|\d+)\s*:\s*")
CONDS = {"eq", "ne", "cs", "hs", "cc", "lo", "mi", "pl", "vs", "vc", "hi", "ls", "ge", "lt", "gt", "le",
         "al", "nv"}


_ESCAPES = {"n": 10, "t": 9, "r": 13, "b": 8, "f": 12, "\\": 92, '"': 34}
STRING_DIRECTIVES = {".ascii": False, ".asciz": True, ".string": True}  # value: NUL after each string


def _strip_comment(raw: str) -> str:
    """Drop a `;` or `//` comment, but not inside a "..." string (`.ascii "a;b"`)."""
    quoted = False
    i = 0
    while i < len(raw):
        ch = raw[i]
        if quoted:
            if ch == "\\":
                i += 1
            elif ch == '"':
                quoted = False
        elif ch == '"':
            quoted = True
        elif ch == ";" or raw.startswith("//", i):
            return raw[:i]
        i += 1
    return raw


def _string_bytes(arg: str, lineno: int) -> list[list[int]]:
    """The bytes of each "..." operand of a string directive, with the assembler's escapes:
    \\n \\t \\r \\b \\f \\\\ \\", octal \\ooo (1-3 digits) and hex \\xhh (1-2 digits).
    Anything else (other escapes, longer hex runs, text between strings) is refused rather
    than guessed, since a wrong byte would make a proof wrong."""
    out: list[list[int]] = []
    i, n = 0, len(arg)
    while True:
        while i < n and arg[i].isspace():
            i += 1
        if i >= n or arg[i] != '"':
            raise Unsupported(f"string data on line {lineno} is not a plain quoted string")
        i += 1
        cur: list[int] = []
        while True:
            if i >= n:
                raise Unsupported(f"unterminated string on line {lineno}")
            ch = arg[i]
            if ch == '"':
                i += 1
                break
            if ch != "\\":
                if ord(ch) > 126 or ord(ch) < 32:
                    raise Unsupported(f"non-ASCII or control character in a string on line {lineno}")
                cur.append(ord(ch))
                i += 1
                continue
            i += 1
            e = arg[i] if i < n else ""
            if e in _ESCAPES:
                cur.append(_ESCAPES[e])
                i += 1
            elif e in "01234567" and e:
                j = i
                while j < n and j - i < 3 and arg[j] in "01234567":
                    j += 1
                v = int(arg[i:j], 8)
                if v > 255:
                    raise Unsupported(f"octal escape \\{arg[i:j]} out of range on line {lineno}")
                cur.append(v)
                i = j
            elif e in "xX" and e:
                j = i + 1
                while j < n and arg[j] in "0123456789abcdefABCDEF":
                    j += 1
                if not 1 <= j - i - 1 <= 2:
                    raise Unsupported(f"hex escape on line {lineno} is not 1-2 digits")
                cur.append(int(arg[i + 1:j], 16))
                i = j
            else:
                raise Unsupported(f"string escape \\{e} on line {lineno} is not modelled")
        out.append(cur)
        while i < n and arg[i].isspace():
            i += 1
        if i >= n:
            return out
        if arg[i] != ",":
            raise Unsupported(f"string data on line {lineno} is not a plain quoted string")
        i += 1


def _split_operands(s: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def _apply_suffix(ops: list[str], suffix: str) -> list[str]:
    """Apple syntax `cnt.8b v0, v0` / `mov.s w0, v0[1]` -> standard operand arrangements."""
    elem = suffix.lstrip("0123456789")
    out = []
    for o in ops:
        if re.fullmatch(r"v\d+", o, re.I):
            o = f"{o}.{suffix}"
        elif m := re.fullmatch(r"(v\d+)(\[\d+\])", o, re.I):
            o = f"{m.group(1)}.{elem}{m.group(2)}"
        out.append(o)
    return out


def parse(text: str) -> Program:
    """Instructions, code labels and read-only data.

    Constant data is modelled only where the CPU cannot execute it as code:
    - In a read-only `__TEXT` section other than `__text` (clang's `__const` and
      `__literal16` constant pools, `__cstring`), integer data directives and quoted strings
      (`.ascii`, `.asciz`, `.string`) become bytes the code may load.
    - Data inside `__text` (a table after `ret`) is also loadable, but it is also an
      instruction slot that stops the lifter (`DATA_SLOT`), so code that falls or branches
      into it is never modelled as if the data were skipped.
    - Each data label starts its own region at an isolated model address; bytes past a
      region's end, and alignment padding, read as unknown (fresh) values. So a proof never
      relies on how the assembler or linker lays tables out.
    - Writable sections (`__DATA`) stay unsupported.
    """
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    instrs: list[Instr] = []
    labels: dict[str, int] = {}
    numeric: dict[str, list[int]] = {}
    data: dict[str, int] = {}
    rodata: dict[int, int] = {}
    in_text = True
    pending: list[str] = []  # labels waiting for the next instruction or data item
    region: list[int] | None = None  # [base, cursor] of the data region being filled

    def bind_code() -> None:
        for name in pending:
            if name.isdigit():
                numeric.setdefault(name, []).append(len(instrs))
            else:
                labels[name] = len(instrs)
        pending.clear()

    regions = 0

    def bind_data(lineno: int, line: str) -> list[int]:
        nonlocal region, regions
        if region is None or pending:
            region = [DATA_BASE + regions * DATA_STRIDE, 0]
            regions += 1
            names = [n for n in pending if not n.isdigit()]
            if in_text:  # the CPU would execute these bytes: falling or branching here stops the lifter
                bind_code()
                instrs.append(Instr(DATA_SLOT, [], lineno, line))
            pending.clear()
            for name in names:
                data[name] = region[0]
        return region

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw).strip()
        while m := _LABEL.match(line):
            pending.append(m.group(1))
            line = line[m.end():]
        if not line:
            continue
        if line.startswith("."):
            d = line.split()[0].lower()
            arg = line[len(d):].strip()
            if d in (".section", ".text", ".const", ".literal4", ".literal8", ".literal16"):
                if in_text:
                    bind_code()
                elif pending:
                    bind_data(lineno, line)
                region = None
                if d == ".section":
                    seg_sect = arg.replace(" ", "").split(",")[:2]
                    if seg_sect[0] != "__TEXT":
                        raise Unsupported(f"writable or non-code section on line {lineno}: {line} "
                                          "(only read-only __TEXT sections are modelled)")
                    in_text = seg_sect == ["__TEXT", "__text"]
                else:
                    in_text = d == ".text"
            elif d in DATA_SIZES or d in (".zero", ".space"):
                r = bind_data(lineno, line)
                if d in DATA_SIZES:
                    size = DATA_SIZES[d]
                    for item in _split_operands(arg):
                        if not is_imm(item):
                            raise Unsupported(f"data value {item!r} on line {lineno} is not a plain number")
                        v = imm(item)
                        if not -(1 << (8 * size - 1)) <= v < (1 << (8 * size)):
                            raise Unsupported(f"data value {item!r} on line {lineno} does not fit {d}")
                        for k in range(size):
                            rodata[r[0] + r[1] + k] = (v >> (8 * k)) & 0xFF
                        r[1] += size
                else:
                    count, *fill = [imm(x) for x in _split_operands(arg)]
                    if not 0 <= count <= MAX_DATA_BYTES or (fill and fill[0] != 0):
                        raise Unsupported(f"{d} {arg} on line {lineno} is not modelled")
                    for k in range(count):
                        rodata[r[0] + r[1] + k] = 0
                    r[1] += count
                if len(rodata) > MAX_DATA_BYTES:
                    raise Unsupported(f"more than {MAX_DATA_BYTES} bytes of constant data")
            elif d in STRING_DIRECTIVES:
                r = bind_data(lineno, line)
                for chunk in _string_bytes(arg, lineno):
                    for b in chunk + ([0] if STRING_DIRECTIVES[d] else []):
                        rodata[r[0] + r[1]] = b
                        r[1] += 1
                if len(rodata) > MAX_DATA_BYTES:
                    raise Unsupported(f"more than {MAX_DATA_BYTES} bytes of constant data")
            elif d in (".p2align", ".align", ".balign"):
                if region is not None and not pending:  # padding inside a region reads as unknown
                    n = imm(_split_operands(arg)[0])
                    step = n if d == ".balign" else 1 << n
                    region[1] = -(-region[1] // step) * step
            elif d not in SAFE_DIRECTIVES and not d.startswith(".cfi_"):
                raise Unsupported(f"assembler directive {d} on line {lineno} is not modelled "
                                  "(it can change the code the assembler emits)")
            continue
        if not in_text:
            raise Unsupported(f"instruction in a data section on line {lineno}: {line}")
        bind_code()
        region = None
        op, rest = (line.split(None, 1) + [""])[:2]
        op = op.lower()
        ops = _split_operands(rest.strip())
        if "." in op:
            head, tail = op.split(".", 1)
            if head in ("b", "bc") and tail in CONDS:
                op = f"b.{tail}"
            else:
                op, ops = head, _apply_suffix(ops, tail)
        instrs.append(Instr(op, [o.strip() for o in ops], lineno, line))
    if in_text:
        bind_code()
    elif pending:
        bind_data(0, "")
    return Program(instrs, labels, numeric, data, rodata)


# ----------------------------------------------------------------------------- machine state

def bv(v: int, w: int) -> z3.BitVecRef:
    return z3.BitVecVal(v, w)


class State:
    __slots__ = ("x", "sp", "v", "n", "z", "c", "vf", "mem", "words")

    def __init__(self) -> None:
        self.x: list[z3.BitVecRef] = []
        self.sp: z3.BitVecRef = bv(0, 64)
        self.v: list[z3.BitVecRef] = []
        self.n = self.z = self.c = self.vf = z3.BoolVal(False)
        self.mem: dict[int, z3.BitVecRef] = {}  # byte offset from the entry sp -> byte
        # The last store at each offset, whole: a reload of the same size gets the term back as it
        # was, instead of bytes glued together (which Z3's simplifier turns into split arithmetic).
        self.words: dict[int, z3.BitVecRef] = {}

    def copy(self) -> State:
        s = State()
        s.x, s.sp, s.v = list(self.x), self.sp, list(self.v)
        s.n, s.z, s.c, s.vf = self.n, self.z, self.c, self.vf
        s.mem = dict(self.mem)
        s.words = dict(self.words)
        return s


_ALIASES = {"fp": "x29", "lr": "x30", "ip0": "x16", "ip1": "x17"}
FP_BITS = {"b": 8, "h": 16, "s": 32, "d": 64, "q": 128}
ARR = {"8b": (8, 8), "16b": (8, 16), "4h": (16, 4), "8h": (16, 8), "2s": (32, 2), "4s": (32, 4),
       "1d": (64, 1), "2d": (64, 2)}
_VEC = re.compile(r"v(\d+)(?:\.(\d*)([bhsd]))?(?:\[(\d+)\])?", re.I)


def _gpr(name: str) -> tuple[str, int, int] | None:
    """('x', n, width) | ('sp', 0, width) | ('zr', 0, width) for a general register."""
    name = _ALIASES.get(name.lower(), name.lower())
    if name in ("sp", "wsp"):
        return ("sp", 0, 64 if name == "sp" else 32)
    if name in ("xzr", "wzr"):
        return ("zr", 0, 64 if name == "xzr" else 32)
    if m := re.fullmatch(r"([xw])(\d+)", name):
        n = int(m.group(2))
        if n <= 30:
            return ("x", n, 64 if m.group(1) == "x" else 32)
    return None


def _fpr(name: str) -> tuple[int, int] | None:
    """(n, bits) for a scalar SIMD/FP register b0..q31."""
    if m := re.fullmatch(r"([bhsdq])(\d+)", name.lower()):
        n = int(m.group(2))
        if n <= 31:
            return n, FP_BITS[m.group(1)]
    return None


@dataclass
class Vec:
    n: int
    esize: int | None = None
    count: int | None = None
    index: int | None = None


def _vec(name: str) -> Vec | None:
    m = _VEC.fullmatch(name)
    if not m:
        return None
    n, cnt, letter, idx = int(m.group(1)), m.group(2), m.group(3), m.group(4)
    if n > 31:
        return None
    if letter is None:
        return Vec(n)
    esize = FP_BITS[letter.lower()]
    if idx is not None:
        return Vec(n, esize, None, int(idx))
    key = f"{cnt}{letter.lower()}"
    if key not in ARR:
        raise Unsupported(f"vector arrangement .{key}")
    return Vec(n, esize, ARR[key][1])


def width_of(name: str) -> int:
    if g := _gpr(name):
        return g[2]
    if f := _fpr(name):
        return f[1]
    raise Unsupported(f"expected a register, got {name!r}")


def imm(s: str) -> int:
    s = s.strip()
    if s.startswith("#"):
        s = s[1:]
    try:
        return int(s, 0)
    except ValueError:
        raise Unsupported(f"immediate {s!r}") from None


def is_imm(s: str) -> bool:
    return s.startswith("#") or bool(re.fullmatch(r"-?(0x[0-9a-f]+|\d+)", s, re.I))


_MACHINE_IDS = itertools.count()


class Machine:
    """Executes one instruction at a time on a State."""

    def __init__(self, prog: Program, sp0: z3.BitVecRef):
        self.prog = prog
        self.sp0 = sp0
        self.fresh = 0
        self.divisions = MagicDivision()
        # Where the linker puts each data region is unknown, so its address is symbolic: a page
        # P plus a 12-bit offset o. `adrp x, L@PAGE` + `L@PAGEOFF` adds back up to exactly L, while
        # mixing two labels' parts, or any arithmetic between addresses, stays symbolic (unknown).
        uid = next(_MACHINE_IDS)
        self.regions: dict[int, tuple[z3.BitVecRef, z3.BitVecRef, z3.BitVecRef]] = {}
        for key in sorted(set(prog.data.values())):
            page = z3.BitVec(f"data{uid}_{len(self.regions)}_page", 64)
            off = z3.ZeroExt(52, z3.BitVec(f"data{uid}_{len(self.regions)}_off", 12))
            self.regions[key] = (page, off, page + off)
        self.region_syms = [z3.BitVec(f"data{uid}_{k}_{part}", 64 if part == "page" else 12)
                            for k in range(len(self.regions)) for part in ("page", "off")]

    # --- data labels
    def sym(self, s: str) -> z3.BitVecRef | None:
        """Symbolic address of `label`, `label@PAGE` or `label@PAGEOFF` for a data label, else None."""
        m = re.fullmatch(r"#?([A-Za-z_.$][\w.$]*)(?:@(PAGE|PAGEOFF))?", s.strip(), re.I)
        if not m or m.group(1) not in self.prog.data:
            return None
        page, off, base = self.regions[self.prog.data[m.group(1)]]
        kind = (m.group(2) or "").upper()
        return page if kind == "PAGE" else off if kind == "PAGEOFF" else base

    # --- registers
    def rd(self, st: State, name: str) -> z3.BitVecRef:
        if g := _gpr(name):
            kind, n, w = g
            if kind == "zr":
                return bv(0, w)
            full = st.sp if kind == "sp" else st.x[n]
            return full if w == 64 else z3.Extract(31, 0, full)
        if f := _fpr(name):
            n, bits = f
            return st.v[n] if bits == 128 else z3.Extract(bits - 1, 0, st.v[n])
        raise Unsupported(f"register {name!r}")

    def wr(self, st: State, name: str, val: z3.BitVecRef) -> None:
        val = self.divisions.rewrite(z3.simplify(val))
        if g := _gpr(name):
            kind, n, w = g
            if val.size() != w:
                raise Unsupported(f"width mismatch writing {name}")
            full = val if w == 64 else z3.ZeroExt(32, val)
            if kind == "sp":
                st.sp = full
            elif kind == "x":
                st.x[n] = full
            return
        if f := _fpr(name):
            n, bits = f
            st.v[n] = val if bits == 128 else z3.ZeroExt(128 - bits, val)
            return
        raise Unsupported(f"register {name!r}")

    # --- operands
    def shifted(self, st: State, ops: list[str], k: int, w: int) -> z3.BitVecRef:
        """Operand k (register or immediate), with an optional shift/extend in ops[k+1]."""
        src = ops[k]
        mod = ops[k + 1].lower().split() if len(ops) > k + 1 else []
        if not mod and (addr := self.sym(src)) is not None:
            return addr if w == 64 else z3.Extract(w - 1, 0, addr)
        if is_imm(src):
            val = imm(src)
            if mod:
                if mod[0] != "lsl":
                    raise Unsupported(f"immediate modifier {ops[k + 1]!r}")
                val <<= imm(mod[1])
            return bv(val % (1 << w), w)
        r = self.rd(st, src)
        if not mod:
            return r if r.size() == w else _resize(r, w, signed=False)
        kind = mod[0]
        amt = imm(mod[1]) if len(mod) > 1 else 0
        if kind in ("lsl", "lsr", "asr", "ror") and r.size() == w:
            return _shift(kind, r, bv(amt, w))
        ext = {"uxtb": (8, False), "uxth": (16, False), "uxtw": (32, False), "uxtx": (64, False),
               "sxtb": (8, True), "sxth": (16, True), "sxtw": (32, True), "sxtx": (64, True),
               "lsl": (r.size(), False)}
        if kind not in ext:
            raise Unsupported(f"operand modifier {ops[k + 1]!r}")
        bits, signed = ext[kind]
        low = z3.Extract(bits - 1, 0, r) if bits <= r.size() else r
        return _shift("lsl", _resize(low, w, signed), bv(amt, w))

    def cond(self, st: State, c: str) -> z3.BoolRef:
        c = c.lower()
        n, zf, cf, vf = st.n, st.z, st.c, st.vf
        table = {
            "eq": zf, "ne": z3.Not(zf), "cs": cf, "hs": cf, "cc": z3.Not(cf), "lo": z3.Not(cf),
            "mi": n, "pl": z3.Not(n), "vs": vf, "vc": z3.Not(vf),
            "hi": z3.And(cf, z3.Not(zf)), "ls": z3.Not(z3.And(cf, z3.Not(zf))),
            "ge": n == vf, "lt": n != vf, "gt": z3.And(z3.Not(zf), n == vf),
            "le": z3.Not(z3.And(z3.Not(zf), n == vf)), "al": z3.BoolVal(True), "nv": z3.BoolVal(True),
        }
        if c not in table:
            raise Unsupported(f"condition {c!r}")
        return table[c]

    # --- memory (stack only)
    def offset(self, addr: z3.BitVecRef) -> int:
        d = z3.simplify(addr - self.sp0)
        if not z3.is_bv_value(d):
            raise Unsupported("memory access that is not at a fixed offset from the stack pointer "
                              "(pointer arguments and computed addresses are not modelled)")
        return d.as_signed_long()

    def load(self, st: State, addr: z3.BitVecRef, size: int) -> z3.BitVecRef:
        if self.prog.rodata and not z3.is_bv_value(z3.simplify(addr - self.sp0)):
            return self.load_data(addr, size)
        off = self.offset(addr)
        if off + size > 0:
            raise Unsupported("load from the caller's stack frame")
        if (w := st.words.get(off)) is not None and w.size() == 8 * size:
            return w
        parts = []
        for i in range(size):
            if off + i not in st.mem:
                self.fresh += 1
                st.mem[off + i] = z3.BitVec(f"uninit_stack_{self.fresh}", 8)
            parts.append(st.mem[off + i])
        return parts[0] if size == 1 else z3.Concat(*reversed(parts))

    def load_data(self, addr: z3.BitVecRef, size: int) -> z3.BitVecRef:
        """A load that is not from the stack, in a program with constant data.

        Each byte is the table byte at that address, or a fresh unknown byte anywhere else
        (past a table's end, padding, or memory that is not modelled). Unknown bytes can only
        stop a proof, never make a wrong program look right; Z3 counterexamples are re-run on
        the CPU before they count.
        """
        # Which region: the one whose base the address is a data-symbol-free offset from.
        rel, table = None, {}
        for key, (_, _, base) in self.regions.items():
            d = z3.simplify(addr - base)
            if not _mentions(d, self.region_syms):
                rel = d
                table = {a - key: b for a, b in self.prog.rodata.items() if key <= a < key + DATA_STRIDE}
                break
        parts = []
        for i in range(size):
            self.fresh += 1
            byte: z3.BitVecRef = z3.BitVec(f"unknown_data_{self.fresh}", 8)
            if rel is not None:
                at = z3.simplify(rel + i)
                if z3.is_bv_value(at):
                    if at.as_long() in table:
                        byte = bv(table[at.as_long()], 8)
                else:
                    for o, b in table.items():
                        byte = z3.If(at == bv(o, 64), bv(b, 8), byte)
            parts.append(byte)
        return parts[0] if size == 1 else z3.Concat(*reversed(parts))

    def store(self, st: State, addr: z3.BitVecRef, val: z3.BitVecRef) -> None:
        off = self.offset(addr)
        size = val.size() // 8
        if off + size > 0:
            raise Unsupported("store into the caller's stack frame")
        for k in [k for k, w in st.words.items() if k < off + size and off < k + w.size() // 8]:
            del st.words[k]
        st.words[off] = val
        for i in range(size):
            st.mem[off + i] = z3.Extract(8 * i + 7, 8 * i, val)

    def address(self, st: State, mem: str, post: str | None) -> tuple[z3.BitVecRef, str, z3.BitVecRef | None]:
        m = re.fullmatch(r"\[(.*)\](!?)", mem.strip())
        if not m:
            raise Unsupported(f"memory operand {mem!r} (literal pools and labels are not modelled)")
        parts = _split_operands(m.group(1))
        base_name = parts[0]
        base = self.rd(st, base_name)
        if base.size() != 64:
            raise Unsupported(f"base register {base_name}")
        if len(parts) == 1:
            off = bv(0, 64)
        elif is_imm(parts[1]):
            off = bv(imm(parts[1]) % 2**64, 64)
        elif (addr := self.sym(parts[1])) is not None:
            off = addr
        else:
            off = self.shifted(st, parts, 1, 64)
        if post is not None:
            return base, base_name, base + bv(imm(post) % 2**64, 64)
        addr = base + off
        return addr, base_name, (addr if m.group(2) == "!" else None)

    # --- execution
    def step(self, st: State, i: int) -> tuple[str, object]:
        """Execute instruction i. Returns ('next', None) | ('jump', idx) | ('branch', (cond, idx)) | ('ret', reg)."""
        ins = self.prog.instrs[i]
        op, ops = ins.op, ins.ops
        try:
            return self._step(st, op, ops, i)
        except Unsupported as e:
            raise Unsupported(f"{e} (line {ins.line}: {ins.text})") from None
        except IndexError:
            raise Unsupported(f"missing operand on line {ins.line}: {ins.text}") from None
        except z3.Z3Exception as e:
            msg = e.value.decode() if isinstance(e.value, bytes) else str(e.value)
            if "verflow" in msg:
                raise _OutOfBudget(f"terms grew too large at line {ins.line} ({msg})") from None
            raise Unsupported(f"could not model line {ins.line}: {ins.text} ({msg})") from None

    def _step(self, st: State, op: str, ops: list[str], i: int) -> tuple[str, object]:
        # control flow
        if op == "b":
            return "jump", self.prog.target(ops[0], i)
        if op.startswith("b."):
            return "branch", (self.cond(st, op[2:]), self.prog.target(ops[0], i))
        if op in ("cbz", "cbnz"):
            r = self.rd(st, ops[0])
            c = r == 0 if op == "cbz" else r != 0
            return "branch", (c, self.prog.target(ops[1], i))
        if op in ("tbz", "tbnz"):
            r = self.rd(st, ops[0])
            bit = imm(ops[1])
            c = z3.Extract(bit, bit, r) == (0 if op == "tbz" else 1)
            return "branch", (c, self.prog.target(ops[2], i))
        if op == "ret":
            return "ret", (ops[0] if ops else "x30")
        if op in ("bl", "blr", "br", "braa", "blraa", "retaa", "retab", "eret", "svc", "hvc", "smc", "brk",
                  "udf", "hlt"):
            raise Unsupported(f"'{op}' (calls, indirect branches and traps are not modelled)")
        if op in ("nop", "hint", "bti", "prfm", "dmb", "dsb", "isb", "yield"):
            return "next", None
        if op == DATA_SLOT:
            raise Unsupported("execution reaches data inside the code (the CPU would run it as instructions)")
        if op in ("adr", "adrp"):
            addr = self.sym(ops[1])
            if addr is None:
                raise Unsupported(f"'{op}' to {ops[1]!r}: only addresses of constant data are modelled")
            if op == "adrp" and "@" not in ops[1]:
                addr = addr & ~bv(0xFFF, 64)
            self.wr(st, ops[0], addr)
            return "next", None

        if op in MEMORY:
            self._memory(st, op, ops)
            return "next", None
        first_is_vec = bool(ops) and (_vec(ops[0]) is not None)
        if first_is_vec or op in SIMD_ONLY or (op in SIMD_SCALAR and _fpr(ops[0])):
            self._simd(st, op, ops)
            return "next", None
        if op == "fmov" or (op in ("mov", "umov", "smov") and len(ops) == 2 and _vec(ops[1])):
            self._simd(st, op, ops)
            return "next", None
        self._integer(st, op, ops)
        return "next", None

    # --- integer data processing
    def _integer(self, st: State, op: str, ops: list[str]) -> None:
        rd, wr = self.rd, self.wr
        if op in ("cmp", "cmn", "tst"):
            w = width_of(ops[0])
            zr = "xzr" if w == 64 else "wzr"
            op, ops = {"cmp": "subs", "cmn": "adds", "tst": "ands"}[op], [zr, *ops]
        if op in ("neg", "negs", "ngc", "ngcs", "mvn"):
            w = width_of(ops[0])
            zr = "xzr" if w == 64 else "wzr"
            op, ops = {"neg": "sub", "negs": "subs", "ngc": "sbc", "ngcs": "sbcs", "mvn": "orn"}[op], [ops[0], zr, *ops[1:]]

        d = ops[0]
        w = width_of(d)
        if op in ("add", "adds", "sub", "subs"):
            a = rd(st, ops[1])
            b = self.shifted(st, ops, 2, w)
            if a.size() != w:
                raise Unsupported("operand width")
            if op.startswith("add"):
                r, flags = _add_with_carry(a, b, bv(0, 1))
            else:
                _, flags = _add_with_carry(a, ~b, bv(1, 1))
                r = a - b  # the same value as a + ~b + 1, in a form the normaliser understands
            if op.endswith("s"):
                st.n, st.z, st.c, st.vf = flags
            wr(st, d, r)
        elif op in ("adc", "adcs", "sbc", "sbcs"):
            a, b = rd(st, ops[1]), rd(st, ops[2])
            cin = z3.If(st.c, bv(1, 1), bv(0, 1))
            r, flags = _add_with_carry(a, b if op.startswith("adc") else ~b, cin)
            if op.endswith("s"):
                st.n, st.z, st.c, st.vf = flags
            wr(st, d, r)
        elif op in ("and", "ands", "orr", "eor", "bic", "bics", "orn", "eon"):
            a = rd(st, ops[1])
            b = self.shifted(st, ops, 2, w)
            if op in ("bic", "bics", "orn", "eon"):
                b = ~b
            r = {"and": a & b, "ands": a & b, "bic": a & b, "bics": a & b,
                 "orr": a | b, "orn": a | b, "eor": a ^ b, "eon": a ^ b}[op]
            if op in ("ands", "bics"):
                st.n, st.z, st.c, st.vf = _sign(r), r == 0, z3.BoolVal(False), z3.BoolVal(False)
            wr(st, d, r)
        elif op == "mov":
            if is_imm(ops[1]):
                wr(st, d, bv(imm(ops[1]) % (1 << w), w))
            else:
                wr(st, d, rd(st, ops[1]))
        elif op in ("movz", "movn", "movk"):
            sh = imm(ops[2].split()[1]) if len(ops) > 2 else 0
            v = imm(ops[1])
            if op == "movz":
                wr(st, d, bv((v << sh) % (1 << w), w))
            elif op == "movn":
                wr(st, d, bv(~(v << sh) % (1 << w), w))
            else:
                old = rd(st, d)
                mask = ((1 << 16) - 1) << sh
                wr(st, d, (old & bv(~mask % (1 << w), w)) | bv((v << sh) % (1 << w), w))
        elif op in ("lsl", "lsr", "asr", "ror", "lslv", "lsrv", "asrv", "rorv"):
            a = rd(st, ops[1])
            kind = op[:3]
            if is_imm(ops[2]):
                amt = bv(imm(ops[2]) % w, w)
            else:
                amt = _resize(rd(st, ops[2]), w, signed=False) & bv(w - 1, w)
            wr(st, d, _shift(kind, a, amt))
        elif op in ("mul", "madd", "msub", "mneg"):
            a, b = rd(st, ops[1]), rd(st, ops[2])
            p = a * b
            r = {"mul": p, "mneg": -p}.get(op)
            if r is None:
                acc = rd(st, ops[3])
                r = acc + p if op == "madd" else acc - p
            wr(st, d, r)
        elif op in ("smull", "umull", "smaddl", "umaddl", "smsubl", "umsubl", "smnegl", "umnegl"):
            signed = op[0] == "s"
            a = _resize(rd(st, ops[1]), 64, signed)
            b = _resize(rd(st, ops[2]), 64, signed)
            p = a * b
            if op.endswith("addl"):
                p = rd(st, ops[3]) + p
            elif op.endswith("subl"):
                p = rd(st, ops[3]) - p
            elif op.endswith("negl"):
                p = -p
            wr(st, d, p)
        elif op in ("smulh", "umulh"):
            signed = op == "smulh"
            a = _resize(rd(st, ops[1]), 128, signed)
            b = _resize(rd(st, ops[2]), 128, signed)
            wr(st, d, z3.Extract(127, 64, a * b))
        elif op in ("sdiv", "udiv"):
            a, b = rd(st, ops[1]), rd(st, ops[2])
            q = a / b if op == "sdiv" else z3.UDiv(a, b)
            wr(st, d, z3.If(b == 0, bv(0, w), q))
        elif op in ("csel", "csinc", "csinv", "csneg"):
            a, b = rd(st, ops[1]), rd(st, ops[2])
            alt = {"csel": b, "csinc": b + 1, "csinv": ~b, "csneg": -b}[op]
            wr(st, d, z3.If(self.cond(st, ops[3]), a, alt))
        elif op in ("cset", "csetm"):
            on = bv(1, w) if op == "cset" else bv((1 << w) - 1, w)
            wr(st, d, z3.If(self.cond(st, ops[1]), on, bv(0, w)))
        elif op in ("cinc", "cinv", "cneg"):
            a = rd(st, ops[1])
            alt = {"cinc": a + 1, "cinv": ~a, "cneg": -a}[op]
            wr(st, d, z3.If(self.cond(st, ops[2]), alt, a))
        elif op in ("ccmp", "ccmn"):
            a = rd(st, ops[0])
            b = bv(imm(ops[1]) % (1 << w), w) if is_imm(ops[1]) else rd(st, ops[1])
            nzcv = imm(ops[2])
            r, flags = (_add_with_carry(a, ~b, bv(1, 1)) if op == "ccmp" else _add_with_carry(a, b, bv(0, 1)))
            c = self.cond(st, ops[3])
            imm_flags = [z3.BoolVal(bool(nzcv >> k & 1)) for k in (3, 2, 1, 0)]
            st.n, st.z, st.c, st.vf = (z3.simplify(z3.If(c, f, g)) for f, g in zip(flags, imm_flags))
        elif op in ("sxtb", "sxth", "sxtw", "uxtb", "uxth"):
            bits = {"b": 8, "h": 16, "w": 32}[op[-1]]
            src = rd(st, ops[1])
            wr(st, d, _resize(z3.Extract(bits - 1, 0, src), w, signed=op[0] == "s"))
        elif op in ("ubfx", "sbfx", "ubfiz", "sbfiz", "bfi", "bfxil", "bfc"):
            if op == "bfc":
                lsb, width = imm(ops[1]), imm(ops[2])
                src, kind, src_lsb, pos = bv(0, w), "bfm", 0, lsb
            else:
                lsb, width = imm(ops[2]), imm(ops[3])
                src = rd(st, ops[1])
                kind = {"ubfx": "ubfm", "ubfiz": "ubfm", "sbfx": "sbfm", "sbfiz": "sbfm"}.get(op, "bfm")
                src_lsb, pos = (lsb, 0) if op in ("ubfx", "sbfx", "bfxil") else (0, lsb)
            wr(st, d, _bitfield(kind, rd(st, d), src, src_lsb, width, pos, w))
        elif op in ("ubfm", "sbfm", "bfm"):
            immr, imms = imm(ops[2]), imm(ops[3])
            if imms >= immr:
                src_lsb, width, pos = immr, imms - immr + 1, 0
            else:
                src_lsb, width, pos = 0, imms + 1, w - immr
            wr(st, d, _bitfield(op, rd(st, d), rd(st, ops[1]), src_lsb, width, pos, w))
        elif op == "extr":
            a, b = rd(st, ops[1]), rd(st, ops[2])
            lsb = imm(ops[3])
            wr(st, d, z3.Extract(lsb + w - 1, lsb, z3.Concat(a, b)))
        elif op in ("clz", "cls", "rbit", "rev", "rev16", "rev32", "rev64", "ctz", "cnt", "abs"):
            wr(st, d, _unary(op, rd(st, ops[1]), w))
        elif op in ("smax", "smin", "umax", "umin"):
            a = rd(st, ops[1])
            b = bv(imm(ops[2]) % (1 << w), w) if is_imm(ops[2]) else rd(st, ops[2])
            lt = {"s": a < b, "u": z3.ULT(a, b)}[op[0]]
            wr(st, d, z3.If(lt, b, a) if op.endswith("max") else z3.If(lt, a, b))
        else:
            raise Unsupported(f"instruction '{op}' is not modelled")

    # --- loads and stores
    def _memory(self, st: State, op: str, ops: list[str]) -> None:
        pair = op in ("ldp", "stp", "ldpsw", "ldnp", "stnp")
        regs = ops[:2] if pair else ops[:1]
        mem_i = len(regs)
        post = ops[mem_i + 1] if len(ops) > mem_i + 1 else None
        addr, base, wb = self.address(st, ops[mem_i], post)
        size_of = {"ldrb": 1, "strb": 1, "ldurb": 1, "sturb": 1, "ldrsb": 1, "ldursb": 1,
                   "ldrh": 2, "strh": 2, "ldurh": 2, "sturh": 2, "ldrsh": 2, "ldursh": 2,
                   "ldrsw": 4, "ldursw": 4, "ldpsw": 4}
        size = size_of.get(op) or width_of(regs[0]) // 8
        signed = op.startswith(("ldrs", "ldurs", "ldps"))
        for k, r in enumerate(regs):
            a = addr + k * size
            if op.startswith(("st",)):
                self.store(st, a, _low(self.rd(st, r), size * 8))
            else:
                val = self.load(st, a, size)
                self.wr(st, r, _resize(val, width_of(r), signed) if val.size() != width_of(r) else val)
        if wb is not None:
            self.wr(st, base, wb)

    # --- SIMD subset (what scalar tricks like NEON popcount use)
    def _simd(self, st: State, op: str, ops: list[str]) -> None:
        rd, wr = self.rd, self.wr

        def vget(name: str) -> z3.BitVecRef:
            v = _vec(name)
            if v is None:
                raise Unsupported(f"vector operand {name!r}")
            return st.v[v.n]

        def lanes_of(name: str) -> tuple[list[z3.BitVecRef], int]:
            v = _vec(name)
            if v is None or v.count is None:
                raise Unsupported(f"vector operand {name!r}")
            return _lanes(st.v[v.n], v.esize, v.count), v.esize

        def put(name: str, ls: list[z3.BitVecRef]) -> None:
            v = _vec(name)
            st.v[v.n] = z3.simplify(_pack(ls))

        def elem(name: str) -> z3.BitVecRef:
            v = _vec(name)
            if v is None or v.index is None:
                raise Unsupported(f"vector element {name!r}")
            lo = v.index * v.esize
            return z3.Extract(lo + v.esize - 1, lo, st.v[v.n])

        def set_elem(name: str, val: z3.BitVecRef) -> None:
            v = _vec(name)
            lo, hi = v.index * v.esize, v.index * v.esize + v.esize - 1
            old = st.v[v.n]
            parts = []
            if hi < 127:
                parts.append(z3.Extract(127, hi + 1, old))
            parts.append(val)
            if lo > 0:
                parts.append(z3.Extract(lo - 1, 0, old))
            st.v[v.n] = z3.simplify(z3.Concat(*parts) if len(parts) > 1 else parts[0])

        d = ops[0]
        dv = _vec(d)
        if op == "fmov":
            if is_imm(ops[1]):
                raise Unsupported("floating-point immediates")
            src = elem(ops[1]) if (_vec(ops[1]) and _vec(ops[1]).index is not None) else rd(st, ops[1])
            if dv is not None:
                set_elem(d, src)
            else:
                wr(st, d, src)
        elif op in ("mov", "umov", "smov", "ins", "dup") and dv is None:
            # general or scalar FP destination, element source
            val = elem(ops[1])
            w = width_of(d)
            wr(st, d, _resize(val, w, signed=op == "smov") if val.size() != w else val)
        elif op in ("mov", "ins") and dv is not None and dv.index is not None:
            src = elem(ops[1]) if _vec(ops[1]) else rd(st, ops[1])
            set_elem(d, _low(src, dv.esize))
        elif op == "dup":
            src = elem(ops[1]) if _vec(ops[1]) else rd(st, ops[1])
            put(d, [_low(src, dv.esize)] * dv.count)
        elif op in ("mov", "orr", "and", "eor", "bic", "orn", "add", "sub", "mul", "umax", "umin", "smax", "smin",
                    "cmeq", "cmgt", "cmge", "cmhi", "cmhs", "cmtst", "addp") and dv is not None and dv.count:
            if op == "mov":
                op, ops = "orr", [d, ops[1], ops[1]]
            if op == "addp" and dv.count:
                la, es = lanes_of(ops[1])
                lb, _ = lanes_of(ops[2])
                both = la + lb
                put(d, [both[2 * k] + both[2 * k + 1] for k in range(dv.count)])
                return
            if len(ops) == 3 and is_imm(ops[2]):  # cmeq vd, vn, #0
                la, es = lanes_of(ops[1])
                lb = [bv(imm(ops[2]) % (1 << es), es)] * len(la)
            elif op in ("orr", "bic") and is_imm(ops[1]):
                raise Unsupported("vector logical immediates")
            else:
                la, es = lanes_of(ops[1])
                lb, _ = lanes_of(ops[2])
            ones = bv((1 << es) - 1, es)
            zero = bv(0, es)
            fns = {
                "orr": lambda a, b: a | b, "and": lambda a, b: a & b, "eor": lambda a, b: a ^ b,
                "bic": lambda a, b: a & ~b, "orn": lambda a, b: a | ~b, "add": lambda a, b: a + b,
                "sub": lambda a, b: a - b, "mul": lambda a, b: a * b,
                "umax": lambda a, b: z3.If(z3.UGT(a, b), a, b), "umin": lambda a, b: z3.If(z3.ULT(a, b), a, b),
                "smax": lambda a, b: z3.If(a > b, a, b), "smin": lambda a, b: z3.If(a < b, a, b),
                "cmeq": lambda a, b: z3.If(a == b, ones, zero), "cmgt": lambda a, b: z3.If(a > b, ones, zero),
                "cmge": lambda a, b: z3.If(a >= b, ones, zero), "cmhi": lambda a, b: z3.If(z3.UGT(a, b), ones, zero),
                "cmhs": lambda a, b: z3.If(z3.UGE(a, b), ones, zero),
                "cmtst": lambda a, b: z3.If((a & b) != 0, ones, zero),
            }
            put(d, [fns[op](a, b) for a, b in zip(la, lb)])
        elif op in ("not", "mvn", "neg", "abs", "cnt", "rbit", "rev16", "rev32", "rev64") and dv is not None:
            la, es = lanes_of(ops[1])
            if op in ("not", "mvn"):
                out = [~a for a in la]
            elif op == "neg":
                out = [-a for a in la]
            elif op == "abs":
                out = [z3.If(a < 0, -a, a) for a in la]
            elif op == "cnt":
                out = [_popcount(a) for a in la]
            elif op == "rbit":
                out = [_unary("rbit", a, es) for a in la]
            else:  # rev16/32/64: reverse the elements inside each 16/32/64-bit container
                group = int(op[3:]) // es
                if group < 1:
                    raise Unsupported(f"{op} on .{es}-bit elements")
                out = []
                for g in range(0, len(la), group):
                    out.extend(reversed(la[g:g + group]))
            put(d, out)
        elif op in ("shl", "ushr", "sshr") and dv is not None:
            la, es = lanes_of(ops[1])
            amt = bv(imm(ops[2]), es)
            out = [a << amt if op == "shl" else (z3.LShR(a, amt) if op == "ushr" else a >> amt) for a in la]
            put(d, out)
        elif op in ("uaddlv", "saddlv", "addv", "umaxv", "uminv", "smaxv", "sminv"):
            la, es = lanes_of(ops[1])
            w = width_of(d)
            signed = op[0] == "s"
            if op.endswith("addlv"):
                acc = bv(0, w)
                for a in la:
                    acc = acc + _resize(a, w, signed)
            elif op == "addv":
                acc = la[0]
                for a in la[1:]:
                    acc = acc + a
            else:
                acc = la[0]
                for a in la[1:]:
                    if op == "umaxv":
                        acc = z3.If(z3.UGT(a, acc), a, acc)
                    elif op == "uminv":
                        acc = z3.If(z3.ULT(a, acc), a, acc)
                    elif op == "smaxv":
                        acc = z3.If(a > acc, a, acc)
                    else:
                        acc = z3.If(a < acc, a, acc)
            wr(st, d, acc)
        elif op == "addp" and dv is None:  # addp d0, v0.2d
            la, _ = lanes_of(ops[1])
            wr(st, d, la[0] + la[1])
        elif op in ("uaddlp", "saddlp") and dv is not None:
            la, es = lanes_of(ops[1])
            signed = op[0] == "s"
            put(d, [_resize(la[2 * k], 2 * es, signed) + _resize(la[2 * k + 1], 2 * es, signed)
                    for k in range(len(la) // 2)])
        elif op in ("umull", "smull", "umull2", "smull2", "umlal", "smlal", "umlal2", "smlal2") \
                and dv is not None and dv.count:
            # Widening multiply: the sources are the low (or, for ...2, high) half-width elements.
            # Read them from the raw registers: Apple's `umull.2d v1, v0, v1` names only the
            # destination arrangement.
            es, signed, high = dv.esize // 2, op[0] == "s", op.endswith("2")

            def half(name: str) -> list[z3.BitVecRef]:
                v = _vec(name)
                if v is None:
                    raise Unsupported(f"vector operand {name!r}")
                ls = _lanes(st.v[v.n], es, 2 * dv.count)
                return ls[dv.count:] if high else ls[:dv.count]

            prods = [_resize(a, 2 * es, signed) * _resize(b, 2 * es, signed)
                     for a, b in zip(half(ops[1]), half(ops[2]))]
            if "mlal" in op:
                acc, _ = lanes_of(d)
                prods = [p + a for p, a in zip(prods, acc)]
            put(d, prods)
        elif op in ("uzp1", "uzp2", "zip1", "zip2", "trn1", "trn2") and dv is not None and dv.count:
            la, _ = lanes_of(ops[1])
            lb, _ = lanes_of(ops[2])
            n, odd = dv.count, op.endswith("2")
            if op.startswith("uzp"):
                out = (la + lb)[odd::2]
            elif op.startswith("zip"):
                base = n // 2 if odd else 0
                out = [x for k in range(n // 2) for x in (la[base + k], lb[base + k])]
            else:
                out = [x for k in range(0, n, 2) for x in (la[k + odd], lb[k + odd])]
            put(d, out)
        elif op in ("ushl", "sshl") and dv is not None and dv.count:
            # Shift each lane by the signed low byte of the matching lane: left if >= 0, else right.
            la, es = lanes_of(ops[1])
            lb, _ = lanes_of(ops[2])
            out = []
            for a, b in zip(la, lb):
                s = z3.SignExt(es - 8, z3.Extract(7, 0, b)) if es > 8 else b
                right = -s
                if op == "ushl":
                    r = z3.If(z3.UGE(right, es), bv(0, es), z3.LShR(a, right))
                else:
                    r = z3.If(z3.UGE(right, es), a >> (es - 1), a >> right)
                out.append(z3.If(s >= 0, z3.If(z3.UGE(s, es), bv(0, es), a << s), r))
            put(d, out)
        elif op in ("movi", "mvni"):
            v = imm(ops[1])
            if len(ops) > 2:
                kind, amt = ops[2].lower().split()
                if kind != "lsl":
                    raise Unsupported(f"movi modifier {ops[2]!r}")
                v <<= imm(amt)
            if dv is None:  # movi d0, #imm
                wr(st, d, bv(v % (1 << 64), width_of(d)))
                return
            es = dv.esize
            lane = bv(v % (1 << es), es)
            if op == "mvni":
                lane = ~lane
            put(d, [lane] * dv.count)
        else:
            raise Unsupported(f"SIMD instruction '{op}' with these operands is not modelled")


MEMORY = {"ldr", "str", "ldrb", "strb", "ldrh", "strh", "ldrsb", "ldrsh", "ldrsw", "ldur", "stur", "ldurb",
          "sturb", "ldurh", "sturh", "ldursb", "ldursh", "ldursw", "ldp", "stp", "ldpsw", "ldnp", "stnp"}
SIMD_ONLY = {"uaddlv", "saddlv", "addv", "umaxv", "uminv", "smaxv", "sminv", "uaddlp", "saddlp", "movi", "mvni",
             "ins", "dup", "ushr", "sshr", "shl", "cmeq", "cmgt", "cmge", "cmhi", "cmhs", "cmtst", "not"}
SIMD_SCALAR = {"addp", "movi"}


def _low(v: z3.BitVecRef, bits: int) -> z3.BitVecRef:
    return v if v.size() == bits else z3.Extract(bits - 1, 0, v)


def _resize(v: z3.BitVecRef, w: int, signed: bool) -> z3.BitVecRef:
    if v.size() == w:
        return v
    if v.size() > w:
        return z3.Extract(w - 1, 0, v)
    return (z3.SignExt if signed else z3.ZeroExt)(w - v.size(), v)


def _sign(r: z3.BitVecRef) -> z3.BoolRef:
    return z3.Extract(r.size() - 1, r.size() - 1, r) == 1


def _shift(kind: str, a: z3.BitVecRef, amt: z3.BitVecRef) -> z3.BitVecRef:
    if kind == "lsl":
        # A constant left shift as a multiplication keeps polynomial normal forms comparable.
        return a * (1 << amt.as_long()) if z3.is_bv_value(amt) else a << amt
    if kind == "lsr":
        return z3.LShR(a, amt)
    if kind == "asr":
        return a >> amt
    return z3.RotateRight(a, amt)


def _add_with_carry(a, b, cin):
    w = a.size()
    r = a + b + z3.ZeroExt(w - 1, cin)
    usum = z3.ZeroExt(1, a) + z3.ZeroExt(1, b) + z3.ZeroExt(w, cin)
    ssum = z3.SignExt(1, a) + z3.SignExt(1, b) + z3.ZeroExt(w, cin)
    flags = (_sign(r), r == 0, z3.Extract(w, w, usum) == 1, ssum != z3.SignExt(1, r))
    return r, tuple(z3.simplify(f) for f in flags)


def _bitfield(kind: str, old, src, src_lsb: int, width: int, pos: int, w: int):
    if width < 1 or src_lsb + width > w or pos + width > w:
        raise Unsupported("bitfield out of range")
    field_ = z3.Extract(src_lsb + width - 1, src_lsb, src)
    if kind == "bfm":
        parts = []
        if pos + width < w:
            parts.append(z3.Extract(w - 1, pos + width, old))
        parts.append(field_)
        if pos > 0:
            parts.append(z3.Extract(pos - 1, 0, old))
        return z3.Concat(*parts) if len(parts) > 1 else parts[0]
    ext = z3.SignExt if kind == "sbfm" else z3.ZeroExt
    wide = ext(w - width, field_) if width < w else field_
    return wide << pos


def _popcount(a):
    w = a.size()
    out = bv(0, w)
    for i in range(w):
        out = out + z3.ZeroExt(w - 1, z3.Extract(i, i, a))
    return out


def _unary(op: str, a, w: int):
    if op == "clz":
        r = bv(w, w)
        for i in range(w):
            r = z3.If(z3.Extract(i, i, a) == 1, bv(w - 1 - i, w), r)
        return r
    if op == "cls":
        y = z3.Extract(w - 1, 1, a) ^ z3.Extract(w - 2, 0, a)
        return z3.ZeroExt(1, _unary("clz", y, w - 1))
    if op == "ctz":
        r = bv(w, w)
        for i in reversed(range(w)):
            r = z3.If(z3.Extract(i, i, a) == 1, bv(i, w), r)
        return r
    if op == "cnt":
        return _popcount(a)
    if op == "abs":
        return z3.If(a < 0, -a, a)
    if op == "rbit":
        return z3.Concat(*[z3.Extract(i, i, a) for i in range(w)]) if w > 1 else a
    nbytes = w // 8
    bytes_ = [z3.Extract(8 * i + 7, 8 * i, a) for i in range(nbytes)]  # little end first
    chunk = {"rev": w, "rev64": 64, "rev32": 32, "rev16": 16}[op] // 8
    if chunk > nbytes:
        raise Unsupported(f"{op} on a {w}-bit register")
    out = []
    for g in range(0, nbytes, chunk):
        out.extend(reversed(bytes_[g:g + chunk]))
    return z3.Concat(*reversed(out))


def _lanes(v128, esize: int, count: int):
    return [z3.Extract(i * esize + esize - 1, i * esize, v128) for i in range(count)]


def _pack(ls):
    v = ls[0] if len(ls) == 1 else z3.Concat(*reversed(ls))
    return v if v.size() == 128 else z3.ZeroExt(128 - v.size(), v)


# ----------------------------------------------------------------------------- symbolic execution

@dataclass
class Route:
    cond: z3.BoolRef
    state: State
    ret_reg: str


@dataclass
class Inputs:
    """Symbolic arguments, the range precondition, and the clean-upper-bits assumption."""
    spec: FunctionSpec
    args: list[z3.BitVecRef]
    upper: list[z3.BitVecRef | None]
    pre: z3.BoolRef
    clean: z3.BoolRef

    @classmethod
    def make(cls, spec: FunctionSpec) -> Inputs:
        if len(spec.args) > 8:
            raise Unsupported("more than 8 arguments")
        args, upper, pre, clean = [], [], [], []
        for a in spec.args:
            if a.type == "int32_array":
                raise Unsupported("array (pointer) arguments are not modelled")
            w = 64 if a.type.endswith("64") else 32
            v = z3.BitVec(f"arg_{a.name}", w)
            lo, hi = a.range or INT_BOUNDS[a.type]
            if a.type.startswith("u"):
                pre += [z3.ULE(bv(lo, w), v), z3.ULE(v, bv(hi, w))]
            else:
                pre += [bv(lo % 2**w, w) <= v, v <= bv(hi % 2**w, w)]
            args.append(v)
            if w == 32:
                u = z3.BitVec(f"upper_{a.name}", 32)
                upper.append(u)
                ext = z3.Extract(63, 32, (z3.ZeroExt if a.type == "uint32" else z3.SignExt)(32, v))
                clean.append(u == ext)
            else:
                upper.append(None)
        return cls(spec, args, upper, z3.And(*pre) if pre else z3.BoolVal(True),
                   z3.And(*clean) if clean else z3.BoolVal(True))

    def clean_substitution(self) -> list[tuple[z3.BitVecRef, z3.BitVecRef]]:
        """upper_i := the sign/zero extension of arg_i, as the test harness passes it."""
        return [(u, z3.Extract(63, 32, (z3.ZeroExt if a.type == "uint32" else z3.SignExt)(32, v)))
                for a, v, u in zip(self.spec.args, self.args, self.upper) if u is not None]

    def registers(self, clean: bool) -> list[z3.BitVecRef]:
        regs = []
        for a, v, u in zip(self.spec.args, self.args, self.upper):
            if u is None:
                regs.append(v)
            elif clean:
                regs.append((z3.ZeroExt if a.type == "uint32" else z3.SignExt)(32, v))
            else:
                regs.append(z3.Concat(u, v))
        return regs


INIT = {"x": [z3.BitVec(f"x{i}_0", 64) for i in range(31)], "v": [z3.BitVec(f"v{i}_0", 128) for i in range(32)],
        "sp": z3.BitVec("sp_0", 64)}


def _initial_state(inputs: Inputs, clean: bool, concrete: dict[str, int] | None = None) -> State:
    st = State()
    st.x = list(INIT["x"])
    regs = inputs.registers(clean)
    if concrete is not None:
        subs = [(v, bv(concrete[a.name] % (1 << v.size()), v.size())) for a, v in zip(inputs.spec.args, inputs.args)]
        regs = [z3.simplify(z3.substitute(r, *subs)) for r in regs]
    for i, r in enumerate(regs):
        st.x[i] = r
    st.v = list(INIT["v"])
    st.sp = INIT["sp"]
    st.n = z3.Bool("n_0")
    st.z = z3.Bool("z_0")
    st.c = z3.Bool("c_0")
    st.vf = z3.Bool("v_0")
    return st


def execute(asm: str, name: str, inputs: Inputs, clean: bool, deadline: float,
            max_paths: int = MAX_PATHS, max_steps: int = MAX_STEPS,
            concrete: dict[str, int] | None = None) -> list[Route]:
    """All feasible paths from `_name` to `ret`, with their path conditions.

    With `concrete` argument values every branch condition folds to true or false, so
    this is a plain interpreter for the lifted semantics.
    """
    prog = parse(asm)
    entry = f"_{name}"
    if entry not in prog.labels:
        raise Unsupported(f"no {entry} label")
    m = Machine(prog, INIT["sp"])
    solver = z3.Solver()
    solver.add(inputs.pre)
    if clean:
        solver.add(inputs.clean)

    def feasible(conds: list[z3.BoolRef]) -> bool:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise _OutOfBudget("out of time")
        solver.set("timeout", max(1, int(remaining * 1000)))
        solver.push()
        solver.add(*conds)
        r = solver.check()
        solver.pop()
        return r != z3.unsat  # unknown counts as reachable (sound; the budget stops runaway loops)

    work = [(prog.labels[entry], _initial_state(inputs, clean, concrete), [])]
    paths: list[Route] = []
    steps = 0
    while work:
        i, st, conds = work.pop()
        while True:
            steps += 1
            if steps > max_steps:
                raise _OutOfBudget(f"more than {max_steps} instructions executed (unbounded loop?)")
            if steps % 512 == 0 and time.monotonic() > deadline:
                raise _OutOfBudget("out of time")
            if i >= len(prog.instrs):
                raise Unsupported("execution runs past the last instruction")
            kind, info = m.step(st, i)
            if kind == "next":
                i += 1
            elif kind == "jump":
                i = info
            elif kind == "ret":
                paths.append(Route(z3.And(*conds) if conds else z3.BoolVal(True), st, info))
                if len(paths) > max_paths:
                    raise _OutOfBudget(f"more than {max_paths} paths")
                break
            else:
                c, target = info
                c = z3.simplify(c)
                if z3.is_true(c):
                    i = target
                elif z3.is_false(c):
                    i += 1
                else:
                    take, fall = feasible(conds + [c]), feasible(conds + [z3.Not(c)])
                    if take and fall:
                        work.append((target, st.copy(), conds + [c]))
                        conds = conds + [z3.Not(c)]
                        i += 1
                    elif take:
                        i = target
                    elif fall:
                        i += 1
                    else:
                        break  # the path itself is unreachable
    if not paths:
        raise Unsupported("no path reaches ret")
    return paths


def _merge_terms(paths: list[tuple[z3.BoolRef, z3.ExprRef]]) -> z3.ExprRef:
    out = paths[-1][1]
    for cond, val in reversed(paths[:-1]):
        out = z3.If(cond, val, out)
    return out


def _merge(paths: list[Route], value) -> z3.ExprRef:
    """One term for the whole function: under the precondition exactly one path condition holds."""
    out = value(paths[-1])
    for p in reversed(paths[:-1]):
        out = z3.If(p.cond, value(p), out)
    return out


def _ret_value(spec: FunctionSpec):
    w = 64 if spec.returns.endswith("64") else 32

    def value(p: Route) -> z3.BitVecRef:
        x0 = p.state.x[0]
        return x0 if w == 64 else z3.Extract(31, 0, x0)
    return value


def _as_int(v: int, type_: str) -> int:
    w = 64 if type_.endswith("64") else 32
    v %= 1 << w
    return v - (1 << w) if not type_.startswith("u") and v >> (w - 1) else v


# x19-x29 are callee-saved; x18 is the platform register, reserved on Apple platforms.
CALLEE_SAVED = ["x18", *(f"x{i}" for i in range(19, 30))]


def prove(spec: FunctionSpec, reference_asm: str, candidate_asm: str, timeout: float = 60.0,
          max_paths: int = MAX_PATHS, max_steps: int = MAX_STEPS) -> SmtResult:
    """Prove the candidate equal to the reference for every input in the spec's ranges."""
    t0 = time.monotonic()
    deadline = t0 + timeout

    def done(r: SmtResult) -> SmtResult:
        r.seconds = round(time.monotonic() - t0, 3)
        return r

    try:
        inputs = Inputs.make(spec)
    except Unsupported as e:
        return done(SmtResult("unknown", str(e)))
    try:
        ref = execute(reference_asm, spec.name, inputs, True, deadline, max_paths, max_steps)
    except (Unsupported, _OutOfBudget) as e:
        return done(SmtResult("unknown", f"original: {e}"))
    try:
        cand = execute(candidate_asm, spec.name, inputs, False, deadline, max_paths, max_steps)
    except (Unsupported, _OutOfBudget) as e:
        return done(SmtResult("unknown", str(e), paths=[len(ref), 0]))
    paths = [len(ref), len(cand)]

    value = _ret_value(spec)
    ref_ret, cand_ret = _merge(ref, value), _merge(cand, value)
    cand_clean = z3.simplify(z3.substitute(cand_ret, *inputs.clean_substitution())) if inputs.clean_substitution() \
        else cand_ret

    def check(*constraints, cap: float | None = None) -> z3.ModelRef | None | str:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return "timeout"
        s = z3.Solver()
        s.set("timeout", max(1, int(min(remaining, cap or remaining) * 1000)))
        s.add(inputs.pre, *constraints)
        r = s.check()
        if r == z3.sat:
            return s.model()
        return None if r == z3.unsat else "timeout"

    def differ(a: z3.BitVecRef, b: z3.BitVecRef, *conds: z3.BoolRef,
               cap: float | None = None) -> z3.ModelRef | None | str:
        """An input satisfying conds where a != b, None if there is none, or "timeout".

        Two cheap stages first, which can only prove equality: polynomial normal form
        (3x*x - 5x vs (3x - 5)*x), then multiplication and division replaced by
        uninterpreted functions (sound: the real operations are one interpretation of
        them), which avoids bit-blasting a multiplier or divider both sides share.
        """
        if z3.is_true(z3.simplify(_normal(a) == _normal(b))):
            return None
        abstracted, (ua, ub, *uconds) = _abstract([a, b, *conds])
        if abstracted:
            remaining = deadline - time.monotonic()
            s = z3.Solver()
            s.set("timeout", max(1, int(min(10.0, remaining / 4) * 1000)))
            s.add(inputs.pre, *uconds, ua != ub)
            if s.check() == z3.unsat:
                return None
        return check(*conds, a != b, cap=cap)

    def differ_by_path(ref: list[Route], cand: list[tuple[z3.BoolRef, z3.BitVecRef]]):
        """`differ` on the merged terms; if that is slow, one small query per pair of paths.

        One merged query suits loops unrolled into many similar paths (popcount); pairs
        suit branchy code, where most pairs share a value or cannot both be taken.
        """
        merged = (_merge(ref, value), _merge_terms(cand))
        if len(ref) * len(cand) > MAX_PAIRS:
            return differ(*merged)
        m = differ(*merged, cap=MERGED_FIRST_SECONDS)
        if m != "timeout":
            return m
        for p in ref:
            rv = z3.simplify(value(p))
            for cond, cv in cand:
                if z3.is_true(z3.simplify(rv == cv)):
                    continue
                m = differ(rv, cv, p.cond, cond)
                if m is not None:
                    return m
        return None

    def cex(model: z3.ModelRef, kind: str, reason: str, cand_term: z3.BitVecRef) -> SmtResult:
        args = {a.name: _as_int(model.eval(v, model_completion=True).as_long(), a.type)
                for a, v in zip(spec.args, inputs.args)}
        exp = _as_int(model.eval(ref_ret, model_completion=True).as_long(), spec.returns)
        got = _as_int(model.eval(cand_term, model_completion=True).as_long(), spec.returns)
        call = f"{spec.name}({', '.join(f'{k}={v}' for k, v in args.items())})"
        return done(SmtResult("failed", reason.format(call=call, exp=exp, got=got, model=model), kind, args,
                              exp, got, paths))

    # 1. A wrong result with the argument registers as the test harness passes them.
    subs = inputs.clean_substitution()
    clean_paths = [(z3.simplify(z3.substitute(p.cond, *subs)), z3.simplify(z3.substitute(value(p), *subs)))
                   if subs else (p.cond, value(p)) for p in cand]
    m = differ_by_path(ref, clean_paths)
    if m == "timeout":
        return done(SmtResult("unknown", "Z3 ran out of time", paths=paths))
    if m is not None:
        return cex(m, "mismatch", "{call}: expected {exp}, got {got}", cand_clean)

    # 2. A wrong result only when the undefined upper halves of 32-bit argument registers are not clean.
    m = differ(ref_ret, cand_ret) if _mentions(cand_ret, [u for u in inputs.upper if u is not None]) else None
    if m == "timeout":
        return done(SmtResult("unknown", "Z3 ran out of time (upper-bits check)", paths=paths))
    if m is not None:
        regs = ", ".join(f"x{i}" for i, (a, u) in enumerate(zip(spec.args, inputs.upper)) if u is not None)
        return cex(m, "abi", "{call} returns {got} instead of {exp} when the upper 32 bits of the argument "
                   f"register ({regs}) are not a sign/zero extension: the Apple arm64 ABI leaves them "
                   "undefined, so use the w register", cand_ret)

    # 3. Callee-saved registers, sp, and the return address.
    bad = []
    reader = Machine(parse(""), INIT["sp"])
    for p in cand:
        st = p.state
        keep = [st.x[int(r[1:])] == INIT["x"][int(r[1:])] for r in CALLEE_SAVED]
        keep.append(st.sp == INIT["sp"])
        keep += [z3.Extract(63, 0, st.v[k]) == z3.Extract(63, 0, INIT["v"][k]) for k in range(8, 16)]
        ret_to = reader.rd(st, p.ret_reg)
        keep.append(ret_to == INIT["x"][30])
        bad.append(z3.And(p.cond, z3.Not(z3.And(*keep))))
    m = check(z3.Or(*bad))  # any argument bits: the ABI holds for every caller
    if m == "timeout":
        return done(SmtResult("unknown", "Z3 ran out of time (callee-saved check)", paths=paths))
    if m is not None:
        which = _clobbered(m, cand)
        what = "reserved by the platform" if which == "x18" else "callee-saved"
        return done(SmtResult("failed", f"does not preserve {which} ({what} in the Apple arm64 ABI)",
                              "callee_saved", paths=paths))
    return done(SmtResult("proved", f"equal to the original for every input in range "
                                    f"({paths[0]} original path(s), {paths[1]} candidate path(s))", paths=paths))


class MagicDivision:
    """Turns compilers' division-by-constant code back into a division, where that is exact.

    clang writes x / 10 for a 32-bit x as the top bits of x * 0xcccccccd: (x * M) >> 35.
    Z3 cannot relate that to a real division in reasonable time, so matching terms
    Extract(W-1, s, M * ZeroExt(x)) are rewritten to x / d, but only after this check
    (Granlund and Montgomery, 1994): with e = M*d - 2^s, if 0 <= e and (2^n - 1) * e < 2^s
    then floor(x * M / 2^s) == floor(x / d) for every n-bit x. It is exact integer
    arithmetic on the constants, done once per (M, s, n), so a rewrite never changes a
    term's value; a pattern that fails the check is left alone.

    Covered: unsigned division of a zero-extended value by a multiply-high (umull + lsr,
    the digit loops). Not covered: signed division and the add-and-shift fix-up forms.
    """

    def __init__(self) -> None:
        self.cache: dict[int, tuple[z3.ExprRef, z3.ExprRef]] = {}  # keeps the key alive with its id

    @staticmethod
    def divisor(m: int, s: int, n: int) -> int | None:
        """d with floor(x*m / 2^s) == floor(x/d) for all 0 <= x < 2^n, or None."""
        if m <= 0 or s <= 0:
            return None
        d = -(-(1 << s) // m)  # ceil(2^s / m)
        e = m * d - (1 << s)
        if d < 2 or e < 0 or ((1 << n) - 1) * e >= (1 << s):
            return None
        return d

    def rewrite(self, e: z3.ExprRef) -> z3.ExprRef:
        if not z3.is_app(e) or e.num_args() == 0:
            return e
        hit = self.cache.get(e.get_id())
        if hit is not None:
            return hit[1]
        kids = [self.rewrite(c) for c in e.children()]
        out = e if all(z3.eq(a, b) for a, b in zip(kids, e.children())) else e.decl()(*kids)
        for rule in (self._quotient, self._widened):
            new = rule(out)
            if new is not None:
                out = new
                break
        self.cache[e.get_id()] = (e, out)
        return out

    def _quotient(self, e: z3.ExprRef) -> z3.ExprRef | None:
        """Extract(W-1, s, M * ZeroExt(x)) -> x / d."""
        if not z3.is_app_of(e, z3.Z3_OP_EXTRACT):
            return None
        hi, s = e.params()
        mul = e.arg(0)
        if not z3.is_app_of(mul, z3.Z3_OP_BMUL) or mul.num_args() != 2 or hi != mul.size() - 1:
            return None
        a, b = mul.arg(0), mul.arg(1)
        if z3.is_bv_value(b):
            a, b = b, a
        x = _zero_extended(b)
        if not z3.is_bv_value(a) or x is None:
            return None
        m, n, w = a.as_long(), x.size(), mul.size()
        if ((1 << n) - 1) * m >= (1 << w):  # the product must not wrap
            return None
        d = self.divisor(m, s, n)
        if d is None:
            return None
        q = z3.UDiv(x, bv(d, n))  # < 2^(w-s), since it equals the extracted bits
        return _resize(q, hi - s + 1, signed=False)

    @staticmethod
    def _widened(e: z3.ExprRef) -> z3.ExprRef | None:
        """Concat(0, Extract(j-1, 0, x / d)) -> ZeroExt(x / d) when the quotient fits in j bits."""
        if not z3.is_app_of(e, z3.Z3_OP_CONCAT) or e.num_args() != 2:
            return None
        zero, low = e.arg(0), e.arg(1)
        if not (z3.is_bv_value(zero) and zero.as_long() == 0 and z3.is_app_of(low, z3.Z3_OP_EXTRACT)):
            return None
        hi, lo = low.params()
        q = low.arg(0)
        if lo != 0 or q.size() > e.size() or q.decl().kind() not in (z3.Z3_OP_BUDIV, z3.Z3_OP_BUDIV_I):
            return None
        x, d = q.arg(0), q.arg(1)
        if not z3.is_bv_value(d) or d.as_long() == 0:
            return None
        if ((1 << x.size()) - 1) // d.as_long() >= (1 << (hi + 1)):
            return None
        return _resize(q, e.size(), signed=False)


def _zero_extended(e: z3.ExprRef) -> z3.ExprRef | None:
    """x when e is ZeroExt(k, x) or Concat(0, x...), else None."""
    if z3.is_app_of(e, z3.Z3_OP_ZERO_EXT):
        return e.arg(0)
    if z3.is_app_of(e, z3.Z3_OP_CONCAT) and e.num_args() >= 2:
        head = e.arg(0)
        if z3.is_bv_value(head) and head.as_long() == 0:
            rest = [e.arg(i) for i in range(1, e.num_args())]
            return rest[0] if len(rest) == 1 else z3.Concat(*rest)
    return None


def _normal(e: z3.ExprRef) -> z3.ExprRef:
    return z3.simplify(e, som=True, mul2concat=False, bv_le_extra=True)


def _mentions(e: z3.ExprRef, consts: list[z3.ExprRef]) -> bool:
    want = {c.get_id() for c in consts}
    seen: set[int] = set()
    todo = [z3.simplify(e)]
    while todo:
        t = todo.pop()
        if t.get_id() in seen:
            continue
        seen.add(t.get_id())
        if t.get_id() in want:
            return True
        todo.extend(t.children())
    return False


_ABSTRACT_OPS = {z3.Z3_OP_BSDIV: "sdiv", z3.Z3_OP_BUDIV: "udiv", z3.Z3_OP_BSREM: "srem", z3.Z3_OP_BUREM: "urem",
                 z3.Z3_OP_BSMOD: "smod", z3.Z3_OP_BSDIV_I: "sdiv_i", z3.Z3_OP_BUDIV_I: "udiv_i",
                 z3.Z3_OP_BSREM_I: "srem_i", z3.Z3_OP_BUREM_I: "urem_i", z3.Z3_OP_BSMOD_I: "smod_i"}


def _abstract(exprs: list[z3.ExprRef]) -> tuple[bool, list[z3.ExprRef]]:
    """Replace non-linear multiplication and division by uninterpreted functions, shared across exprs.

    Returns whether anything was replaced, and the new exprs.
    """
    funcs: dict[tuple[str, int], z3.FuncDeclRef] = {}
    memo: dict[int, z3.ExprRef] = {}

    def fn(name: str, w: int) -> z3.FuncDeclRef:
        if (name, w) not in funcs:
            funcs[name, w] = z3.Function(f"abs_{name}{w}", z3.BitVecSort(w), z3.BitVecSort(w), z3.BitVecSort(w))
        return funcs[name, w]

    def go(e: z3.ExprRef) -> z3.ExprRef:
        if e.get_id() in memo:
            return memo[e.get_id()]
        if not z3.is_app(e) or e.num_args() == 0:
            return e
        kids = [go(c) for c in e.children()]
        kind = e.decl().kind()
        if kind == z3.Z3_OP_BMUL:
            consts = [k for k in kids if z3.is_bv_value(k)]
            others = sorted((k for k in kids if not z3.is_bv_value(k)), key=lambda k: k.get_id())
            if len(others) >= 2:
                f = fn("mul", e.size())
                out = others[0]
                for k in others[1:]:
                    out = f(out, k)
                for c in consts:
                    out = c * out
            else:
                out = e.decl()(*kids)
        elif kind in _ABSTRACT_OPS:
            out = fn(_ABSTRACT_OPS[kind], e.size())(*kids)
        else:
            out = e.decl()(*kids) if kids else e
        memo[e.get_id()] = out
        return out

    out = [go(z3.simplify(e)) for e in exprs]
    return bool(funcs), out


def _clobbered(m: z3.ModelRef, cand: list[Route]) -> str:
    for p in cand:
        if not z3.is_true(m.eval(p.cond, model_completion=True)):
            continue
        st = p.state
        for r in CALLEE_SAVED:
            k = int(r[1:])
            if not z3.is_true(m.eval(st.x[k] == INIT["x"][k], model_completion=True)):
                return r
        if not z3.is_true(m.eval(st.sp == INIT["sp"], model_completion=True)):
            return "sp"
        for k in range(8, 16):
            if not z3.is_true(m.eval(z3.Extract(63, 0, st.v[k]) == z3.Extract(63, 0, INIT["v"][k]),
                                     model_completion=True)):
                return f"d{k}"
        return "the return address (x30)"
    return "a callee-saved register"


def evaluate(spec: FunctionSpec, asm: str, args: dict[str, int], timeout: float = 30.0) -> int:
    """Run the lifted model on concrete inputs (used to test the lifter against the real CPU)."""
    inputs = Inputs.make(spec)
    paths = execute(asm, spec.name, inputs, True, time.monotonic() + timeout, concrete=args)
    out = z3.simplify(_merge(paths, _ret_value(spec)))
    if not z3.is_bv_value(out):
        raise Unsupported(f"result is not concrete: {out}")
    return _as_int(out.as_long(), spec.returns)


# ----------------------------------------------------------------------------- isolation

def reference_asm(spec: FunctionSpec, clang: str = "clang") -> Path:
    """clang -O0 assembly of the original C, cached by a hash of the source."""
    from armtune.build import BUILD_DIR, compile_to_asm

    src = spec.c_source()
    digest = hashlib.sha256(src.read_bytes()).hexdigest()[:12]
    out = BUILD_DIR / "smt" / f"{spec.name}.{digest}.O0.s"
    if not out.exists():
        compile_to_asm(src, "O0", out, clang)
    return out


def smt_check(spec: FunctionSpec, candidate: Path | str, timeout: float = 60.0, clang: str = "clang",
              reference: Path | None = None) -> SmtResult:
    """`prove` in a child process, killed if it runs past the timeout."""
    ref = reference or reference_asm(spec, clang)
    cand_text = candidate.read_text() if isinstance(candidate, Path) else candidate
    payload = json.dumps({"spec": spec.model_dump(mode="json"), "reference": ref.read_text(),
                          "candidate": cand_text, "timeout": timeout})
    t0 = time.monotonic()
    try:
        p = subprocess.run([sys.executable, "-m", "armtune.verify.smt"], input=payload, capture_output=True,
                           text=True, timeout=timeout + 15)
    except subprocess.TimeoutExpired:
        return SmtResult("unknown", f"SMT check timed out after {timeout:.0f}s", seconds=time.monotonic() - t0)
    if p.returncode != 0:
        tail = (p.stderr or "").strip().splitlines()[-1:] or ["no output"]
        return SmtResult("unknown", f"SMT worker failed: {tail[0]}", seconds=time.monotonic() - t0)
    return SmtResult(**json.loads(p.stdout))


def _worker() -> None:
    req = json.loads(sys.stdin.read())
    spec = FunctionSpec.model_validate(req["spec"])
    r = prove(spec, req["reference"], req["candidate"], req["timeout"])
    print(json.dumps(asdict(r)))


if __name__ == "__main__":
    _worker()
