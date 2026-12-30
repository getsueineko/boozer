import asyncio

from textual.widgets import Static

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


def test_failed_examples_lookup_is_retried_on_reopen(monkeypatch):
    formula = Formula(name="demo", desc="demo")
    monkeypatch.setattr(brew, "get_leaves", lambda: ["demo"])
    monkeypatch.setattr(brew, "get_info", lambda names: [formula])
    monkeypatch.setattr(brew, "get_total_installed_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_homebrew_cache_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_installed_size", lambda name: "1 MB")
    monkeypatch.setattr(brew, "get_help_text", lambda name: "HELP TEXT")

    calls = []

    def fake_get_examples(f):
        calls.append(f.name)
        if len(calls) == 1:
            return None
        return [Example("Run it", "demo run")]

    monkeypatch.setattr(app_module, "get_examples", fake_get_examples)

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            for _ in range(200):
                if app._current_formula is not None:
                    break
                await pilot.pause(0.01)
            assert app._current_formula is not None

            def panel_text():
                content = app.query_one("#examples-content", Static).content
                return content.plain if hasattr(content, "plain") else str(content)

            app.action_toggle_examples()
            assert await _wait_for(pilot, lambda: "HELP TEXT" in panel_text())
            assert calls == ["demo"]

            app.action_toggle_examples()
            app.action_toggle_examples()
            assert await _wait_for(pilot, lambda: "demo run" in panel_text())
            assert calls == ["demo", "demo"]

    asyncio.run(run())
