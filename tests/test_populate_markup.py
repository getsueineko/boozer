import asyncio

from rich.text import Text
from textual.widgets import Label, ListView

from boozer import brew
from boozer.app import Boozer
from boozer.models import Formula

BAD_DESCS = ["[--flag=<v>]", "[/]", "[bold]", "[@click=app.quit]x[/]"]


def test_list_description_brackets_render_literally(monkeypatch):
    monkeypatch.setattr(brew, "get_leaves", lambda: ["x"])
    monkeypatch.setattr(brew, "get_total_installed_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_homebrew_cache_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_installed_size", lambda name: "1 MB")
    monkeypatch.setattr(brew, "get_help_text", lambda name: None)

    async def run():
        for desc in BAD_DESCS:
            monkeypatch.setattr(
                brew,
                "get_info",
                lambda names, d=desc: [Formula(name="x", desc=d)],
            )
            app = Boozer()
            async with app.run_test() as pilot:
                list_view = app.query_one("#list", ListView)
                for _ in range(200):
                    if list_view.children:
                        break
                    await pilot.pause(0.01)
                assert list_view.children
                label = None
                for _ in range(200):
                    children = list_view.children[0].children
                    if children:
                        label = children[0]
                        break
                    await pilot.pause(0.01)
                assert label is not None
                renderable = label.content
                assert isinstance(renderable, Text)
                assert desc in renderable.plain

    asyncio.run(run())
