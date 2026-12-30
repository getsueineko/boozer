from boozer.brew import info, mock


def _item(name, full_name=None, **extra):
    item = {
        "name": name,
        "full_name": full_name or name,
        "versions": {"stable": "1.0"},
        "installed": [{"version": "1.0"}],
    }
    item.update(extra)
    return item


def test_tap_leaf_matched_by_full_name(monkeypatch):
    items = [
        _item(
            "flux",
            "fluxcd/tap/flux",
            dependencies=["other/tap/dep", "missing/tap/x"],
            build_dependencies=["rust"],
        ),
        _item("dep", "other/tap/dep"),
        _item("rust", "rust"),
        _item("yt-dlp", build_dependencies=["fluxcd/tap/flux"]),
    ]
    monkeypatch.setattr(info, "get_installed_json", lambda: {"formulae": items})

    formulae = info.get_info(["fluxcd/tap/flux", "yt-dlp"])

    assert [f.name for f in formulae] == ["flux", "yt-dlp"]
    flux = formulae[0]
    assert flux.full_name == "fluxcd/tap/flux"
    assert flux.display_name == "fluxcd/tap/flux"
    assert flux.deps == [("other/tap/dep", True), ("missing/tap/x", False)]
    assert flux.build_deps == [("rust", True)]
    assert flux.build_dependency_of == ["yt-dlp"]


def test_mock_leaves_use_full_names(monkeypatch):
    monkeypatch.setenv("BREW_TUI_MOCK", "1")
    leaves = mock.leaf_names()
    assert "fluxcd/tap/flux" in leaves
    assert "flux" not in leaves
