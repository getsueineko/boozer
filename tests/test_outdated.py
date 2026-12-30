from boozer.brew import info, mock
from boozer.models import Formula


def _item(installed_version, stable_version, outdated):
    return {
        "name": "demo",
        "full_name": "demo",
        "versions": {"stable": stable_version},
        "installed": [{"version": installed_version}],
        "outdated": outdated,
    }


def test_revision_bump_detected_via_outdated_field(monkeypatch):
    monkeypatch.setattr(
        info,
        "get_installed_json",
        lambda: {"formulae": [_item("1.0_1", "1.0_2", True)]},
    )
    (formula,) = info.get_info(["demo"])
    assert formula.version == "1.0_1"
    assert formula.latest_version == "1.0_2"
    assert formula.is_outdated


def test_outdated_false_trusted_over_version_strings(monkeypatch):
    monkeypatch.setattr(
        info,
        "get_installed_json",
        lambda: {"formulae": [_item("1.0", "2.0", False)]},
    )
    (formula,) = info.get_info(["demo"])
    assert not formula.is_outdated


def test_latest_version_includes_brew_revision(monkeypatch):
    item = _item("1.0_1", "1.0", True)
    item["revision"] = 2
    monkeypatch.setattr(info, "get_installed_json", lambda: {"formulae": [item]})
    (formula,) = info.get_info(["demo"])
    assert formula.version == "1.0_1"
    assert formula.latest_version == "1.0_2"


def test_latest_version_skips_zero_or_missing_revision(monkeypatch):
    zero = _item("1.0", "1.0", False)
    zero["revision"] = 0
    missing = _item("2.0", "2.0", False)
    monkeypatch.setattr(
        info, "get_installed_json", lambda: {"formulae": [zero, missing]}
    )
    # Both have distinct names so get_info can return both leaves.
    missing["name"] = missing["full_name"] = "other"
    formulae = info.get_info(["demo", "other"])
    assert [f.latest_version for f in formulae] == ["1.0", "2.0"]


def test_mock_wget_is_outdated():
    assert Formula(name="x", outdated=True).is_outdated
    assert not Formula(name="x").is_outdated
    item = next(i for i in mock.info_json()["formulae"] if i["name"] == "wget")
    assert item["outdated"] is True
