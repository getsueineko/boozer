import asyncio

from textual.widgets import ListView, Static

from boozer import app as app_module
from boozer import brew
from boozer.app import Boozer, ExamplesResult
from boozer.examples import Example
from boozer.models import Formula

FORMULAE = [Formula(name=n, desc=n) for n in ("a", "b", "c")]


async def _wait_for(pilot, predicate, attempts=400):
    for _ in range(attempts):
        if predicate():
            return True
        await pilot.pause(0.01)
    return predicate()


def _panel_text(app):
    content = app.query_one("#examples-content", Static).content
    return content.plain if hasattr(content, "plain") else str(content)


def _setup(monkeypatch, size_calls, example_calls, examples_fn=None):
    monkeypatch.setattr(brew, "get_leaves", lambda: [f.name for f in FORMULAE])
    monkeypatch.setattr(brew, "get_info", lambda names: list(FORMULAE))
    monkeypatch.setattr(brew, "get_total_installed_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_homebrew_cache_size", lambda: "1 MB")
    monkeypatch.setattr(
        brew, "get_installed_size", lambda name: size_calls.append(name) or "1 MB"
    )
    monkeypatch.setattr(brew, "get_help_text", lambda name: None)

    def default_examples(formula):
        example_calls.append(formula.name)
        return [Example(formula.name.upper(), f"cmd {formula.name}")]

    monkeypatch.setattr(app_module, "get_examples", examples_fn or default_examples)


def test_rapid_scroll_debounces_examples_and_size(monkeypatch):
    size_calls = []
    example_calls = []
    _setup(monkeypatch, size_calls, example_calls)

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            list_view = app.query_one("#list", ListView)
            assert await _wait_for(pilot, lambda: len(list_view.children) == 3)
            assert await _wait_for(pilot, lambda: "a" in app.size_cache)

            app.action_toggle_examples()
            assert await _wait_for(pilot, lambda: "cmd a" in _panel_text(app))
            size_calls.clear()
            example_calls.clear()

            list_view.index = 1
            await pilot.pause(0.03)
            list_view.index = 2
            assert await _wait_for(
                pilot, lambda: "c" in example_calls and "c" in size_calls
            )
            await pilot.pause(0.05)
            assert example_calls == ["c"]
            assert size_calls == ["c"]

    asyncio.run(run())


def test_cached_size_still_schedules_examples(monkeypatch):
    size_calls = []
    example_calls = []
    _setup(monkeypatch, size_calls, example_calls)

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            list_view = app.query_one("#list", ListView)
            assert await _wait_for(pilot, lambda: len(list_view.children) == 3)
            assert await _wait_for(pilot, lambda: "a" in app.size_cache)
            app.size_cache["b"] = "1 MB"

            app.action_toggle_examples()
            assert await _wait_for(pilot, lambda: "cmd a" in _panel_text(app))
            size_calls.clear()
            example_calls.clear()

            list_view.index = 1
            assert await _wait_for(pilot, lambda: "b" in example_calls)
            assert example_calls == ["b"]
            assert size_calls == []

    asyncio.run(run())


def test_cached_examples_shown_immediately(monkeypatch):
    size_calls = []
    example_calls = []
    _setup(monkeypatch, size_calls, example_calls)

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            list_view = app.query_one("#list", ListView)
            assert await _wait_for(pilot, lambda: len(list_view.children) == 3)
            assert await _wait_for(pilot, lambda: "a" in app.size_cache)
            app.size_cache["b"] = "1 MB"
            app.examples_cache["b"] = ExamplesResult(
                examples=[Example("B", "cached b")], help_text=None
            )

            app.action_toggle_examples()
            assert await _wait_for(pilot, lambda: "cmd a" in _panel_text(app))
            example_calls.clear()

            list_view.index = 1
            assert await _wait_for(pilot, lambda: "cached b" in _panel_text(app))
            assert example_calls == []

    asyncio.run(run())


def test_fallback_cached_while_open_and_cleared_on_reopen(monkeypatch):
    size_calls = []
    b_calls = []

    def examples_fn(formula):
        if formula.name == "b":
            b_calls.append(formula.name)
            return None
        return [Example("A", "cmd a")]

    _setup(monkeypatch, size_calls, [], examples_fn=examples_fn)
    monkeypatch.setattr(brew, "get_help_text", lambda name: f"HELP {name}")

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            list_view = app.query_one("#list", ListView)
            assert await _wait_for(pilot, lambda: len(list_view.children) == 3)
            assert await _wait_for(pilot, lambda: "a" in app.size_cache)

            app.action_toggle_examples()
            assert await _wait_for(pilot, lambda: "cmd a" in _panel_text(app))

            list_view.index = 1
            assert await _wait_for(pilot, lambda: "HELP b" in _panel_text(app))
            assert b_calls == ["b"]

            list_view.index = 0
            assert await _wait_for(pilot, lambda: "cmd a" in _panel_text(app))
            list_view.index = 1
            assert await _wait_for(pilot, lambda: "HELP b" in _panel_text(app))
            assert b_calls == ["b"]

            app.action_toggle_examples()
            app.action_toggle_examples()
            assert await _wait_for(pilot, lambda: len(b_calls) == 2)
            assert await _wait_for(pilot, lambda: "HELP b" in _panel_text(app))

            app.action_toggle_examples()
            app.action_toggle_examples()
            assert await _wait_for(pilot, lambda: len(b_calls) == 3)

    asyncio.run(run())


def test_successful_examples_survive_reopen(monkeypatch):
    size_calls = []
    example_calls = []
    _setup(monkeypatch, size_calls, example_calls)

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            list_view = app.query_one("#list", ListView)
            assert await _wait_for(pilot, lambda: len(list_view.children) == 3)
            assert await _wait_for(pilot, lambda: "a" in app.size_cache)

            app.action_toggle_examples()
            assert await _wait_for(pilot, lambda: "cmd a" in _panel_text(app))
            assert example_calls == ["a"]

            app.action_toggle_examples()
            app.action_toggle_examples()
            assert await _wait_for(pilot, lambda: "cmd a" in _panel_text(app))
            await pilot.pause(0.25)
            assert example_calls == ["a"]

    asyncio.run(run())
