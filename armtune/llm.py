"""Model adapter (Anthropic, OpenAI, Gemini, scripted fake) and prompt templates.

Every provider exposes the same shape: `new_chat(system)` returns a chat that keeps
its own provider-native history, and `chat.send(text)` returns an `LLMReply` with the
text, token counts and cost. Model names may carry a provider prefix
("openai:gpt-...", "anthropic:claude-...", "gemini:gemini-..."); bare "claude-*" names
go to Anthropic, "gemini-*" names to Gemini and "gpt-*" / "o<digit>*" names to OpenAI.
"""

from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from armtune import REPO_ROOT
from armtune.spec import Config, FunctionSpec

# USD per million tokens (input, output). Override or extend via `prices` in the config.
DEFAULT_PRICES: dict[str, tuple[float, float]] = {
    "claude-fable-5-1": (10.00, 50.00),
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}
CACHE_READ_FACTOR = 0.1  # cached input tokens bill at ~0.1x
CACHE_WRITE_FACTOR = 1.25


@dataclass
class LLMReply:
    text: str
    model: str  # the model that actually answered (differs if a fallback ran)
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    cost_usd: float | None = None
    stop_reason: str | None = None
    fallback_used: bool = False
    seconds: float = 0.0


class Chat(Protocol):
    def send(self, text: str) -> LLMReply: ...


class LLM(Protocol):
    model: str

    def new_chat(self, system: str) -> Chat: ...


def _cost(model: str, cfg: Config, inp: int, out: int, cache_read: int = 0, cache_write: int = 0) -> float | None:
    prices = {**DEFAULT_PRICES, **{k: tuple(v) for k, v in cfg.prices.items()}}
    if model not in prices:
        return None
    pin, pout = prices[model]
    billed_in = inp + cache_read * CACHE_READ_FACTOR + cache_write * CACHE_WRITE_FACTOR
    return (billed_in * pin + out * pout) / 1e6


def load_env() -> None:
    """Read API keys from the repo's .env (never committed) without overriding the shell."""
    from dotenv import load_dotenv

    load_dotenv(REPO_ROOT / ".env", override=False)


# --- Anthropic ---------------------------------------------------------------

class AnthropicChat:
    FALLBACK_BETA = "server-side-fallback-2026-07-01"

    def __init__(self, llm: AnthropicLLM, system: str):
        self.llm = llm
        self.system = system
        self.messages: list[dict] = []

    def send(self, text: str) -> LLMReply:
        cfg = self.llm.cfg
        self.messages.append({"role": "user", "content": text})
        kwargs = dict(
            model=self.llm.model,
            max_tokens=cfg.max_tokens,
            system=self.system,
            messages=self.messages,
            output_config={"effort": cfg.effort},
            cache_control={"type": "ephemeral"},
        )
        t0 = time.monotonic()
        if cfg.fallbacks:
            # On a safety refusal the API re-runs the request on a fallback model;
            # `served_model` / `fallback_used` record when that happens.
            stream = self.llm.client.beta.messages.stream(
                **kwargs, betas=[self.FALLBACK_BETA], fallbacks="default")
        else:
            stream = self.llm.client.messages.stream(**kwargs)
        with stream as s:
            resp = s.get_final_message()
        seconds = time.monotonic() - t0
        # Append the full content (thinking blocks included) so history stays append-only.
        self.messages.append({"role": "assistant", "content": resp.content})

        u = resp.usage
        cache_read = getattr(u, "cache_read_input_tokens", 0) or 0
        cache_write = getattr(u, "cache_creation_input_tokens", 0) or 0
        fallback = any(b.type == "fallback" for b in resp.content) or any(
            getattr(it, "type", "") == "fallback_message" for it in (getattr(u, "iterations", None) or []))
        text_out = "".join(b.text for b in resp.content if b.type == "text")
        return LLMReply(
            text=text_out, model=resp.model, input_tokens=u.input_tokens, output_tokens=u.output_tokens,
            cache_read_tokens=cache_read, cache_write_tokens=cache_write,
            cost_usd=_cost(resp.model, cfg, u.input_tokens, u.output_tokens, cache_read, cache_write),
            stop_reason=resp.stop_reason, fallback_used=fallback, seconds=seconds)


class AnthropicLLM:
    def __init__(self, model: str, cfg: Config):
        import anthropic

        self.model = model
        self.cfg = cfg
        self.client = anthropic.Anthropic()

    def new_chat(self, system: str) -> AnthropicChat:
        return AnthropicChat(self, system)


# --- OpenAI ------------------------------------------------------------------

class OpenAIChat:
    def __init__(self, llm: OpenAILLM, system: str):
        self.llm = llm
        self.messages: list[dict] = [{"role": "system", "content": system}]

    def send(self, text: str) -> LLMReply:
        self.messages.append({"role": "user", "content": text})
        t0 = time.monotonic()
        resp = self.llm.client.chat.completions.create(
            model=self.llm.model, messages=self.messages, max_completion_tokens=self.llm.cfg.max_tokens)
        seconds = time.monotonic() - t0
        choice = resp.choices[0]
        text_out = choice.message.content or ""
        self.messages.append({"role": "assistant", "content": text_out})
        u = resp.usage
        inp, out = (u.prompt_tokens, u.completion_tokens) if u else (0, 0)
        return LLMReply(text=text_out, model=resp.model, input_tokens=inp, output_tokens=out,
                        cost_usd=_cost(self.llm.model, self.llm.cfg, inp, out),
                        stop_reason=choice.finish_reason, seconds=seconds)


class OpenAILLM:
    def __init__(self, model: str, cfg: Config):
        import openai

        self.model = model
        self.cfg = cfg
        self.client = openai.OpenAI()

    def new_chat(self, system: str) -> OpenAIChat:
        return OpenAIChat(self, system)


# --- Gemini ------------------------------------------------------------------

class GeminiChat:
    def __init__(self, llm: GeminiLLM, system: str):
        from google.genai import types

        self.llm = llm
        self.chat = llm.client.chats.create(
            model=llm.model,
            config=types.GenerateContentConfig(system_instruction=system, max_output_tokens=llm.cfg.max_tokens))

    def send(self, text: str) -> LLMReply:
        t0 = time.monotonic()
        resp = self.chat.send_message(text)
        seconds = time.monotonic() - t0
        u = resp.usage_metadata
        cached = (u.cached_content_token_count or 0) if u else 0
        inp = ((u.prompt_token_count or 0) - cached) if u else 0
        # Thinking tokens are billed as output.
        out = ((u.candidates_token_count or 0) + (u.thoughts_token_count or 0)) if u else 0
        finish = resp.candidates[0].finish_reason if resp.candidates else None
        return LLMReply(text=resp.text or "", model=resp.model_version or self.llm.model, input_tokens=inp,
                        output_tokens=out, cache_read_tokens=cached,
                        cost_usd=_cost(self.llm.model, self.llm.cfg, inp, out, cached),
                        stop_reason=str(finish.name if hasattr(finish, "name") else finish) if finish else None,
                        seconds=seconds)


class GeminiLLM:
    def __init__(self, model: str, cfg: Config):
        from google import genai
        from google.genai import types

        self.model = model
        self.cfg = cfg
        # Retry rate limits and overload (429/5xx) with backoff, as the Anthropic SDK does.
        retry = types.HttpRetryOptions(attempts=6, initial_delay=2.0, max_delay=60.0,
                                       http_status_codes=[408, 429, 500, 502, 503, 504])
        self.client = genai.Client(api_key=gemini_key(), http_options=types.HttpOptions(retry_options=retry))

    def new_chat(self, system: str) -> GeminiChat:
        return GeminiChat(self, system)


def gemini_key() -> str | None:
    return os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")


# --- Fake (tests) ------------------------------------------------------------

@dataclass
class FakeLLM:
    """Replays scripted replies in order; records what it was sent."""

    replies: list[str]
    model: str = "fake"
    sent: list[str] = field(default_factory=list)

    def new_chat(self, system: str) -> FakeLLM:
        self.system = system
        return self

    def send(self, text: str) -> LLMReply:
        self.sent.append(text)
        reply = self.replies[len(self.sent) - 1] if len(self.sent) <= len(self.replies) else ""
        return LLMReply(text=reply, model=self.model, input_tokens=len(text) // 4,
                        output_tokens=len(reply) // 4, cost_usd=0.0, stop_reason="end_turn")


def parse_model(model: str) -> tuple[str, str]:
    """(provider, model name) from "provider:name" or a bare, recognisable name."""
    provider, _, name = model.partition(":") if ":" in model else ("", "", model)
    if not provider:
        if name.startswith("claude"):
            provider = "anthropic"
        elif name.startswith("gemini"):
            provider = "gemini"
        elif name.startswith("gpt") or re.match(r"o\d", name):
            provider = "openai"
        else:
            raise ValueError(f"cannot infer provider for {model!r}; use 'anthropic:', 'gemini:' or 'openai:'")
    return provider, name


def get_llm(model: str, cfg: Config) -> LLM:
    provider, name = parse_model(model)
    load_env()
    if provider == "anthropic":
        has_profile = (Path.home() / ".config" / "anthropic").exists()
        if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN") or has_profile):
            raise RuntimeError("no Anthropic credentials: put ANTHROPIC_API_KEY=... in .env "
                               "(see .env.example) or export it in your shell")
        return AnthropicLLM(name, cfg)
    if provider == "gemini":
        if not gemini_key():
            raise RuntimeError("GEMINI_API_KEY is not set: put GEMINI_API_KEY=... in .env (see .env.example)")
        return GeminiLLM(name, cfg)
    if provider == "openai":
        if not os.environ.get("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is not set (put it in .env)")
        return OpenAILLM(name, cfg)
    raise ValueError(f"unknown provider {provider!r}")


# --- Prompts -----------------------------------------------------------------

SYSTEM_PROMPT = """\
You are an expert ARM64 assembly programmer optimizing small functions for Apple Silicon \
(macOS, arm64). You will be given a C function, its input constraints, and the assembly \
clang -O3 produces for it. Your job is to write a version that is faster than clang -O3 \
while returning exactly the same result for every allowed input.

Every candidate you write is assembled with Apple clang, tested against the original C on \
fixed tests and thousands of random and edge-case inputs, and timed against clang -O3. You \
will get the result back: an assembler error, a failing input with the expected and actual \
results, or how much faster or slower it ran.

Platform rules (Apple arm64 ABI):
- The symbol name has a leading underscore: for function `f`, emit `.globl _f`, \
`.p2align 2` and the label `_f:`, in section `.section __TEXT,__text,regular,pure_instructions`.
- Integer and pointer arguments arrive in x0-x7 (w0-w7 for 32-bit values), in order. The \
return value goes in x0 (w0 for 32-bit). For 32-bit arguments the upper 32 bits of the \
x register are unspecified: sign- or zero-extend before using a value as 64-bit.
- x9-x15 and v0-v7, v16-v31 are free to use. x19-x28, x29, x30 and the low 64 bits of \
v8-v15 must be preserved if you touch them. Never use x18 (reserved by the platform).
- Local labels must start with `L` (for example `Lloop`).
- The function must be self-contained: no calls to other functions, no system calls, no \
references to external symbols, no data outside the text section.
- `int32_t *` array arguments may point to zero elements when the length is 0; do not read \
past the end of an array.

Answer with exactly one ```asm code block containing the complete assembly file and nothing \
else outside it."""


SYSTEM_PROMPT_C = """\
You are an expert C programmer optimizing small functions for Apple Silicon (macOS, arm64). \
You will be given a C function, its input constraints, and the assembly clang -O3 produces \
for it. Your job is to rewrite the function in C so that, compiled with the same clang -O3, \
it runs faster while returning exactly the same result for every allowed input.

The biggest wins usually come from a better algorithm or a closed-form formula, not from \
micro-tuning: look for what the function computes and the cheapest way to compute it. \
Use the allowed input ranges. Read the clang -O3 output to see what the compiler already \
does well.

Every candidate you write is compiled with Apple clang -O3, then the resulting assembly is \
tested against the original C on fixed tests and thousands of random and edge-case inputs, \
and timed against clang -O3 on the original. You will get the result back: a compiler error, \
a failing input with the expected and actual results, or how much faster or slower it ran.

Rules:
- Define the function with exactly the given name and signature. Helper `static` functions \
and `static const` tables are fine.
- Include only <stdint.h>, <stddef.h>, <stdbool.h>, <limits.h> and <arm_neon.h> (NEON \
intrinsics are allowed). Clang `__builtin_*` functions are fine (`__builtin_clz`, \
`__builtin_ctz`, `__builtin_popcount`, `__builtin_sqrt`, ...), but no calls to library \
functions, no inline assembly, no `#pragma`.
- No undefined behaviour for any allowed input: no signed overflow, no shifts by the type \
width or more, `__builtin_clz`/`__builtin_ctz` never on 0, and no reads past the end of an \
array (an `int32_t *` argument may point to zero elements when the length is 0).

Answer with exactly one ```c code block containing the complete C file and nothing else \
outside it."""


def _ctype(t: str) -> str:
    return {"int32_array": "const int32_t *"}.get(t, f"{t}_t")


def initial_prompt(spec: FunctionSpec, baseline_asm: str, target: str = "asm") -> str:
    c_source = spec.c_source().read_text()
    lines = []
    for a in spec.args:
        if a.name in spec.length_args:
            lines.append(f"- {a.name}: length of {spec.length_args[a.name]}")
        elif a.type == "int32_array":
            lines.append(f"- {a.name}: {a.len_range[0]}-{a.len_range[1]} elements, each in "
                         f"[{a.elem_range[0]}, {a.elem_range[1]}]")
        elif a.range is not None:
            lines.append(f"- {a.name}: [{a.range[0]}, {a.range[1]}]")
        else:
            lines.append(f"- {a.name}: any {a.type} value")
    ask = ("Write a faster version. Return only the assembly." if target == "asm"
           else "Write a faster version in C. Return only the C file.")
    sig = f"{_ctype(spec.returns)} {spec.name}({', '.join(f'{_ctype(a.type)} {a.name}' for a in spec.args)})"
    return f"""\
Optimize `{spec.name}`: {spec.description}

Signature: `{sig}`

Allowed inputs (correctness is only checked inside these ranges):
{chr(10).join(lines)}

C source:
```c
{c_source.strip()}
```

clang -O3 output (the baseline to beat):
```asm
{_strip_asm_noise(baseline_asm)}
```

{ask}"""


def _strip_asm_noise(asm: str) -> str:
    """Drop comments and directives the model does not need (.cfi, .build_version...)."""
    keep = []
    for line in asm.splitlines():
        s = line.split(";", 1)[0].rstrip()
        if not s.strip() or s.strip().startswith((".cfi_", ".build_version", "Lfunc_end")):
            continue
        keep.append(s)
    return "\n".join(keep)


_FENCE = re.compile(r"```(?:asm|assembly|s|armasm|arm|aarch64)?[ \t]*\n(.*?)```", re.DOTALL | re.IGNORECASE)


_C_FENCE = re.compile(r"```(?:c|h)?[ \t]*\n(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_c(text: str) -> str | None:
    """The C from a reply: the last fenced block, else None."""
    blocks = _C_FENCE.findall(text)
    return blocks[-1].strip() + "\n" if blocks else None


def extract_asm(text: str) -> str | None:
    """The assembly from a reply: the last fenced block, else the raw text if it looks like asm."""
    blocks = _FENCE.findall(text)
    if blocks:
        return blocks[-1].strip() + "\n"
    if ".globl" in text or re.search(r"^_\w+:", text, re.M):
        return text.strip() + "\n"
    return None
