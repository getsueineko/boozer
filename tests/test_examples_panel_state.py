import asyncio
import threading

from textual.widgets import ListView, Static

from boozer import app as app_module
from boozer import brew
from boozer.app import Boozer
from boozer.examples import Example
from boozer.models import Formula


async def _wait_for(pilot, predicate, attempts=300):
    for _ in range(attempts):
        if predicate():
            return True
        await pilot.pause(0.01)
    return predicate()


def _panel_text(app):
    content = app.query_one("#examples-content", Static).content
    return content.plain if hasattr(content, "plain") else str(content)


def test_returning_to_inflight_formula_shows_loading(monkeypatch):
    formulae = [Formula(name="a", desc="a"), Formula(name="b", desc="b")]
    monkeypatch.setattr(brew, "get_leaves", lambda: ["a", "b"])
    monkeypatch.setattr(brew, "get_info", lambda names: list(formulae))
    monkeypatch.setattr(brew, "get_total_installed_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_homebrew_cache_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_installed_size", lambda name: "1 MB")
    monkeypatch.setattr(brew, "get_help_text", lambda name: None)

    b_started = threading.Event()
    release_b = threading.Event()
    calls = []

    def fake_get_examples(formula):
        calls.append(formula.name)
        if formula.name == "b":
            b_started.set()
            release_b.wait(5)
            return [Example("B", "cmd b")]
        return [Example("A", "cmd a")]

    monkeypatch.setattr(app_module, "get_examples", fake_get_examples)

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            list_view = app.query_one("#list", ListView)
            assert await _wait_for(pilot, lambda: len(list_view.children) == 2)
            assert await _wait_for(pilot, lambda: app._current_formula is not None)

            app.action_toggle_examples()
            assert await _wait_for(pilot, lambda: "cmd a" in _panel_text(app))

            list_view.index = 1
            assert await _wait_for(pilot, b_started.is_set)

            list_view.index = 0
            assert await _wait_for(pilot, lambda: "cmd a" in _panel_text(app))

            list_view.index = 1
            try:
                assert await _wait_for(
                    pilot, lambda: "Looking that up" in _panel_text(app)
                )
                assert "cmd a" not in _panel_text(app)
                assert calls.count("b") == 1
            finally:
                release_b.set()

            assert await _wait_for(pilot, lambda: "cmd b" in _panel_text(app))
            assert calls.count("b") == 1

    asyncio.run(run())
