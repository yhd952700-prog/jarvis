"""notice-check-b 20261227: notices generator judging fail-closed."""
import importlib.util
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


tpn = _load("tpn_b", "packaging/third_party_notices.py")
nv = _load("notice_value_b", "src/common/notice_value.py")


def _mk(sp, dirname, meta, lic="MIT text " * 20):
    d = sp / dirname
    d.mkdir(parents=True)
    if meta is not None:
        (d / "METADATA").write_text(meta, encoding="utf-8")
    if lic is not None:
        (d / "licenses").mkdir()
        (d / "licenses" / "LICENSE.txt").write_text(lic, encoding="utf-8")
    return d


def test_restrictive_spellings_and_unknown_fail_closed(tmp_path):
    sp = tmp_path / "site-packages"
    sp.mkdir()
    bad = ["GPL", "GNU General Public License v3", "BSL",
           "Elastic License 2.0", "CC BY-NC 4.0", "Proprietary",
           "NOASSERTION", "Unknown", "EUPL-1.2", "MIT AND GPL-3.0"]
    for i, lic in enumerate(bad):
        _mk(sp, f"pkg{i}-1.0.dist-info",
            f"Name: pkg{i}\nVersion: 1.0\nLicense-Expression: {lic}\n")
    _mk(sp, "good-1.0.dist-info",
        "Name: good\nVersion: 1.0\nLicense-Expression: MIT OR GPL-3.0\n")
    _mk(sp, "mplpkg-1.0.dist-info",
        "Name: mplpkg\nVersion: 1.0\nLicense-Expression: MPL-2.0\n")
    hits = tpn._restrictive_hits(tpn.collect(sp))
    assert len(hits) == len(bad), hits
    assert nv.restrictive_license("Summit License") is True  # unknown
    assert nv.restrictive_license("MIT") is False


def test_hidden_packages_and_duplicates_fail(tmp_path):
    sp = tmp_path / "site-packages"
    sp.mkdir()
    _mk(sp, "jarvis-9.9.dist-info",
        "Name: jarvis\nVersion: 9.9\nLicense-Expression: GPL-3.0\n")
    names = [d.name for d in tpn.collect(sp)]
    assert names == ["jarvis"]  # bare jarvis is third-party, listed
    _mk(sp, "ghost-1.0.dist-info", None)
    with pytest.raises(SystemExit):
        tpn.collect(sp)
    (sp / "ghost-1.0.dist-info" / "METADATA").write_text(
        "Name: ghost\nVersion: 1.0\nLicense-Expression: MIT\n")
    egg = sp / "eggonly-1.0.egg-info"
    egg.mkdir()
    (egg / "PKG-INFO").write_text("Name: eggonly\nVersion: 1.0\n")
    with pytest.raises(SystemExit):
        tpn.collect(sp)
    egg.rename(tmp_path / "eggonly-1.0.egg-info")
    _mk(sp, "dup-1.0.dist-info",
        "Name: dup\nVersion: 1.0\nLicense-Expression: MIT\n")
    _mk(sp, "Dup-2.0.dist-info",
        "Name: Dup\nVersion: 2.0\nLicense-Expression: MIT\n")
    with pytest.raises(SystemExit):
        tpn.collect(sp)


def test_duplicate_headers_and_long_license_do_not_mask(tmp_path):
    sp = tmp_path / "site-packages"
    sp.mkdir()
    _mk(sp, "mask-1.0.dist-info",
        "Name: mask\nVersion: 1.0\nLicense-Expression: MIT\n"
        "License-Expression: GPL-3.0\n")
    with pytest.raises(SystemExit):
        tpn.collect(sp)
    sp2 = tmp_path / "sp2"
    sp2.mkdir()
    _mk(sp2, "longlic-1.0.dist-info",
        "Name: longlic\nVersion: 1.0\nLicense: "
        + "GNU General Public License proprietary terms " * 5
        + "\nClassifier: License :: OSI Approved :: MIT License\n")
    items = tpn.collect(sp2)
    assert tpn._restrictive_hits(items), items[0].license
    sp3 = tmp_path / "sp3"
    sp3.mkdir()
    _mk(sp3, "cls-1.0.dist-info",
        "Name: cls\nVersion: 1.0\n"
        "Classifier: License :: OSI Approved :: MIT License\n"
        "Classifier: License :: OSI Approved :: "
        "GNU General Public License v3 (GPLv3)\n")
    assert tpn._restrictive_hits(tpn.collect(sp3))


def test_cell_injection_and_credential_home_rejected(tmp_path):
    evil = tpn.Distribution("evil\n| 99 | fake |", "1.0", "MIT", [],
                            "https://u:p@host.example/x", "x.dist-info")
    with pytest.raises(SystemExit):
        tpn.render_table([evil])
    assert nv.judged_home("https://user:pass@evil.example/x") == ""
    assert nv.judged_home("https://example.com/x#frag") == ""
    assert nv.judged_home("javascript:alert(1)") == ""
    assert nv.judged_home("https://example.com/x") == "https://example.com/x"
    sp = tmp_path / "site-packages"
    sp.mkdir()
    _mk(sp, "inj-1.0.dist-info",
        "Name: inj\nVersion: 1.0\n  | 99 | fake |\n"
        "License-Expression: MIT\n")
    with pytest.raises(SystemExit):
        tpn.collect(sp)


def test_license_files_empty_and_symlink_not_verified(tmp_path):
    sp = tmp_path / "site-packages"
    sp.mkdir()
    _mk(sp, "emptylic-1.0.dist-info",
        "Name: emptylic\nVersion: 1.0\nLicense-Expression: MIT\n", lic="")
    outside = tmp_path / "outside.txt"
    outside.write_text("x" * 600)
    d = _mk(sp, "linklic-1.0.dist-info",
            "Name: linklic\nVersion: 1.0\nLicense-Expression: MIT\n",
            lic=None)
    (d / "licenses").mkdir()
    os.symlink(outside, d / "licenses" / "LICENSE.txt")
    by_name = {x.name: x for x in tpn.collect(sp)}
    assert by_name["emptylic"].license_files == []
    assert by_name["linklic"].license_files == []
    # required licenses: symlink garbage does not pass validation
    app = tmp_path / "app"
    (app / "licenses").mkdir(parents=True)
    for name in tpn.REQUIRED_LICENSE_FILES:
        os.symlink(outside, app / "licenses" / name)
    text = " ".join(tpn.EMBEDDED_MARKERS + tpn.PORTED_UPSTREAM_MARKERS
                    + tpn.DUAL_ENGINE_MARKERS)
    with pytest.raises(SystemExit):
        tpn._validate(text, app, [])


def test_pins_continuation_duplicate_and_write_symlink(tmp_path):
    pins = nv.judged_pins(
        "aiohttp==3.14.5 \\\n    --hash=sha256:abc\n"
        "pywin32==311 ; sys_platform == 'win32'\n"
        "pkg[extra]==1.0\n")
    assert pins == {"aiohttp": "3.14.5", "pywin32": "311", "pkg": "1.0"}
    with pytest.raises(ValueError):
        nv.judged_pins("a==1.0\na==2.0\n")
    victim = tmp_path / "victim.txt"
    victim.write_text("victim")
    out = tmp_path / "out.txt"
    os.symlink(victim, out)
    orig = tpn.render
    tpn.render = lambda app_dir: "new notices"
    try:
        tpn.write(tmp_path, out)
    finally:
        tpn.render = orig
    assert victim.read_text() == "victim"
    assert out.read_text() == "new notices" and not out.is_symlink()
    with pytest.raises(SystemExit):
        tpn._runtime_component_count("no sections here")
