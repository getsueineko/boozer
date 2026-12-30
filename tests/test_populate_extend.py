import asyncio

from textual.widgets import ListView

from boozer import brew
from boozer.app import Boozer
from boozer.models import Formula

FORMULAE = [Formula(name=n, desc=n) for n in ("a", "b", "c")]


async def _wait_for(pilot, predicate, attempts=300):
    for _ in range(attempts):
        if predicate():
            return True
        await pilot.pause(0.01)
    return predicate()


def test_populate_uses_single_extend(monkeypatch):
    size_calls = []
    monkeypatch.setattr(brew, "get_leaves", lambda: [f.name for f in FORMULAE])
    monkeypatch.setattr(brew, "get_info", lambda names: list(FORMULAE))
    monkeypatch.setattr(brew, "get_total_installed_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_homebrew_cache_size", lambda: "1 MB")
    monkeypatch.setattr(
        brew, "get_installed_size", lambda name: size_calls.append(name) or "1 MB"
    )
    monkeypatch.setattr(brew, "get_help_text", lambda name: None)

    original_extend = ListView.extend
    extend_calls = []

    def spy_extend(self, items):
        items = list(items)
        extend_calls.append(len(items))
        return original_extend(self, items)

    monkeypatch.setattr(ListView, "extend", spy_extend)

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            list_view = app.query_one("#list", ListView)
            assert await _wait_for(pilot, lambda: len(list_view.children) == 3)
            assert await _wait_for(pilot, lambda: app._current_formula is not None)
            assert await _wait_for(pilot, lambda: list_view.children[0].highlighted)
            assert extend_calls == [3]
            assert list_view.index == 0
            assert "row-odd" not in list_view.children[0].classes
            assert "row-odd" in list_view.children[1].classes
            assert "row-odd" not in list_view.children[2].classes
            assert await _wait_for(pilot, lambda: "a" in app.size_cache)
            assert size_calls == ["a"]

            await app._populate([])
            await pilot.pause()
            assert len(list_view.children) == 0
            assert list_view.index is None
            assert app._current_formula is None
            assert extend_calls == [3, 0]

    asyncio.run(run())
