import pytest

from boozer.brew import mock


@pytest.mark.parametrize("value", ["1", "true", "TRUE", "yes", " Yes "])
def test_mock_enabled_for_truthy_values(monkeypatch, value):
    monkeypatch.setenv("BREW_TUI_MOCK", value)
    assert mock.is_mock()


@pytest.mark.parametrize("value", ["", "0", "false", "no", "on", "2", "enabled"])
def test_mock_disabled_for_other_values(monkeypatch, value):
    monkeypatch.setenv("BREW_TUI_MOCK", value)
    assert not mock.is_mock()
