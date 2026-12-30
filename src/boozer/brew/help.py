"""Runs `<binary> --help` for whatever formula is selected, using the
installed keg under `$(brew --prefix)/opt/<name>` rather than resolving
an arbitrary executable from PATH. This is the universal fallback for
the "How is this best served?" panel: unlike curated examples or an LLM
call, a well-behaved CLI tool's output describes whatever's *actually
installed*, not a guess.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from . import mock
from .cli import run

HELP_FLAG = "--help"
TIMEOUT_SECONDS = 5


def _find_help_binary(name: str, prefix: str) -> str | None:
    """Pick the executable to ask for help from: a file named after the
    formula if present, otherwise the only executable in bin/sbin.
    Ambiguous kegs are skipped rather than guessing."""
    opt = Path(prefix) / "opt" / name
    executables: list[Path] = []
    for subdir in ("bin", "sbin"):
        directory = opt / subdir
        if not directory.is_dir():
            continue
        for entry in sorted(directory.iterdir()):
            if entry.is_file() and os.access(entry, os.X_OK):
                executables.append(entry)
    for entry in executables:
        if entry.name == name:
            return str(entry)
    if len(executables) == 1:
        return str(executables[0])
    return None


def get_help_text(name: str) -> str | None:
    if mock.is_mock():
        return mock.HELP_TEXT.get(name)

    try:
        prefix = run(["brew", "--prefix"]).strip()
    except RuntimeError:
        return None
    if not prefix:
        return None

    binary = _find_help_binary(name, prefix)
    if binary is None:
        return None

    try:
        result = subprocess.run(
            [binary, HELP_FLAG],
            capture_output=True,
            text=True,
            errors="replace",
            stdin=subprocess.DEVNULL,
            timeout=TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    # Plenty of CLI tools print --help to stderr, not stdout, and a
    # nonzero exit code for --help is common enough (some tools treat
    # "no subcommand given" as an error) that it's not a reliable signal
    # either way — the only thing that matters here is whether we got
    # *some* text back.
    output = f"{result.stdout or ''}{result.stderr or ''}".strip()
    return output or None
