"""Every SDK manifest ecosystem must be Dependabot-covered.

dependabot.yml covered uv/github-actions/npm/gomod/cargo/docker
(cluster13 npm, cluster15 docker), but the Java (maven), PHP
(composer) and C# (nuget) SDK manifests had no entry at all: the
okhttp/gson/slf4j and guzzle pins never got an update PR, so a
vulnerable pin could rot forever unnoticed. The C# SDK has zero
external deps today; its entry is kept so a future PackageReference
is covered from day one (same precedent as the sidecar npm entry).
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEPENDABOT = ROOT / ".github" / "dependabot.yml"
SKIP = {"node_modules", "vendor", ".git", ".venv", "__pycache__"}
# manifest filename/glob -> dependabot ecosystem
MANIFESTS = {"pom.xml": "maven", "composer.json": "composer"}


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
        if eco is None and path.suffix == ".csproj":
            eco = "nuget"
        if eco is None:
            continue
        if path.name == "composer.json":
            data = json.loads(path.read_text())
            req = {k for k in (data.get("require") or {})
                   if k != "php" and not k.startswith("ext-")}
            if not req and not data.get("require-dev"):
                continue
        rel = path.parent.relative_to(ROOT).as_posix()
        found[(eco, "/" + rel if rel != "." else "/")] = path
    return found


def test_sdk_manifests_are_dependabot_covered():
    covered = _entries()
    assert covered, "no dependabot entries; scan is broken"
    manifests = _manifest_dirs()
    assert manifests, "no maven/composer/nuget manifests; scan is broken"
    bad = sorted(set(manifests) - set(covered))
    assert bad == [], f"manifest dirs without dependabot entry: {bad}"


def test_dependabot_sdk_entries_hold_a_manifest_and_grouping():
    manifests = _manifest_dirs()
    for (eco, directory), block in _entries().items():
        if eco not in ("maven", "composer", "nuget"):
            continue
        assert (eco, directory) in manifests, (
            f"dependabot {eco} entry {directory} holds no manifest")
        # Same flood discipline as every other entry: grouped
        # minor/patch, majors in their own grouped PR, capped.
        assert "open-pull-requests-limit:" in block
        assert "update-types: [minor, patch]" in block
        assert "update-types: [major]" in block
