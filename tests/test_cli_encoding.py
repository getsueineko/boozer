import subprocess
import sys
from types import SimpleNamespace

from boozer.brew import cli, help


def test_run_passes_errors_replace(monkeypatch):
    captured = {}

    def fake_run(cmd, **kwargs):
        captured.update(kwargs)
        return SimpleNamespace(stdout="ok", stderr="", returncode=0)

    monkeypatch.setattr(cli.subprocess, "run", fake_run)
    assert cli.run(["x"]) == "ok"
    assert captured["errors"] == "replace"


def test_run_does_not_crash_on_non_utf8_output():
    cmd = [sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'ok\\xff\\xfe')"]
    out = cli.run(cmd)
    assert out.startswith("ok")


def test_help_decodes_with_replacement(tmp_path, monkeypatch):
    monkeypatch.delenv("BREW_TUI_MOCK", raising=False)
    d = tmp_path / "opt" / "someformula" / "bin"
    d.mkdir(parents=True)
    (d / "someformula").write_text("#!/bin/sh\n")
    monkeypatch.setattr(help, "run", lambda cmd: str(tmp_path))
    captured = {}

    def fake_run(cmd, **kwargs):
        captured.update(kwargs)
        captured["cmd"] = cmd
        return SimpleNamespace(stdout="usage \ufffd", stderr="", returncode=0)

    monkeypatch.setattr(help.subprocess, "run", fake_run)
    assert help.get_help_text("someformula") == "usage \ufffd"
    assert captured["errors"] == "replace"
