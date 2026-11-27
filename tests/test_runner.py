import pytest

from armtune.build import build_dylib
from armtune.runner import load_function
from armtune.spec import load_all_specs, load_spec


@pytest.fixture(autouse=True)
def _isolated_build_dir(tmp_path, monkeypatch):
    monkeypatch.setattr("armtune.build.BUILD_DIR", tmp_path / "build")


def test_calls_scalar_function():
    spec = load_spec("gcd")
    fn = load_function(build_dylib(spec.c_source()), spec)
    assert fn(a=12, b=18) == 6


def test_calls_array_function_including_empty():
    spec = load_spec("max_array")
    fn = load_function(build_dylib(spec.c_source()), spec)
    assert fn(a=[3, -1, 7, 2]) == 7
    assert fn(a=[]) == -(2**31)


def test_unsigned_and_64bit_returns_round_trip():
    spec = load_spec("reverse_bits")
    assert load_function(build_dylib(spec.c_source()), spec)(x=1) == 2**31
    spec = load_spec("sum_array")
    assert load_function(build_dylib(spec.c_source()), spec)(a=[2**31 - 1] * 4) == 4 * (2**31 - 1)


@pytest.mark.parametrize("spec", load_all_specs(), ids=lambda s: s.name)
def test_c_source_matches_spec_tests(spec):
    fn = load_function(build_dylib(spec.c_source()), spec)
    for t in spec.tests:
        assert fn(**t.args) == t.expected, t.args
