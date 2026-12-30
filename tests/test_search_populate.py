import asyncio

from textual.widgets import Input, ListView

from boozer import brew
from boozer.app import Boozer
from boozer.models import Formula

FORMULAE = [
    Formula(name="alpha", desc="one"),
    Formula(name="beta", desc="two"),
    Formula(name="gamma", desc="three"),
]


def _setup(monkeypatch):
    monkeypatch.setattr(brew, "get_leaves", lambda: [f.name for f in FORMULAE])
    monkeypatch.setattr(brew, "get_info", lambda names: list(FORMULAE))
    monkeypatch.setattr(brew, "get_total_installed_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_homebrew_cache_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_installed_size", lambda name: "1 MB")
    monkeypatch.setattr(brew, "get_help_text", lambda name: None)


async def _wait_for(pilot, predicate, attempts=300):
    for _ in range(attempts):
        if predicate():
            return True
        await pilot.pause(0.01)
    return predicate()


def test_search_keeps_highlight_and_handles_empty(monkeypatch):
    _setup(monkeypatch)

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            list_view = app.query_one("#list", ListView)
            assert await _wait_for(pilot, lambda: len(list_view.children) == 3)

            search = app.query_one("#search", Input)
            search.value = "al"
            assert await _wait_for(pilot, lambda: len(list_view.children) == 1)
            assert await _wait_for(pilot, lambda: list_view.index == 0)
            assert list_view.children[0].highlighted
            assert app._current_formula is not None
            assert app._current_formula.name == "alpha"

            search.value = "zz"
            assert await _wait_for(pilot, lambda: len(list_view.children) == 0)
            assert list_view.index is None
            assert app._current_formula is None

    asyncio.run(run())


def test_rapid_populate_does_not_interleave(monkeypatch):
    _setup(monkeypatch)

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            list_view = app.query_one("#list", ListView)
            assert await _wait_for(pilot, lambda: len(list_view.children) == 3)

            # Two overlapping populate calls must not leave duplicates or
            # the older query's items behind.
            await asyncio.gather(
                app._populate(FORMULAE),
                app._populate([Formula(name="alpha", desc="one")]),
                app._populate([Formula(name="beta", desc="two")]),
            )
            await pilot.pause()
            names = [
                item.formula.name for item in list_view.children
            ]
            assert names == ["beta"]
            assert list_view.index == 0

    asyncio.run(run())
