import asyncio

from textual.widgets import Static

from boozer import brew
from boozer.app import Boozer
from boozer.brew import info, mock
from boozer.models import Formula


def test_formula_has_no_installs_90d_field():
    assert "installs_90d" not in Formula.__dataclass_fields__


def test_mock_json_has_no_analytics():
    for item in mock.info_json()["formulae"]:
        assert "analytics" not in item


def test_detail_does_not_show_installs(monkeypatch):
    monkeypatch.setattr(info, "get_installed_json", lambda: mock.info_json())
    monkeypatch.setattr(brew, "get_leaves", lambda: ["ripgrep"])
    monkeypatch.setattr(brew, "get_info", lambda names: info.get_info(names))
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
            assert "Installed" in text
            assert "Installs (90d)" not in text

    asyncio.run(run())
