"""Kotlin/Ruby/Swift SDK manifests must be Dependabot-covered.

dependabot.yml covered uv/github-actions/npm/gomod/cargo/docker
plus maven/composer/nuget (cluster27), but the Kotlin (gradle),
Ruby (bundler) and Swift (swift) SDK manifests still had no entry:
the ktor 2.3.10 / kotlinx and faraday ~> 2.0 pins never got an
update PR, so a vulnerable pin could rot forever unnoticed. The
Swift SDK has zero external deps today; its entry is kept so a
future package dependency is covered from day one (same precedent
as the sidecar npm and C# nuget entries).
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEPENDABOT = ROOT / ".github" / "dependabot.yml"
SKIP = {"node_modules", "vendor", ".git", ".venv", "__pycache__"}
# manifest filename -> dependabot ecosystem
MANIFESTS = {
    "build.gradle": "gradle",
    "build.gradle.kts": "gradle",
    "Gemfile": "bundler",
    "Package.swift": "swift",
}


def _entries():
    """(ecosystem, directory) pairs plus each entry's raw block."""
    text = DEPENDABOT.read_text()
    blocks = re.split(r"(?m)^  - package-ecosystem: ", text)[1:]
    out = {}
    for block in blocks:
        eco = block.splitlines()[0].strip()
        m = re.search(r"(?m)^    directory: (\S+)", block)
        if m:
            out[(eco, m.group(1).strip("'\""))] = block
    return out


def _manifest_dirs():
    found = {}
    for path in ROOT.rglob("*"):
        if SKIP & set(path.relative_to(ROOT).parts):
            continue
        if not path.is_file():
            continue
        eco = MANIFESTS.get(path.name)
        if eco is None and path.suffix == ".gemspec":
            eco = "bundler"
        if eco is None:
            continue
        rel = path.parent.relative_to(ROOT).as_posix()
        found[(eco, "/" + rel if rel != "." else "/")] = path
    return found


def test_sdk_manifests_are_dependabot_covered():
    covered = _entries()
    assert covered, "no dependabot entries; scan is broken"
    manifests = _manifest_dirs()
    assert manifests, "no gradle/bundler/swift manifests; scan is broken"
    bad = sorted(set(manifests) - set(covered))
    assert bad == [], f"manifest dirs without dependabot entry: {bad}"


def test_dependabot_sdk_entries_hold_a_manifest_and_grouping():
    manifests = _manifest_dirs()
    for (eco, directory), block in _entries().items():
        if eco not in ("gradle", "bundler", "swift"):
            continue
        assert (eco, directory) in manifests, (
            f"dependabot {eco} entry {directory} holds no manifest")
        # Same flood discipline as every other entry: grouped
        # minor/patch, majors in their own grouped PR, capped.
        assert "open-pull-requests-limit:" in block
        assert "update-types: [minor, patch]" in block
        assert "update-types: [major]" in block
