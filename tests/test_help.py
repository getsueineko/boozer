import subprocess
from types import SimpleNamespace

from boozer.brew import help


def _make_binary(prefix, formula, subdir, filename):
    d = prefix / "opt" / formula / subdir
    d.mkdir(parents=True, exist_ok=True)
    p = d / filename
    p.write_text("#!/bin/sh\necho help\n")
    p.chmod(0o755)
    return p


def test_find_help_binary_prefers_formula_name(tmp_path):
    _make_binary(tmp_path, "foo", "bin", "other")
    foo = _make_binary(tmp_path, "foo", "bin", "foo")
    assert help._find_help_binary("foo", str(tmp_path)) == str(foo)


def test_find_help_binary_single_executable(tmp_path):
    only = _make_binary(tmp_path, "foo", "sbin", "bar")
    assert help._find_help_binary("foo", str(tmp_path)) == str(only)


def test_find_help_binary_ambiguous_returns_none(tmp_path):
    _make_binary(tmp_path, "foo", "bin", "bar")
    _make_binary(tmp_path, "foo", "sbin", "baz")
    assert help._find_help_binary("foo", str(tmp_path)) is None


def test_find_help_binary_missing_returns_none(tmp_path):
    assert help._find_help_binary("foo", str(tmp_path)) is None


def test_get_help_text_uses_prefix_binary_and_devnull(tmp_path, monkeypatch):
    foo = _make_binary(tmp_path, "foo", "bin", "foo")
    monkeypatch.delenv("BREW_TUI_MOCK", raising=False)
    monkeypatch.setattr(help, "run", lambda cmd: str(tmp_path))
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        return SimpleNamespace(stdout="", stderr="", returncode=0)

    monkeypatch.setattr(help.subprocess, "run", fake_run)
    assert help.get_help_text("foo") is None
    assert len(calls) == 1
    cmd, kwargs = calls[0]
    assert cmd == [str(foo), "--help"]
    assert kwargs["stdin"] is subprocess.DEVNULL


def test_get_help_text_no_binary_does_not_run(tmp_path, monkeypatch):
    monkeypatch.delenv("BREW_TUI_MOCK", raising=False)
    monkeypatch.setattr(help, "run", lambda cmd: str(tmp_path))
    calls = []
    monkeypatch.setattr(help.subprocess, "run", lambda *a, **k: calls.append((a, k)))
    assert help.get_help_text("foo") is None
    assert calls == []
