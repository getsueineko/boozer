import asyncio
import threading

from textual.widgets import ListView

from boozer import brew
from boozer.app import Boozer
from boozer.brew import queries
from boozer.models import Formula

FORMULAE = [Formula(name=n, desc=n) for n in ("alpha", "beta", "gamma")]


def _setup(monkeypatch, size_fn):
    monkeypatch.setattr(brew, "get_leaves", lambda: [f.name for f in FORMULAE])
    monkeypatch.setattr(brew, "get_info", lambda names: list(FORMULAE))
    monkeypatch.setattr(brew, "get_total_installed_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_homebrew_cache_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_installed_size", size_fn)
    monkeypatch.setattr(brew, "get_help_text", lambda name: None)


async def _wait_for(pilot, predicate, attempts=500):
    for _ in range(attempts):
        if predicate():
            return True
        await pilot.pause(0.01)
    return predicate()


def test_single_selection_fetches_size_once(monkeypatch):
    calls = []
    _setup(monkeypatch, lambda name: calls.append(name) or "1 MB")

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            list_view = app.query_one("#list", ListView)
            assert await _wait_for(pilot, lambda: len(list_view.children) == 3)
            await pilot.pause(0.4)
            assert calls == ["alpha"]

    asyncio.run(run())


def test_debounce_coalesces_fast_selection(monkeypatch):
    calls = []
    _setup(monkeypatch, lambda name: calls.append(name) or "1 MB")

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            list_view = app.query_one("#list", ListView)
            assert await _wait_for(pilot, lambda: len(list_view.children) == 3)
            assert await _wait_for(pilot, lambda: "alpha" in app.size_cache)
            calls.clear()

            list_view.index = 1
            await pilot.pause(0.05)
            list_view.index = 2
            await pilot.pause(0.4)
            assert calls == ["gamma"]

    asyncio.run(run())


def test_inflight_size_request_not_duplicated(monkeypatch):
    calls = []
    started = threading.Event()
    release = threading.Event()

    def size_fn(name):
        calls.append(name)
        if name == "alpha":
            started.set()
            release.wait(3)
        return "1 MB"

    _setup(monkeypatch, size_fn)

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            list_view = app.query_one("#list", ListView)
            assert await _wait_for(pilot, lambda: len(list_view.children) == 3)
            assert await _wait_for(pilot, started.is_set)
            list_view.index = 1
            await pilot.pause(0.05)
            list_view.index = 0
            await pilot.pause(0.35)
            assert calls == ["alpha"]
            release.set()
            assert await _wait_for(pilot, lambda: "alpha" in app.size_cache)

    asyncio.run(run())


def test_cellar_path_is_cached(monkeypatch):
    queries._cellar_path.cache_clear()
    monkeypatch.setattr(queries.mock, "is_mock", lambda: False)
    run_calls = []

    def fake_run(cmd):
        run_calls.append(cmd)
        return "/opt/homebrew/Cellar\n"

    monkeypatch.setattr(queries, "run", fake_run)
    monkeypatch.setattr(queries, "du_kb", lambda path: 1024)
    try:
        assert queries.get_installed_size("a") == "1.0 MB"
        assert queries.get_installed_size("b") == "1.0 MB"
        assert queries.get_total_installed_size() == "1.0 MB"
        assert run_calls == [["brew", "--cellar"]]
    finally:
        queries._cellar_path.cache_clear()
