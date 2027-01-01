"""Deps root guard (CI 52902082977): requirements closure + typer fork.

Docker build died on pandas: docling-core depends on it but
requirements.txt never pinned it, so pip --require-hashes refused.
Lockfile check died on typer: dev skillspector needs <0.24 while
docling-core needs <0.28 and specify-cli >=0.24; the lock pinned
0.34.0 unconditionally, violating docling-core and selecting both
typer versions together in the dev environment.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _req_pins():
    pins = {}
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        m = re.match(r"([A-Za-z0-9_.-]+)==([^\s\\;]+)", line)
        if m:
            pins[m.group(1).lower().replace("_", "-")] = m.group(2)
    return pins


def _lock_packages():
    text = (ROOT / "uv.lock").read_text()
    pkgs = {}
    for block in re.split(r"\[\[package\]\]", text)[1:]:
        name = re.search(r'\nname = "([^"]+)"', block)
        if not name:
            continue
        deps = []
        dm = re.search(r"\ndependencies = \[(.*?)\n\]", block, re.S)
        if dm:
            deps = re.findall(r'\{ name = "([^"]+)"([^}]*)\}', dm.group(1))
        pkgs.setdefault(
            name.group(1).lower().replace("_", "-"), []).append(deps)
    return pkgs


def _unsatisfiable_extra_marker(rest):
    """extra == 'a' and extra == 'b' (a != b) can never hold: the
    marker environment carries one extra value. uv emits such fork
    markers for deps no selected extra combination actually needs
    (pywinauto -> python-xlib; pywinauto itself is win32-only in
    requirements.txt and python-xlib is its non-win32 dep)."""
    extras = re.findall(r"extra == '([^']+)'", rest)
    return len(set(extras)) > 1 and " and " in rest


def test_requirements_closure_complete_vs_lock():
    pins, pkgs = _req_pins(), _lock_packages()
    missing = {}
    for name in pins:
        for deps in pkgs.get(name, []):
            for dep, rest in deps:
                dn = dep.lower().replace("_", "-")
                if dn not in pins and "python_version < '0'" not in rest \
                        and not _unsatisfiable_extra_marker(rest):
                    missing.setdefault(dn, []).append(name)
    assert missing == {}
    # The exemption is narrow: single-extra deps still count.
    assert not _unsatisfiable_extra_marker(
        ", marker = \"extra == 'voice'\"")
    assert _unsatisfiable_extra_marker(
        ", marker = \"extra == 'a' and extra == 'b'\"")


def test_typer_pin_satisfies_docling_and_speckit():
    pins = _req_pins()
    major, minor, *_ = (int(x) for x in pins["typer"].split("."))
    assert (major, minor) >= (0, 24)  # specify-cli
    assert (major, minor) < (0, 28)  # docling-core
    assert pins["pandas"] == "3.1.2"
