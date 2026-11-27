import pytest

from armtune.llm import DEFAULT_PRICES, SYSTEM_PROMPT, _cost, extract_asm, initial_prompt, parse_model
from armtune.spec import load_config, load_spec


def test_parse_model():
    assert parse_model("claude-opus-5-5") == ("anthropic", "claude-opus-5-5")
    assert parse_model("openai:some-model") == ("openai", "some-model")
    assert parse_model("gpt-x") == ("openai", "gpt-x")
    assert parse_model("gemini-x-pro") == ("gemini", "gemini-x-pro")
    assert parse_model("gemini:some-model") == ("gemini", "some-model")
    with pytest.raises(ValueError):
        parse_model("mystery-model")


def test_extract_asm_prefers_last_fenced_block():
    text = "Idea:\n```asm\nold\n```\nBetter:\n```asm\n.globl _f\n_f:\n  ret\n```\n"
    assert extract_asm(text) == ".globl _f\n_f:\n  ret\n"
    assert extract_asm("```\n.globl _f\n```") == ".globl _f\n"
    assert extract_asm(".globl _f\n_f:\n ret") == ".globl _f\n_f:\n ret\n"
    assert extract_asm("I cannot do that.") is None


def test_initial_prompt_has_source_baseline_and_ranges():
    spec = load_spec("collatz_steps")
    p = initial_prompt(spec, "\t.globl\t_collatz_steps ; comment\n\t.cfi_startproc\n_collatz_steps:\n\tret\n")
    assert "uint64_t x = n;" in p          # C source
    assert "_collatz_steps:" in p          # baseline
    assert ".cfi_startproc" not in p and "comment" not in p
    assert "n: [1, 1000000]" in p          # input constraint
    assert "int32_t collatz_steps(uint32_t n)" in p


def test_array_prompt_describes_length_arg():
    p = initial_prompt(load_spec("count_equal"), "")
    assert "n: length of a" in p and "0-256 elements" in p


def test_system_prompt_covers_abi_essentials():
    for needle in ("x18", "leading underscore", "upper 32 bits", "```asm"):
        assert needle in SYSTEM_PROMPT


def test_cost():
    cfg = load_config()
    pin, pout = DEFAULT_PRICES["claude-opus-5-5"]
    assert _cost("claude-opus-5-5", cfg, 1_000_000, 1_000_000) == pytest.approx(pin + pout)
    assert _cost("unknown-model", cfg, 10, 10) is None
    cfg2 = cfg.model_copy(update={"prices": {"gpt-x": (1.0, 2.0)}})
    assert _cost("gpt-x", cfg2, 1_000_000, 500_000) == pytest.approx(2.0)
