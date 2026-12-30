import asyncio

from textual.widgets import Static

from boozer import brew
from boozer.app import Boozer
from boozer.brew import info, mock
from boozer.models import Formula


def _item(name, full_name=None, **extra):
    item = {
        "name": name,
        "full_name": full_name or name,
        "versions": {"stable": "1.0"},
        "installed": [{"version": "1.0"}],
    }
    item.update(extra)
    return item


def test_only_build_dependencies_are_listed(monkeypatch):
    items = [
        _item("shared"),
        _item("runtime-user", dependencies=["shared"]),
        _item("builder", build_dependencies=["shared"]),
    ]
    monkeypatch.setattr(info, "get_installed_json", lambda: {"formulae": items})
    (shared,) = info.get_info(["shared"])
    assert shared.build_dependency_of == ["builder"]


def test_mock_deno_is_not_a_leaf():
    leaves = mock.leaf_names()
    assert "deno" not in leaves
    assert "yt-dlp" in leaves


def test_detail_label_says_build_dependency_of(monkeypatch):
    formula = Formula(name="x", build_dependency_of=["builder"])
    monkeypatch.setattr(brew, "get_leaves", lambda: ["x"])
    monkeypatch.setattr(brew, "get_info", lambda names: [formula])
    monkeypatch.setattr(brew, "get_total_installed_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_homebrew_cache_size", lambda: "1 MB")
    monkeypatch.setattr(brew, "get_installed_size", lambda name: "1 MB")
    monkeypatch.setattr(brew, "get_help_text", lambda name: None)

    async def run():
        app = Boozer()
        async with app.run_test() as pilot:
            for _ in range(200):
                content = app.query_one("#detail-content", Static).content
                text = content.plain if hasattr(content, "plain") else str(content)
                if "Installed" in text:
                    break
                await pilot.pause(0.01)
            content = app.query_one("#detail-content", Static).content
            text = content.plain if hasattr(content, "plain") else str(content)
            assert "Build dependency of" in text
            assert "Required by" not in text

    asyncio.run(run())
