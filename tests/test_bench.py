from pathlib import Path

import pytest

from armtune.bench import baseline_dylib, compare_to_baseline, driver_source, time_dylibs
from armtune.build import build_dylib
from armtune.spec import load_config, load_spec
from armtune.verify.fuzz import generate_inputs

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def cfg():
    return load_config().model_copy(update={"timing_max_seconds": 0.3})


def test_driver_source_handles_arrays_and_extremes():
    spec = load_spec("count_equal")
    src = driver_source(spec, [{"a": [], "x": -(2**31)}, {"a": [1, 2], "x": 2**31 - 1}])
    assert "len_a[NIN] = {0, 2}" in src
    assert "(-2147483647LL - 1)" in src


def test_timings_are_positive_and_ordered_like_inputs(cfg):
    spec = load_spec("collatz_steps")
    t = time_dylibs(spec, [baseline_dylib(spec, "O0", cfg), baseline_dylib(spec, "O3", cfg)], cfg)
    assert all(x.median_ns > 0 and x.samples >= 15 for x in t)
    assert t[0].median_ns > t[1].median_ns  # -O0 is slower


def test_same_code_measures_the_same(cfg):
    spec = load_spec("char_class")
    lib = baseline_dylib(spec, "O3", cfg)
    a, b = time_dylibs(spec, [lib, lib], cfg)
    assert abs(a.median_ns / b.median_ns - 1) < 0.05


def test_known_faster_candidate_measures_faster(cfg):
    spec = load_spec("popcount")
    c = compare_to_baseline(spec, build_dylib(FIXTURES / "popcount_correct.s"), cfg)
    assert c.speedup > 2


def test_timing_inputs_match_config(cfg):
    spec = load_spec("sign")
    assert len(generate_inputs(spec, cfg.timing_inputs)) == 1024


def test_latency_driver_chains_the_first_scalar_argument():
    spec = load_spec("count_equal")  # (a, n, x): the array and its length are left alone
    src = driver_source(spec, [{"a": [1], "x": 5}], latency=True)
    assert "(int32_t)(in_x[i] ^ (acc & chain_mask))" in src
    assert "data_a + off_a[i]" in src and "uint64_t chain_mask;" in src
    assert "chain_mask)" not in driver_source(spec, [{"a": [1], "x": 5}])


def test_latency_needs_a_scalar_argument():
    with pytest.raises(ValueError, match="scalar argument"):
        driver_source(load_spec("sum_array"), [{"a": [1], "n": 1}], latency=True)


def test_latency_mode_times_chained_calls(cfg):
    spec = load_spec("popcount")
    lib = build_dylib(FIXTURES / "popcount_correct.s")
    chained = compare_to_baseline(spec, lib, cfg, latency=True)
    free = compare_to_baseline(spec, lib, cfg)
    assert chained.speedup > 1.2
    # Waiting for each result costs more than overlapping independent calls.
    assert chained.candidate.median_ns > free.candidate.median_ns
