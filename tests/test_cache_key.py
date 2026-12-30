from boozer.examples import cache
from boozer.examples.types import Example
from boozer.models import Formula


def test_cache_key_uses_full_name_and_version(tmp_path, monkeypatch):
    monkeypatch.setattr(cache, "CACHE_DIR", tmp_path)
    tapped = Formula(name="flux", full_name="fluxcd/tap/flux", version="1.0")
    core = Formula(name="flux", full_name="flux", version="1.0")
    newer = Formula(name="flux", full_name="fluxcd/tap/flux", version="2.0")

    paths = {cache._cache_path(f) for f in (tapped, core, newer)}
    assert len(paths) == 3
    assert "/" not in cache._cache_path(tapped).name

    cache.write(tapped, [Example("Run", "flux run")])
    assert cache.read(tapped) == [Example("Run", "flux run")]
    assert cache.read(core) is None
