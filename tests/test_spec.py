import pytest
from pydantic import ValidationError

from armtune.spec import FunctionSpec, load_all_specs, load_config

CATEGORIES = {"arithmetic", "branches", "loops", "arrays", "bits"}


def test_all_specs_load_and_have_sources():
    specs = load_all_specs()
    assert 30 <= len(specs) <= 50
    for s in specs:
        assert s.c_source().exists(), s.name
        assert 5 <= len(s.tests) <= 10, s.name


def test_categories_are_balanced():
    counts = {c: 0 for c in CATEGORIES}
    for s in load_all_specs():
        counts[s.category] += 1
    assert len(set(counts.values())) == 1, counts


@pytest.mark.parametrize("spec", load_all_specs(), ids=lambda s: s.name)
def test_test_inputs_are_within_declared_ranges(spec):
    for t in spec.tests:
        for arg in spec.args:
            if arg.name not in t.args:
                continue
            value = t.args[arg.name]
            if arg.type == "int32_array":
                assert arg.len_range[0] <= len(value) <= arg.len_range[1], (spec.name, t.args)
                assert all(arg.elem_range[0] <= v <= arg.elem_range[1] for v in value), (spec.name, t.args)
            elif arg.range is not None:
                assert arg.range[0] <= value <= arg.range[1], (spec.name, arg.name, value)


def test_array_length_arg_is_mapped():
    spec = FunctionSpec.model_validate({
        "name": "f", "category": "arrays", "returns": "int32",
        "args": [
            {"name": "a", "type": "int32_array", "length_arg": "n",
             "elem_range": [0, 1], "len_range": [0, 4]},
            {"name": "n", "type": "int32"},
        ],
        "tests": [{"args": {"a": [1]}, "expected": 1}],
    })
    assert spec.length_args == {"n": "a"}


def test_test_case_must_name_every_arg():
    with pytest.raises(ValidationError):
        FunctionSpec.model_validate({
            "name": "f", "category": "bits", "returns": "int32",
            "args": [{"name": "x", "type": "uint32"}, {"name": "y", "type": "uint32"}],
            "tests": [{"args": {"x": 1}, "expected": 1}],
        })


def test_range_outside_type_rejected():
    with pytest.raises(ValidationError):
        FunctionSpec.model_validate({
            "name": "f", "category": "bits", "returns": "int32",
            "args": [{"name": "x", "type": "uint32", "range": [-1, 5]}],
            "tests": [],
        })


def test_default_config_loads():
    cfg = load_config()
    assert "O3" in cfg.opt_levels
    assert cfg.fuzz_count == 10000
