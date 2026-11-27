import pytest

from armtune.build import BuildError, build_dylib, check_host, compile_to_asm


def test_host_is_macos_arm64():
    check_host()


def test_compile_to_asm_emits_arm64(tmp_path):
    c = tmp_path / "add.c"
    c.write_text("int add(int a, int b) { return a + b; }\n")
    s = compile_to_asm(c, "O3", tmp_path / "add.s")
    text = s.read_text()
    assert "_add:" in text
    assert "w0" in text  # ARM64 32-bit register


def test_build_dylib_from_asm_is_content_addressed(tmp_path, monkeypatch):
    monkeypatch.setattr("armtune.build.BUILD_DIR", tmp_path / "build")
    s = tmp_path / "one.s"
    s.write_text(".globl _one\n.p2align 2\n_one:\n  mov w0, #1\n  ret\n")
    first = build_dylib(s)
    assert first.exists() and first.parent == tmp_path / "build"
    assert build_dylib(s) == first
    s.write_text(".globl _one\n.p2align 2\n_one:\n  mov w0, #2\n  ret\n")
    assert build_dylib(s) != first


def test_assembler_error_carries_message(tmp_path):
    s = tmp_path / "bad.s"
    s.write_text(".globl _bad\n_bad:\n  not_an_instruction x0\n")
    with pytest.raises(BuildError) as e:
        build_dylib(s, out=tmp_path / "bad.dylib")
    assert "not_an_instruction" in e.value.stderr
