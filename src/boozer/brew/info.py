"""Turns raw `brew` JSON into `Formula` objects.

This is where the tap name-collision fix lives (see module docstring
below) and where per-formula dependency/required-by status gets
cross-referenced against the full installed set.
"""

from __future__ import annotations

from datetime import datetime, timezone

from ..models import Formula
from .queries import get_installed_json


def _installed_date(item: dict) -> str:
    try:
        installed = item.get("installed") or []
        if not installed:
            return ""
        # See the comment in get_info() — the currently active version
        # is the last entry, not the first, when an old version hasn't
        # been cleaned up.
        ts = installed[-1].get("time")
        if not ts:
            return ""
        return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d")
    except Exception:
        return ""


def get_info(leaf_names: list[str]) -> list[Formula]:
    """Build one Formula per leaf name.

    `brew leaves` emits tap-qualified full names (e.g. `fluxcd/tap/flux`)
    for formulae from third-party taps, while `brew info --installed`
    gives each formula both its short `name` and its `full_name`. Match
    leaves by `full_name` so a same-named formula from another tap (the
    core `flux` vs `fluxcd/tap/flux`) can't be confused or dropped; the
    short name shown in the list comes from the matched item's `name`.
    """
    if not leaf_names:
        return []

    raw = get_installed_json()
    all_items = raw.get("formulae", [])
    by_full_name: dict[str, dict] = {}
    canonical: dict[str, str] = {}
    for item in all_items:
        full = item.get("full_name") or item.get("name")
        short = item.get("name")
        if not full:
            continue
        by_full_name[full] = item
        canonical[full] = full
        if short:
            canonical.setdefault(short, full)
    installed_full_names = set(by_full_name)

    def resolve(name: str) -> str:
        return canonical.get(name, name)

    # Reverse build-dependency index: for every installed formula, note
    # which other installed formulae list it as a build dependency. This
    # is what "Build dependency of" surfaces — e.g. you `brew install`ed
    # X yourself, but Y (which you also installed yourself) happened to
    # need X while building. Runtime reverse-dependencies are excluded:
    # `brew leaves` already omits anything a runtime dependency needs.
    build_dependency_of: dict[str, list[str]] = {}
    for item in all_items:
        consumer = item.get("name")
        for dep in item.get("build_dependencies") or []:
            build_dependency_of.setdefault(resolve(dep), []).append(consumer)

    formulae: list[Formula] = []
    for name in leaf_names:
        item = by_full_name.get(name)
        if item is None:
            continue

        full = item.get("full_name") or name
        short = item.get("name") or full

        # `installed` can have more than one entry if an old version
        # hasn't been cleaned up after `brew upgrade` (Homebrew doesn't
        # always auto-cleanup). Entries are listed oldest-first, so the
        # currently active version — the one actually in use — is the
        # LAST one, not the first. Reading installed[0] here would keep
        # showing a stale version (and a stuck EXPIRED banner) even
        # right after upgrading.
        installed = item.get("installed") or [{}]
        current_install = installed[-1]
        stable_version = item.get("versions", {}).get("stable", "") or ""
        try:
            revision = int(item.get("revision") or 0)
        except (TypeError, ValueError):
            revision = 0
        latest_version = (
            f"{stable_version}_{revision}"
            if stable_version and revision > 0
            else stable_version
        )
        version = current_install.get("version") or latest_version

        raw_deps = item.get("dependencies") or []
        raw_build_deps = item.get("build_dependencies") or []

        formulae.append(
            Formula(
                name=short,
                full_name=full,
                desc=item.get("desc") or "(no description)",
                homepage=item.get("homepage") or "",
                version=version,
                latest_version=latest_version,
                license=item.get("license") or "Unknown",
                tap=item.get("tap") or "unknown",
                caveats=(item.get("caveats") or "").strip(),
                conflicts=item.get("conflicts_with") or [],
                deps=[(d, resolve(d) in installed_full_names) for d in raw_deps],
                build_deps=[(d, resolve(d) in installed_full_names) for d in raw_build_deps],
                build_dependency_of=sorted(set(build_dependency_of.get(full, [])) - {short, full}),
                installed_date=_installed_date(item),
                outdated=bool(item.get("outdated")),
            )
        )

    formulae.sort(key=lambda f: f.name)
    return formulae
