import pytest

from armtune.spec import INT_BOUNDS, load_all_specs, load_spec
from armtune.verify.fuzz import _bounds, edge_values, generate_inputs

IMIN, IMAX = -(2**31), 2**31 - 1


@pytest.mark.parametrize("spec", load_all_specs(), ids=lambda s: s.name)
def test_inputs_stay_inside_spec_ranges(spec):
    inputs = generate_inputs(spec, 2000, seed=1)
    assert len(inputs) == 2000
    given = [a for a in spec.args if a.name not in spec.length_args]
    for x in inputs:
        assert set(x) == {a.name for a in given}
        for a in given:
            lo, hi = _bounds(a)
            if a.type == "int32_array":
                assert a.len_range[0] <= len(x[a.name]) <= a.len_range[1]
                assert all(lo <= v <= hi for v in x[a.name])
            else:
                assert lo <= x[a.name] <= hi


def test_edge_values_come_first():
    seen = [x["x"] for x in generate_inputs(load_spec("sign"), 100)]
    for v in (0, -1, 1, IMIN, IMAX):
        assert v in seen[:25]


def test_unsigned_edges_and_empty_arrays():
    seen = {x["x"] for x in generate_inputs(load_spec("popcount"), 100)}
    assert {0, 1, 2**32 - 1, 2**31} <= seen
    arrays = [x["a"] for x in generate_inputs(load_spec("sum_array"), 100)]
    assert [] in arrays


def test_restricted_ranges_respected():
    assert min(x["n"] for x in generate_inputs(load_spec("collatz_steps"), 5000)) >= 1


def test_deterministic_per_seed():
    spec = load_spec("max_array")
    assert generate_inputs(spec, 500, seed=3) == generate_inputs(spec, 500, seed=3)
    assert generate_inputs(spec, 500, seed=3) != generate_inputs(spec, 500, seed=4)


def test_edge_values_within_bounds():
    lo, hi = INT_BOUNDS["uint32"]
    assert all(lo <= v <= hi for v in edge_values(lo, hi))
    assert sorted(edge_values(5, 9)) == [5, 6, 7, 8, 9]
    assert edge_values(-(2**31), 2**31 - 1)[:5] == [0, -(2**31), 2**31 - 1, -1, 1]


def test_extremes_in_every_multi_arg_edge_pool():
    seen = generate_inputs(load_spec("clamp"), 2000)[:500]
    assert any(x["x"] == IMIN and x["lo"] == IMAX for x in seen)
