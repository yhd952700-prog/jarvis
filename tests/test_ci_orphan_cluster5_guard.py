"""Orphan cluster5 guard: compose build pointers + pyproject doc pointers.

infra/staging/docker-compose.yml pointed build context at its own
directory, which has no Dockerfile (the repo Dockerfile lives at the
root), so `docker compose -f infra/staging/docker-compose.yml build`
could never build. pyproject.toml cited a licence doc that does not
exist. Pin both surfaces: every compose build context/dockerfile pair
must resolve to a real file, and every docs/*.md pointer in
pyproject.toml must exist.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _compose_files():
    found = sorted(ROOT.glob("docker-compose*.yml"))
    found += sorted(ROOT.glob("infra/**/docker-compose*.yml"))
    return found


def test_compose_build_dockerfiles_exist():
    bad = []
    for cf in _compose_files():
        lines = cf.read_text(encoding="utf-8", errors="ignore").splitlines()
        context = None
        for line in lines:
            m = re.match(r"\s*context:\s*(\S+)", line)
            if m:
                context = m.group(1).strip("\"'")
            m = re.match(r"\s*dockerfile:\s*(\S+)", line)
            if m and context is not None:
                dockerfile = m.group(1).strip("\"'")
                target = (cf.parent / context / dockerfile).resolve()
                if not target.is_file():
                    bad.append(f"{cf.relative_to(ROOT)}: {context}/{dockerfile}")
                context = None
    assert not bad, f"compose build dockerfile missing: {bad}"


def test_pyproject_doc_pointers_exist():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8", errors="ignore")
    refs = sorted(set(re.findall(r"docs/[A-Za-z0-9_./-]+\.md", text)))
    missing = [r for r in refs if not (ROOT / r).is_file()]
    assert not missing, f"pyproject doc pointers missing: {missing}"
