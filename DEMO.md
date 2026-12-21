# Demo video script (2 minutes)

One take per shot, screen recording at 1080p. Spoken lines are written to be said at a normal
pace; times are targets. Before recording: plug in the Mac (timings are steadier), run
`make setup` once, and open a terminal with a large font in the project folder.

---

### Shot 1: the claim (0:00–0:15)

**Screen:** `benchmarks/functions/popcount.c` in the editor, then the README's "Results so far".

> "This is popcount: count the set bits in a 32-bit number. clang -O3 turns it into a loop.
> ArmTune asks an LLM to write faster ARM64 assembly, and doesn't believe a word of it until
> it's proved correct."

### Shot 2: the agent at work (0:15–0:45)

**Screen:** `results/examples/1_popcount.md`, with clang's -O3 loop and the agent's version side by
side. Then the terminal:

```bash
.venv/bin/armtune run popcount
```

> "The model gets the C, clang's assembly and the calling convention. Each answer is
> assembled, tested, fuzzed on ten thousand inputs, proved with Z3, then timed against clang."

Wait for round 1 to finish; it should be proved, at about 9.6x vs clang -O3.
Zoom on the best assembly: `fmov`, `cnt`, `uaddlv`, `fmov`, `ret`.

> "Round one: five instructions. It swapped clang's loop for the hardware's byte-count
> instruction. Nine and a half times faster, and proved equal for all four billion inputs."

*No API key at recording time? Verify and time the saved result of run 5 instead:*

```bash
.venv/bin/armtune bench popcount --candidate results/best/popcount.gemini-3.8-flash.run5.s
```

### Shot 3: why tests aren't enough (0:45–1:20)

**Screen:** `tests/fixtures/popcount_rare_bug.s` in the editor. Point at the `0xdeadbeef` compare,
then run in the terminal:

```bash
.venv/bin/armtune verify popcount tests/fixtures/popcount_rare_bug.s
```

> "Here's a version with a planted bug: it's wrong for exactly one input in four billion.
> The fixed tests pass. Ten thousand random inputs pass."

Result: *SMT FAILED (verdict: failed)*, *popcount(x=3735928559): expected 24, got 0 (input found by Z3)*.

> "Z3 finds the input anyway, and we re-run it on the CPU to confirm before calling it wrong."

Then the second bug:

```bash
.venv/bin/armtune verify popcount tests/fixtures/popcount_abi_bug.s
```

> "This one reads x0 instead of w0. Every test passes, because the harness happens to pass
> zeros in the top half of the register. Apple's ABI says those bits are undefined, so the
> proof gives them any value, and it fails."

### Shot 4: proving the compiler's own work (1:20–1:40)

**Screen:** terminal.

```bash
.venv/bin/armtune prove popcount triangle_type poly_eval mod_floor
```

> "To trust the prover, we point it at clang's own output. It proves -O2 and -O3 equal to
> the C for 26 of the 40 functions, and everything it can't prove is marked unknown, never
> proved."

### Shot 5: results and what's next (1:40–2:00)

**Screen:** `results/report/report.md` rendered (or the portal), then `REPORT.md` section 6.

> "Everything is logged to SQLite, and one command rebuilds every chart. The full experiment
> sweep, feedback against single-shot and model against model, is the next step, and the
> limitations we'd fix first are arrays and signed division in the prover. ArmTune: faster
> assembly you can actually trust."

---

**Checklist before you record**

- `make smoke` prints *PASSED (verdict: proved)*.
- The `armtune verify` and `armtune bench` commands above give the results shown.
- `results/report/` exists (`make report`).
- Notifications off; the terminal has no API keys on screen (never `cat .env`).
